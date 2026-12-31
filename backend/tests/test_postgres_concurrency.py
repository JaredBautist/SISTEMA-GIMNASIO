"""Pruebas reales de concurrencia sobre PostgreSQL (idempotencia, doble check-in y doble cierre FOR UPDATE)."""

from concurrent.futures import ThreadPoolExecutor
import os

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import sessionmaker

from app.core.timezone import today_in_tz
from app.db.models import AttendanceRecord, CashClosing, Payment
from app.db.seed import seed_database
from app.db.session import Base, get_db
from app.main import app

PG_TEST_URL = os.getenv("TEST_DATABASE_URL", "")


@pytest.mark.skipif(
    not PG_TEST_URL.startswith("postgresql"),
    reason="Requiere PostgreSQL real en TEST_DATABASE_URL para validar bloqueos concurrentes.",
)
def test_postgres_concurrent_payments_attendance_and_cash_closing() -> None:
    engine = create_engine(PG_TEST_URL, pool_size=10, max_overflow=10, pool_pre_ping=True)
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    SessionTesting = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)

    with SessionTesting() as s:
        seed_database(s)

    def _override_db():
        db = SessionTesting()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = _override_db

    try:
        with TestClient(app) as c_setup:
            token = c_setup.post(
                "/api/v1/auth/login", json={"username": "admin", "password": "Admin1234!"}
            ).json()["access_token"]
            headers = {"Authorization": f"Bearer {token}"}

            cust = c_setup.post(
                "/api/v1/customers",
                headers=headers,
                json={
                    "first_name": "Concurrencia",
                    "last_name": "Postgres",
                    "document_number": "777000111",
                    "phone": "3007770001",
                },
            ).json()
            cust_id = cust["id"]
            plan_id = c_setup.get("/api/v1/membership-plans", headers=headers).json()[0]["id"]

        # 1. EDGE-03: 6 hilos enviando simultáneamente el MISMO idempotency_key
        def _fire_payment(_: int) -> int:
            with TestClient(app) as tc:
                r = tc.post(
                    "/api/v1/memberships/assign",
                    headers=headers,
                    json={
                        "customer_id": cust_id,
                        "plan_id": plan_id,
                        "payment": {
                            "payment_method": "CASH",
                            "idempotency_key": "pg-concurrent-idem-key-01",
                        },
                    },
                )
                return r.status_code

        with ThreadPoolExecutor(max_workers=6) as pool:
            statuses = list(pool.map(_fire_payment, range(6)))

        assert all(code in (200, 201) for code in statuses)
        with SessionTesting() as s:
            assert s.scalar(select(func.count(Payment.id))) == 1

        # 2. EDGE-05: 5 hilos haciendo check-in simultáneo del mismo cliente -> solo 1 entra (201), el resto 409
        def _fire_checkin(_: int) -> int:
            with TestClient(app) as tc:
                return tc.post(
                    "/api/v1/attendance/check-in",
                    headers=headers,
                    json={"customer_id": cust_id},
                ).status_code

        with ThreadPoolExecutor(max_workers=5) as pool:
            att_codes = list(pool.map(_fire_checkin, range(5)))

        assert att_codes.count(201) == 1
        assert att_codes.count(409) == 4
        with SessionTesting() as s:
            assert s.scalar(select(func.count(AttendanceRecord.id))) == 1

        # 3. EDGE-06: 4 hilos confirmando cierre de caja simultáneo -> exactamente 1 confirma (201), 3 reciben 409
        today_str = str(today_in_tz("America/Bogota"))

        def _fire_closing(_: int) -> int:
            with TestClient(app) as tc:
                return tc.post(
                    "/api/v1/cash-closings",
                    headers=headers,
                    json={
                        "period_type": "DAILY",
                        "from_date": today_str,
                        "to_date": today_str,
                    },
                ).status_code

        with ThreadPoolExecutor(max_workers=4) as pool:
            close_codes = list(pool.map(_fire_closing, range(4)))

        assert close_codes.count(201) == 1
        assert close_codes.count(409) == 3
        with SessionTesting() as s:
            assert s.scalar(select(func.count(CashClosing.id))) == 1

        # 4. Token validador simultáneo en PostgreSQL FOR UPDATE: solo 1 consume y confirma PAID
        from app.core.timezone import utc_now
        from app.db.models import PaymentReference
        from app.modules.payment_references.provider import BankMovement, InMemoryStatementProvider
        from app.modules.payment_references.service import (
            create_payment_reference,
            issue_validation_token,
            validate_payment_reference,
        )
        from app.db.models import MembershipPlan, User
        from app.core.errors import AppError

        with SessionTesting() as s:
            admin = s.scalar(select(User).where(User.username == "admin"))
            plan = s.scalar(select(MembershipPlan).where(MembershipPlan.name == "Mensualidad"))
            assert admin is not None and plan is not None
            pref = create_payment_reference(
                s,
                customer_id=cust_id,
                concept_type="MEMBERSHIP",
                concept="Concurrencia Token PG",
                expected_amount=plan.price,
                plan_id=plan.id,
                expected_recipient_alias="GYM-PRINCIPAL",
                ttl_minutes=15,
                notes=None,
                actor=admin,
                ip_address="127.0.0.1",
            )
            tok = issue_validation_token(
                s,
                payment_reference=pref.payment_reference,
                actor=admin,
                ip_address="127.0.0.1",
            )
            ref_code = pref.payment_reference
            raw_tok = tok["validation_token"]
            admin_id = admin.id
            plan_price = plan.price

        prov = InMemoryStatementProvider(
            [
                BankMovement(
                    provider_tx_id="TX-PG-TOK-CONC",
                    reference=ref_code,
                    amount=plan_price,
                    occurred_at=utc_now(),
                    recipient_alias="GYM-PRINCIPAL",
                )
            ]
        )

        def _fire_validate(_: int) -> str:
            with SessionTesting() as s:
                actor = s.get(User, admin_id)
                assert actor is not None
                try:
                    validate_payment_reference(
                        s,
                        payment_reference=ref_code,
                        validation_token=raw_tok,
                        customer_id=cust_id,
                        claimed_amount=plan_price,
                        claimed_recipient_alias="GYM-PRINCIPAL",
                        provider=prov,
                        actor=actor,
                        ip_address="127.0.0.1",
                    )
                    return "PAID"
                except AppError as exc:
                    return exc.code

        with ThreadPoolExecutor(max_workers=4) as pool:
            val_results = list(pool.map(_fire_validate, range(4)))

        assert val_results.count("PAID") == 1
        assert val_results.count("VALIDATION_TOKEN_CONSUMED") == 3
    finally:
        app.dependency_overrides.clear()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()
