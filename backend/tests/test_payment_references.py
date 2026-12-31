"""Pruebas unitarias e integración de vinculación segura de pagos."""

from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from decimal import Decimal
import hashlib
import json
import logging
from pathlib import Path

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker

from app.core.errors import AppError
from app.core.security import hash_password
from app.core.timezone import utc_now
from app.db.models import (
    AuditLog,
    Customer,
    Membership,
    MembershipPlan,
    PaymentAuditLog,
    PaymentReference,
    PaymentValidationToken,
    Role,
    User,
)
from app.db.seed import seed_database
from app.db.session import Base
from app.modules.payment_references.provider import BankMovement, InMemoryStatementProvider, PaymentProvider
from app.modules.payment_references.service import (
    attempt_limiter,
    confirm_cash_reference,
    create_payment_reference,
    generate_payment_reference,
    issue_validation_token,
    reconcile_movements,
    validate_payment_reference,
)


def _setup_entities(db: Session) -> tuple[User, Customer, Customer, MembershipPlan]:
    admin = db.scalar(select(User).where(User.username == "admin"))
    assert admin is not None
    c1 = Customer(
        internal_code="CLI-900001",
        first_name="Ana",
        last_name="Pérez",
        document_number="10000001",
        phone="3001111111",
        data_consent=True,
        status="ACTIVE",
    )
    c2 = Customer(
        internal_code="CLI-900002",
        first_name="Luis",
        last_name="Gómez",
        document_number="10000002",
        phone="3002222222",
        data_consent=True,
        status="ACTIVE",
    )
    db.add_all([c1, c2])
    db.flush()
    plan = db.scalar(select(MembershipPlan).where(MembershipPlan.name == "Mensualidad"))
    assert plan is not None
    db.commit()
    return admin, c1, c2, plan


def test_reference_entropy_and_uniqueness() -> None:
    refs = {generate_payment_reference() for _ in range(100)}
    assert len(refs) == 100
    for r in refs:
        assert r.startswith("REF-")
        # token_urlsafe(24) => 32 chars base64url => 192 bits de entropía (>= 128)
        assert len(r) >= 36


def test_valid_payment_activates_membership_and_blocks_duplicate(db_session: Session) -> None:
    attempt_limiter.reset()
    admin, c1, _, plan = _setup_entities(db_session)
    provider = InMemoryStatementProvider()

    ref = create_payment_reference(
        db_session,
        customer_id=c1.id,
        concept_type="MEMBERSHIP",
        concept="Mensualidad Ana",
        expected_amount=plan.price,
        plan_id=plan.id,
        expected_recipient_alias="GYM-PRINCIPAL",
        ttl_minutes=15,
        notes=None,
        actor=admin,
        ip_address="127.0.0.1",
    )
    assert ref.status == "PENDING"
    assert ref.membership_id is None

    # Sin movimiento en proveedor no se confirma ni activa membresía (el token queda consumido)
    tok1 = issue_validation_token(
        db_session,
        payment_reference=ref.payment_reference,
        actor=admin,
        ip_address="127.0.0.1",
    )
    with pytest.raises(AppError) as exc_missing:
        validate_payment_reference(
            db_session,
            payment_reference=ref.payment_reference,
            validation_token=tok1["validation_token"],
            customer_id=c1.id,
            claimed_amount=plan.price,
            claimed_recipient_alias="GYM-PRINCIPAL",
            provider=provider,
            actor=admin,
            ip_address="127.0.0.1",
        )
    assert exc_missing.value.code == "MOVEMENT_NOT_VERIFIED"
    assert db_session.scalar(select(Membership).where(Membership.customer_id == c1.id)) is None

    # Ahora el proveedor oficial confirma el movimiento; se emite un nuevo token
    provider.add_movement(
        BankMovement(
            provider_tx_id="TX-OK-001",
            reference=ref.payment_reference,
            amount=plan.price,
            occurred_at=utc_now(),
            recipient_alias="GYM-PRINCIPAL",
            payment_method="TRANSFER",
        )
    )
    tok2 = issue_validation_token(
        db_session,
        payment_reference=ref.payment_reference,
        actor=admin,
        ip_address="127.0.0.1",
    )
    paid = validate_payment_reference(
        db_session,
        payment_reference=ref.payment_reference,
        validation_token=tok2["validation_token"],
        customer_id=c1.id,
        claimed_amount=plan.price,
        claimed_recipient_alias="GYM-PRINCIPAL",
        provider=provider,
        actor=admin,
        ip_address="127.0.0.1",
    )
    assert paid.status == "PAID"
    assert paid.confirmed_at is not None
    assert paid.membership_id is not None
    assert paid.payment_id is not None

    # Reintento con la misma referencia -> rechazado y auditado como posible duplicado/clonación
    with pytest.raises(AppError) as exc_dup:
        validate_payment_reference(
            db_session,
            payment_reference=ref.payment_reference,
            validation_token=tok2["validation_token"],
            customer_id=c1.id,
            claimed_amount=plan.price,
            claimed_recipient_alias="GYM-PRINCIPAL",
            provider=provider,
            actor=admin,
            ip_address="127.0.0.1",
        )
    assert exc_dup.value.code == "REFERENCE_ALREADY_PAID"
    assert "DUPLICATE_REFERENCE" in paid.anomaly_flags
    dup_log = db_session.scalar(
        select(PaymentAuditLog).where(
            PaymentAuditLog.payment_reference_id == ref.id,
            PaymentAuditLog.action == "DUPLICATE_ATTEMPT",
        )
    )
    assert dup_log is not None


def test_expired_reference_rejected(db_session: Session) -> None:
    attempt_limiter.reset()
    admin, c1, _, plan = _setup_entities(db_session)
    provider = InMemoryStatementProvider()

    ref = create_payment_reference(
        db_session,
        customer_id=c1.id,
        concept_type="MEMBERSHIP",
        concept="Mensualidad expirada",
        expected_amount=plan.price,
        plan_id=plan.id,
        expected_recipient_alias="GYM-PRINCIPAL",
        ttl_minutes=15,
        notes=None,
        actor=admin,
    )
    ref.expires_at = utc_now() - timedelta(minutes=1)
    db_session.commit()

    with pytest.raises(AppError) as exc:
        validate_payment_reference(
            db_session,
            payment_reference=ref.payment_reference,
            validation_token="tok_not_used_because_ref_expired",
            customer_id=c1.id,
            claimed_amount=plan.price,
            claimed_recipient_alias="GYM-PRINCIPAL",
            provider=provider,
            actor=admin,
        )
    assert exc.value.code == "REFERENCE_EXPIRED"
    db_session.refresh(ref)
    assert ref.status == "EXPIRED"
    assert "EXPIRED_RECEIPT" in ref.anomaly_flags


def test_amount_mismatch_flags_manual_review(db_session: Session) -> None:
    attempt_limiter.reset()
    admin, c1, _, plan = _setup_entities(db_session)
    provider = InMemoryStatementProvider()

    ref = create_payment_reference(
        db_session,
        customer_id=c1.id,
        concept_type="MEMBERSHIP",
        concept="Mensualidad monto",
        expected_amount=plan.price,
        plan_id=plan.id,
        expected_recipient_alias="GYM-PRINCIPAL",
        ttl_minutes=15,
        notes=None,
        actor=admin,
    )
    provider.add_movement(
        BankMovement(
            provider_tx_id="TX-BAD-AMT",
            reference=ref.payment_reference,
            amount=plan.price - Decimal("5000.00"),
            occurred_at=utc_now(),
            recipient_alias="GYM-PRINCIPAL",
        )
    )
    tok = issue_validation_token(
        db_session,
        payment_reference=ref.payment_reference,
        actor=admin,
    )
    with pytest.raises(AppError) as exc:
        validate_payment_reference(
            db_session,
            payment_reference=ref.payment_reference,
            validation_token=tok["validation_token"],
            customer_id=c1.id,
            claimed_amount=plan.price,
            claimed_recipient_alias="GYM-PRINCIPAL",
            provider=provider,
            actor=admin,
        )
    assert exc.value.code == "AMOUNT_MISMATCH"
    db_session.refresh(ref)
    assert ref.status == "MANUAL_REVIEW"
    assert "AMOUNT_MISMATCH" in ref.anomaly_flags
    assert ref.membership_id is None


def test_wrong_customer_flags_anomaly(db_session: Session) -> None:
    attempt_limiter.reset()
    admin, c1, c2, plan = _setup_entities(db_session)
    provider = InMemoryStatementProvider()

    ref = create_payment_reference(
        db_session,
        customer_id=c1.id,
        concept_type="MEMBERSHIP",
        concept="Mensualidad c1",
        expected_amount=plan.price,
        plan_id=plan.id,
        expected_recipient_alias="GYM-PRINCIPAL",
        ttl_minutes=15,
        notes=None,
        actor=admin,
    )
    with pytest.raises(AppError) as exc:
        validate_payment_reference(
            db_session,
            payment_reference=ref.payment_reference,
            validation_token="tok_not_used_wrong_customer",
            customer_id=c2.id,
            claimed_amount=plan.price,
            claimed_recipient_alias="GYM-PRINCIPAL",
            provider=provider,
            actor=admin,
        )
    assert exc.value.code == "REFERENCE_CUSTOMER_MISMATCH"
    db_session.refresh(ref)
    assert ref.status == "MANUAL_REVIEW"
    assert "WRONG_CUSTOMER" in ref.anomaly_flags
    assert "DUPLICATE_REFERENCE" in ref.anomaly_flags


def test_double_confirmation_simultaneous_only_one_succeeds(tmp_path: Path) -> None:
    attempt_limiter.reset()
    db_file = tmp_path / "concurrent_payref.db"
    engine = create_engine(
        f"sqlite:///{db_file}",
        connect_args={"check_same_thread": False, "timeout": 10},
    )
    Base.metadata.create_all(bind=engine)
    SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)

    with SessionLocal() as setup_db:
        seed_database(setup_db)
        admin, c1, _, plan = _setup_entities(setup_db)
        ref = create_payment_reference(
            setup_db,
            customer_id=c1.id,
            concept_type="MEMBERSHIP",
            concept="Mensualidad concurrente",
            expected_amount=plan.price,
            plan_id=plan.id,
            expected_recipient_alias="GYM-PRINCIPAL",
            ttl_minutes=15,
            notes=None,
            actor=admin,
        )
        tok = issue_validation_token(
            setup_db,
            payment_reference=ref.payment_reference,
            actor=admin,
        )
        ref_code = ref.payment_reference
        raw_token = tok["validation_token"]
        admin_id = admin.id
        c1_id = c1.id
        plan_price = plan.price

    provider = InMemoryStatementProvider(
        [
            BankMovement(
                provider_tx_id="TX-CONC-001",
                reference=ref_code,
                amount=plan_price,
                occurred_at=utc_now(),
                recipient_alias="GYM-PRINCIPAL",
            )
        ]
    )

    def _worker() -> str:
        with SessionLocal() as db:
            actor = db.get(User, admin_id)
            assert actor is not None
            try:
                validate_payment_reference(
                    db,
                    payment_reference=ref_code,
                    validation_token=raw_token,
                    customer_id=c1_id,
                    claimed_amount=plan_price,
                    claimed_recipient_alias="GYM-PRINCIPAL",
                    provider=provider,
                    actor=actor,
                )
                return "PAID"
            except AppError as exc:
                return exc.code
            except Exception as exc:
                return type(exc).__name__

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda _: _worker(), range(2)))

    assert results.count("PAID") == 1
    with SessionLocal() as check_db:
        saved = check_db.scalar(select(PaymentReference).where(PaymentReference.payment_reference == ref_code))
        assert saved is not None and saved.status == "PAID"
        memberships = check_db.scalars(select(Membership).where(Membership.customer_id == c1_id)).all()
        assert len(memberships) == 1
    engine.dispose()


def test_reconciliation_handles_paid_expired_and_unmatched(db_session: Session) -> None:
    attempt_limiter.reset()
    admin, c1, _, plan = _setup_entities(db_session)

    ref_ok = create_payment_reference(
        db_session,
        customer_id=c1.id,
        concept_type="MEMBERSHIP",
        concept="Mensualidad conciliada",
        expected_amount=plan.price,
        plan_id=plan.id,
        expected_recipient_alias="GYM-PRINCIPAL",
        ttl_minutes=15,
        notes=None,
        actor=admin,
    )
    ref_exp = create_payment_reference(
        db_session,
        customer_id=c1.id,
        concept_type="PRODUCT",
        concept="Agua",
        expected_amount=Decimal("5000.00"),
        plan_id=None,
        expected_recipient_alias="GYM-PRINCIPAL",
        ttl_minutes=15,
        notes=None,
        actor=admin,
    )
    ref_exp.expires_at = utc_now() - timedelta(minutes=2)
    db_session.commit()

    summary = reconcile_movements(
        db_session,
        movements=[
            BankMovement(
                provider_tx_id="TX-REC-1",
                reference=ref_ok.payment_reference,
                amount=plan.price,
                occurred_at=utc_now(),
                recipient_alias="GYM-PRINCIPAL",
            ),
            BankMovement(
                provider_tx_id="TX-ORPHAN-1",
                reference=None,
                amount=Decimal("90000.00"),
                occurred_at=utc_now(),
                recipient_alias="GYM-PRINCIPAL",
            ),
        ],
        actor=admin,
    )
    assert summary["paid"] == 1
    assert summary["expired"] == 1
    assert summary["unmatched"] == 1

    db_session.refresh(ref_ok)
    db_session.refresh(ref_exp)
    assert ref_ok.status == "PAID"
    assert ref_exp.status == "EXPIRED"
    unmatched = db_session.scalar(
        select(PaymentAuditLog).where(PaymentAuditLog.action == "UNMATCHED_MOVEMENT")
    )
    assert unmatched is not None


def test_cash_confirmation_marks_paid_and_blocks_reuse(db_session: Session) -> None:
    attempt_limiter.reset()
    admin, c1, _, plan = _setup_entities(db_session)
    ref = create_payment_reference(
        db_session,
        customer_id=c1.id,
        concept_type="MEMBERSHIP",
        concept="Mensualidad efectivo",
        expected_amount=plan.price,
        plan_id=plan.id,
        expected_recipient_alias="GYM-PRINCIPAL",
        ttl_minutes=15,
        notes=None,
        actor=admin,
    )
    paid = confirm_cash_reference(
        db_session,
        payment_reference=ref.payment_reference,
        customer_id=c1.id,
        received_amount=plan.price,
        actor=admin,
    )
    assert paid.status == "PAID"
    assert paid.payment_id is not None
    assert paid.membership_id is not None
    assert paid.provider_tx_id == f"CASH-{ref.payment_reference}"

    with pytest.raises(AppError) as exc:
        confirm_cash_reference(
            db_session,
            payment_reference=ref.payment_reference,
            customer_id=c1.id,
            received_amount=plan.price,
            actor=admin,
        )
    assert exc.value.code == "REFERENCE_ALREADY_PAID"


class _FailingProvider(PaymentProvider):
    def find_movement_by_reference(self, reference: str) -> BankMovement | None:
        raise RuntimeError("Banco temporalmente no disponible")

    def list_movements_since(self, since):
        return []


def _make_other_user(db: Session) -> User:
    rec_role = db.scalar(select(Role).where(Role.code == "RECEPTIONIST"))
    assert rec_role is not None
    u = User(
        role_id=rec_role.id,
        username="rec_token_test",
        email="rec_token@gym.local",
        full_name="Recepcion Token",
        password_hash=hash_password("Pass1234!"),
        is_active=True,
        revoked_jtis=[],
    )
    db.add(u)
    db.commit()
    return u


def test_validation_token_security_lifecycle_and_absent_in_logs(
    db_session: Session, caplog: pytest.LogCaptureFixture
) -> None:
    attempt_limiter.reset()
    caplog.set_level(logging.INFO)
    admin, c1, _, plan = _setup_entities(db_session)
    other_actor = _make_other_user(db_session)
    provider = InMemoryStatementProvider()

    ref_a = create_payment_reference(
        db_session,
        customer_id=c1.id,
        concept_type="MEMBERSHIP",
        concept="Ref A",
        expected_amount=plan.price,
        plan_id=plan.id,
        expected_recipient_alias="GYM-PRINCIPAL",
        ttl_minutes=15,
        notes=None,
        actor=admin,
        ip_address="10.0.0.1",
    )
    ref_b = create_payment_reference(
        db_session,
        customer_id=c1.id,
        concept_type="PRODUCT",
        concept="Ref B",
        expected_amount=Decimal("5000.00"),
        plan_id=None,
        expected_recipient_alias="GYM-PRINCIPAL",
        ttl_minutes=15,
        notes=None,
        actor=admin,
        ip_address="10.0.0.1",
    )

    # 1. Segundo token invalida al primero
    t1 = issue_validation_token(
        db_session,
        payment_reference=ref_a.payment_reference,
        actor=admin,
        ip_address="10.0.0.1",
    )
    t2 = issue_validation_token(
        db_session,
        payment_reference=ref_a.payment_reference,
        actor=admin,
        ip_address="10.0.0.1",
    )
    raw1, raw2 = t1["validation_token"], t2["validation_token"]
    assert raw1 != raw2

    # Solo hash SHA-256 guardado en BD, nunca el token en claro
    stored_rows = db_session.scalars(select(PaymentValidationToken)).all()
    assert len(stored_rows) == 2
    hashes = {r.token_hash for r in stored_rows}
    assert hashlib.sha256(raw1.encode("utf-8")).hexdigest() in hashes
    assert hashlib.sha256(raw2.encode("utf-8")).hexdigest() in hashes
    assert raw1 not in hashes and raw2 not in hashes

    # Intentar usar t1 (invalidado por t2) -> 409 VALIDATION_TOKEN_INVALIDATED
    with pytest.raises(AppError) as exc_inv:
        validate_payment_reference(
            db_session,
            payment_reference=ref_a.payment_reference,
            validation_token=raw1,
            customer_id=c1.id,
            claimed_amount=plan.price,
            claimed_recipient_alias="GYM-PRINCIPAL",
            provider=provider,
            actor=admin,
            ip_address="10.0.0.1",
        )
    assert exc_inv.value.code == "VALIDATION_TOKEN_INVALIDATED"

    # 2. Token de otra referencia -> 409 VALIDATION_TOKEN_WRONG_REFERENCE
    with pytest.raises(AppError) as exc_ref:
        validate_payment_reference(
            db_session,
            payment_reference=ref_b.payment_reference,
            validation_token=raw2,
            customer_id=c1.id,
            claimed_amount=Decimal("5000.00"),
            claimed_recipient_alias="GYM-PRINCIPAL",
            provider=provider,
            actor=admin,
            ip_address="10.0.0.1",
        )
    assert exc_ref.value.code == "VALIDATION_TOKEN_WRONG_REFERENCE"

    # 3. Token de otro actor -> 403 VALIDATION_TOKEN_WRONG_ACTOR
    with pytest.raises(AppError) as exc_actor:
        validate_payment_reference(
            db_session,
            payment_reference=ref_a.payment_reference,
            validation_token=raw2,
            customer_id=c1.id,
            claimed_amount=plan.price,
            claimed_recipient_alias="GYM-PRINCIPAL",
            provider=provider,
            actor=other_actor,
            ip_address="10.0.0.1",
        )
    assert exc_actor.value.code == "VALIDATION_TOKEN_WRONG_ACTOR"

    # 4. Token desde otra IP -> 403 VALIDATION_TOKEN_IP_MISMATCH
    with pytest.raises(AppError) as exc_ip:
        validate_payment_reference(
            db_session,
            payment_reference=ref_a.payment_reference,
            validation_token=raw2,
            customer_id=c1.id,
            claimed_amount=plan.price,
            claimed_recipient_alias="GYM-PRINCIPAL",
            provider=provider,
            actor=admin,
            ip_address="10.0.0.99",
        )
    assert exc_ip.value.code == "VALIDATION_TOKEN_IP_MISMATCH"

    # 5. Token expirado (>2 min) -> 422 VALIDATION_TOKEN_EXPIRED
    tok_row2 = db_session.scalar(
        select(PaymentValidationToken).where(
            PaymentValidationToken.token_hash == hashlib.sha256(raw2.encode("utf-8")).hexdigest()
        )
    )
    assert tok_row2 is not None
    tok_row2.expires_at = utc_now() - timedelta(seconds=1)
    db_session.commit()

    with pytest.raises(AppError) as exc_exp:
        validate_payment_reference(
            db_session,
            payment_reference=ref_a.payment_reference,
            validation_token=raw2,
            customer_id=c1.id,
            claimed_amount=plan.price,
            claimed_recipient_alias="GYM-PRINCIPAL",
            provider=provider,
            actor=admin,
            ip_address="10.0.0.1",
        )
    assert exc_exp.value.code == "VALIDATION_TOKEN_EXPIRED"

    # 6. Fallo del banco: el token se marca CONSUMED antes de llamar y NO se puede reutilizar; ref sigue PENDING
    t3 = issue_validation_token(
        db_session,
        payment_reference=ref_a.payment_reference,
        actor=admin,
        ip_address="10.0.0.1",
    )
    raw3 = t3["validation_token"]
    with pytest.raises(AppError) as exc_prov:
        validate_payment_reference(
            db_session,
            payment_reference=ref_a.payment_reference,
            validation_token=raw3,
            customer_id=c1.id,
            claimed_amount=plan.price,
            claimed_recipient_alias="GYM-PRINCIPAL",
            provider=_FailingProvider(),
            actor=admin,
            ip_address="10.0.0.1",
        )
    assert exc_prov.value.code == "PROVIDER_UNAVAILABLE"
    db_session.refresh(ref_a)
    assert ref_a.status == "PENDING"
    assert db_session.scalar(select(Membership).where(Membership.customer_id == c1.id)) is None

    # Reutilizar t3 tras fallo bancario -> 409 VALIDATION_TOKEN_CONSUMED
    with pytest.raises(AppError) as exc_reuse:
        validate_payment_reference(
            db_session,
            payment_reference=ref_a.payment_reference,
            validation_token=raw3,
            customer_id=c1.id,
            claimed_amount=plan.price,
            claimed_recipient_alias="GYM-PRINCIPAL",
            provider=provider,
            actor=admin,
            ip_address="10.0.0.1",
        )
    assert exc_reuse.value.code == "VALIDATION_TOKEN_CONSUMED"

    # 7. Emitir t4 y confirmar pago válido -> PAID y membresía activada
    provider.add_movement(
        BankMovement(
            provider_tx_id="TX-TOK-OK",
            reference=ref_a.payment_reference,
            amount=plan.price,
            occurred_at=utc_now(),
            recipient_alias="GYM-PRINCIPAL",
        )
    )
    t4 = issue_validation_token(
        db_session,
        payment_reference=ref_a.payment_reference,
        actor=admin,
        ip_address="10.0.0.1",
    )
    raw4 = t4["validation_token"]
    paid = validate_payment_reference(
        db_session,
        payment_reference=ref_a.payment_reference,
        validation_token=raw4,
        customer_id=c1.id,
        claimed_amount=plan.price,
        claimed_recipient_alias="GYM-PRINCIPAL",
        provider=provider,
        actor=admin,
        ip_address="10.0.0.1",
    )
    assert paid.status == "PAID"
    assert paid.membership_id is not None

    # Emitir token sobre referencia PAID -> 422 REFERENCE_NOT_PENDING
    with pytest.raises(AppError) as exc_paid_issue:
        issue_validation_token(
            db_session,
            payment_reference=ref_a.payment_reference,
            actor=admin,
            ip_address="10.0.0.1",
        )
    assert exc_paid_issue.value.code == "REFERENCE_NOT_PENDING"

    # 8. Ningún token en claro en payment_audit_log, audit_logs ni caplog
    all_pay_audits = json.dumps(
        [
            {"action": a.action, "details": a.details}
            for a in db_session.scalars(select(PaymentAuditLog)).all()
        ]
    )
    all_sys_audits = json.dumps(
        [
            {"action": a.action, "new": a.new_values}
            for a in db_session.scalars(select(AuditLog)).all()
        ]
    )
    for secret_tok in (raw1, raw2, raw3, raw4):
        assert secret_tok not in all_pay_audits
        assert secret_tok not in all_sys_audits
        assert secret_tok not in caplog.text


def test_validation_token_api_endpoints(client, db_session: Session) -> None:
    attempt_limiter.reset()
    login = client.post("/api/v1/auth/login", json={"username": "admin", "password": "Admin1234!"})
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
    c = client.post(
        "/api/v1/customers",
        headers=headers,
        json={
            "first_name": "Token",
            "last_name": "Tester",
            "document_number": "44556677",
            "phone": "3004455667",
            "data_consent": True,
        },
    ).json()
    plans = client.get("/api/v1/membership-plans", headers=headers).json()
    mens = next(p for p in plans if p["name"] == "Mensualidad")

    ref_resp = client.post(
        "/api/v1/payment-references",
        headers=headers,
        json={
            "customer_id": c["id"],
            "concept_type": "MEMBERSHIP",
            "concept": "Mensualidad API Token",
            "expected_amount": mens["price"],
            "plan_id": mens["id"],
            "expected_recipient_alias": "GYM-PRINCIPAL",
        },
    )
    assert ref_resp.status_code == 201
    ref_code = ref_resp.json()["payment_reference"]

    # Emitir token vía HTTP
    tok_resp = client.post(
        f"/api/v1/payment-references/{ref_code}/validation-tokens",
        headers=headers,
    )
    assert tok_resp.status_code == 201
    tok_data = tok_resp.json()
    assert len(tok_data["validation_token"]) >= 32
    assert tok_data["payment_reference"] == ref_code

    # Sin validation_token -> 422 VALIDATION_ERROR
    missing_tok = client.post(
        "/api/v1/payment-references/validate",
        headers=headers,
        json={
            "payment_reference": ref_code,
            "customer_id": c["id"],
            "claimed_amount": mens["price"],
        },
    )
    assert missing_tok.status_code == 422
