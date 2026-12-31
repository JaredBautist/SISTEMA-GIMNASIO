"""Pruebas unitarias e integración de vinculación segura de pagos."""

from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from decimal import Decimal
from pathlib import Path

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker

from app.core.errors import AppError
from app.core.timezone import utc_now
from app.db.models import Customer, Membership, MembershipPlan, PaymentAuditLog, PaymentReference, User
from app.db.seed import seed_database
from app.db.session import Base
from app.modules.payment_references.provider import BankMovement, InMemoryStatementProvider
from app.modules.payment_references.service import (
    attempt_limiter,
    confirm_cash_reference,
    create_payment_reference,
    generate_payment_reference,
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

    # Sin movimiento en proveedor no se confirma ni activa membresía
    with pytest.raises(AppError) as exc_missing:
        validate_payment_reference(
            db_session,
            payment_reference=ref.payment_reference,
            customer_id=c1.id,
            claimed_amount=plan.price,
            claimed_recipient_alias="GYM-PRINCIPAL",
            provider=provider,
            actor=admin,
            ip_address="127.0.0.1",
        )
    assert exc_missing.value.code == "MOVEMENT_NOT_VERIFIED"
    assert db_session.scalar(select(Membership).where(Membership.customer_id == c1.id)) is None

    # Ahora el proveedor oficial confirma el movimiento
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
    paid = validate_payment_reference(
        db_session,
        payment_reference=ref.payment_reference,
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
    with pytest.raises(AppError) as exc:
        validate_payment_reference(
            db_session,
            payment_reference=ref.payment_reference,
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
        ref_code = ref.payment_reference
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
