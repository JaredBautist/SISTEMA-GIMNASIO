"""Servicio transaccional de pagos, comprobantes consecutivos, idempotencia y anulaciones (RN-PAY-01..04, RN-FIN-01)."""

from decimal import Decimal
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.audit import record_audit
from app.core.errors import AppError
from app.core.timezone import get_zone, utc_now
from app.db.models import (
    Customer,
    FinancialCategory,
    FinancialTransaction,
    GymSettings,
    Membership,
    Payment,
    PaymentReceipt,
    User,
)
from app.modules.payments.printer import DISCLAIMER_TEXT
from app.modules.settings.router import get_or_create_gym_settings


def _get_or_create_customer_payments_category(db: Session) -> FinancialCategory:
    cat = db.scalar(
        select(FinancialCategory).where(
            FinancialCategory.type == "INCOME",
            FinancialCategory.is_system == True,  # noqa: E712
        )
    )
    if not cat:
        cat = db.scalar(
            select(FinancialCategory).where(FinancialCategory.name == "Pagos de Clientes")
        )
    if not cat:
        cat = FinancialCategory(
            name="Pagos de Clientes",
            type="INCOME",
            is_system=True,
            is_active=True,
        )
        db.add(cat)
        db.flush()
    return cat


def create_payment_in_tx(
    db: Session,
    *,
    customer_id: int,
    membership: Membership | None,
    concept: str,
    amount: Decimal,
    payment_method: str,
    payment_method_detail: str | None,
    idempotency_key: str,
    notes: str | None,
    actor: User,
) -> Payment:
    # RN-PAY-03: Verificación previa de idempotencia
    existing = db.scalar(select(Payment).where(Payment.idempotency_key == idempotency_key))
    if existing:
        return existing

    customer = db.get(Customer, customer_id)
    if not customer:
        raise AppError("CUSTOMER_NOT_FOUND", "Cliente no encontrado.", 404)

    if amount <= 0:
        raise AppError("INVALID_AMOUNT", "El valor del pago debe ser mayor a cero.", 422)

    # Bloqueo ligero sobre gym_settings singleton para secuencia sin saltos de comprobantes
    cfg = db.scalar(select(GymSettings).where(GymSettings.id == 1).with_for_update())
    if not cfg:
        cfg = get_or_create_gym_settings(db)

    now = utc_now()
    payment = Payment(
        customer_id=customer.id,
        membership_id=membership.id if membership else None,
        concept=concept.strip(),
        amount=Decimal(amount),
        payment_method=payment_method,
        payment_method_detail=payment_method_detail,
        paid_at=now,
        status="COMPLETED",
        idempotency_key=idempotency_key,
        registered_by=actor.id,
        notes=notes,
    )
    db.add(payment)
    db.flush()

    next_seq = (db.scalar(select(func.count(PaymentReceipt.id))) or 0) + 1
    receipt_number = f"REC-{next_seq:06d}"
    local_dt = now.astimezone(get_zone(cfg.timezone)).strftime("%Y-%m-%d %H:%M:%S")

    snapshot = {
        "gym_name": cfg.gym_name,
        "gym_tax_id": cfg.tax_id,
        "gym_address": cfg.address,
        "gym_phone": cfg.phone,
        "receipt_number": receipt_number,
        "issued_at_local": local_dt,
        "customer_id": customer.id,
        "customer_name": f"{customer.first_name} {customer.last_name}",
        "customer_document": customer.document_number,
        "concept": payment.concept,
        "amount": f"{payment.amount:.2f}",
        "payment_method": payment.payment_method,
        "membership_plan": membership.plan_name_snapshot if membership else None,
        "membership_start": str(membership.start_date) if membership else None,
        "membership_end": str(membership.end_date) if membership else None,
        "registered_by": actor.full_name,
        "disclaimer": DISCLAIMER_TEXT,
    }

    receipt = PaymentReceipt(
        payment_id=payment.id,
        receipt_number=receipt_number,
        issued_at=now,
        print_status="PENDING",
        printer_width_mm=cfg.printer_width_mm,
        receipt_snapshot=snapshot,
    )
    db.add(receipt)

    # RN-FIN-01 / FR-FIN-01: Reflejo automático 1:1 en contabilidad básica sin doble conteo
    sys_cat = _get_or_create_customer_payments_category(db)
    fin_tx = FinancialTransaction(
        type="INCOME",
        category_id=sys_cat.id,
        payment_id=payment.id,
        concept=f"{payment.concept} ({receipt_number})",
        amount=payment.amount,
        payment_method=payment.payment_method,
        transaction_at=now,
        status="ACTIVE",
        registered_by=actor.id,
        notes=notes,
    )
    db.add(fin_tx)
    db.flush()

    record_audit(
        db,
        user_id=actor.id,
        action="PAYMENT_REGISTERED",
        entity_type="payments",
        entity_id=payment.id,
        new_values={
            "receipt_number": receipt_number,
            "amount": str(payment.amount),
            "method": payment.payment_method,
            "customer_id": customer.id,
            "membership_id": payment.membership_id,
        },
    )
    return payment


def void_payment_in_tx(db: Session, *, payment_id: int, void_reason: str, actor: User) -> Payment:
    payment = db.get(Payment, payment_id)
    if not payment:
        raise AppError("PAYMENT_NOT_FOUND", "Pago no encontrado.", 404)
    if payment.status == "VOIDED":
        raise AppError("PAYMENT_ALREADY_VOIDED", "El pago ya se encuentra anulado.", 409)

    reason = void_reason.strip()
    if len(reason) < 5:
        raise AppError(
            "INVALID_VOID_REASON",
            "Debe proporcionar un motivo de anulación de al menos 5 caracteres.",
            422,
        )

    fin_tx = db.scalar(
        select(FinancialTransaction).where(FinancialTransaction.payment_id == payment.id)
    )
    if fin_tx and fin_tx.cash_closing_id is not None:
        # RN-PAY-02: No se puede anular directamente un pago ya cerrado en caja
        raise AppError(
            "PAYMENT_IN_CLOSED_CASH",
            "No se puede anular un pago incluido en un cierre de caja confirmado. Registre un egreso de ajuste.",
            422,
            {"cash_closing_id": fin_tx.cash_closing_id},
        )

    now = utc_now()
    payment.status = "VOIDED"
    payment.voided_by = actor.id
    payment.voided_at = now
    payment.void_reason = reason

    if fin_tx:
        fin_tx.status = "VOIDED"

    cancelled_membership_id: int | None = None
    if payment.membership_id:
        other_valid = db.scalar(
            select(Payment.id).where(
                Payment.membership_id == payment.membership_id,
                Payment.status == "COMPLETED",
                Payment.id != payment.id,
            )
        )
        if not other_valid:
            mem = db.get(Membership, payment.membership_id)
            if mem and mem.status != "CANCELLED":
                mem.status = "CANCELLED"
                cancelled_membership_id = mem.id

    record_audit(
        db,
        user_id=actor.id,
        action="PAYMENT_VOIDED",
        entity_type="payments",
        entity_id=payment.id,
        old_values={"status": "COMPLETED"},
        new_values={
            "status": "VOIDED",
            "void_reason": reason,
            "cancelled_membership_id": cancelled_membership_id,
        },
    )
    return payment
