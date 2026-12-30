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
    finally:
        app.dependency_overrides.clear()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()
