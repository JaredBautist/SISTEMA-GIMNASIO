"""Routers HTTP de Pagos (/api/v1/payments) y Comprobantes (/api/v1/receipts)."""

from datetime import date, datetime
from decimal import Decimal
from typing import Any, Literal

from fastapi import APIRouter, Depends, Header, Query, status
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.core.pagination import PaginatedResponse
from app.core.timezone import date_range_bounds_utc, utc_now
from app.db.models import Customer, Membership, Payment, PaymentReceipt, User
from app.db.session import get_db
from app.modules.auth.deps import require_permission
from app.modules.payments.printer import (
    dispatch_print,
    format_html_ticket,
    format_text_ticket,
)
from app.modules.payments.service import create_payment_in_tx, void_payment_in_tx
from app.modules.settings.router import get_or_create_gym_settings

payments_router = APIRouter(prefix="/payments", tags=["Payments"])
receipts_router = APIRouter(prefix="/receipts", tags=["Receipts"])


class PaymentCreateRequest(BaseModel):
    customer_id: int
    membership_id: int | None = None
    concept: str = Field(..., min_length=2, max_length=200)
    amount: Decimal = Field(..., gt=0)
    payment_method: Literal["CASH", "TRANSFER", "OTHER"]
    payment_method_detail: str | None = Field(default=None, max_length=100)
    idempotency_key: str | None = Field(default=None, min_length=8, max_length=64)
    notes: str | None = None


class VoidPaymentRequest(BaseModel):
    void_reason: str = Field(..., min_length=5, max_length=255)


class PaymentOut(BaseModel):
    id: int
    customer_id: int
    customer_name: str | None = None
    membership_id: int | None
    concept: str
    amount: Decimal
    payment_method: str
    payment_method_detail: str | None
    paid_at: datetime
    status: str
    idempotency_key: str
    registered_by: int
    receipt_number: str | None
    voided_by: int | None
    voided_at: datetime | None
    void_reason: str | None
    notes: str | None


def _serialize_payment(payment: Payment, customer_name: str | None = None) -> PaymentOut:
    return PaymentOut(
        id=payment.id,
        customer_id=payment.customer_id,
        customer_name=customer_name,
        membership_id=payment.membership_id,
        concept=payment.concept,
        amount=payment.amount,
        payment_method=payment.payment_method,
        payment_method_detail=payment.payment_method_detail,
        paid_at=payment.paid_at,
        status=payment.status,
        idempotency_key=payment.idempotency_key,
        registered_by=payment.registered_by,
        receipt_number=payment.receipt.receipt_number if payment.receipt else None,
        voided_by=payment.voided_by,
        voided_at=payment.voided_at,
        void_reason=payment.void_reason,
        notes=payment.notes,
    )


@payments_router.get("", response_model=PaginatedResponse[PaymentOut])
def list_payments(
    from_date: date | None = Query(default=None),
    to_date: date | None = Query(default=None),
    customer_id: int | None = Query(default=None),
    method: str | None = Query(default=None, pattern="^(CASH|TRANSFER|OTHER)$"),
    status_filter: str | None = Query(default=None, alias="status", pattern="^(COMPLETED|VOIDED)$"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    _: User = Depends(require_permission("payments:read")),
    db: Session = Depends(get_db),
) -> PaginatedResponse[PaymentOut]:
    cfg = get_or_create_gym_settings(db)
    stmt = select(Payment, Customer).join(Customer, Customer.id == Payment.customer_id)

    if customer_id is not None:
        stmt = stmt.where(Payment.customer_id == customer_id)
    if method:
        stmt = stmt.where(Payment.payment_method == method)
    if status_filter:
        stmt = stmt.where(Payment.status == status_filter)
    if from_date or to_date:
        start_d = from_date or date(2000, 1, 1)
        end_d = to_date or date(2100, 12, 31)
        start_utc, end_utc = date_range_bounds_utc(start_d, end_d, cfg.timezone)
        stmt = stmt.where(Payment.paid_at >= start_utc, Payment.paid_at < end_utc)

    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    rows = db.execute(
        stmt.order_by(Payment.paid_at.desc(), Payment.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    items = [_serialize_payment(p, f"{c.first_name} {c.last_name}") for p, c in rows]
    return PaginatedResponse.build(items, total, page, page_size)


@payments_router.post("", response_model=PaymentOut, status_code=status.HTTP_201_CREATED)
def register_payment(
    payload: PaymentCreateRequest,
    idempotency_header: str | None = Header(default=None, alias="Idempotency-Key"),
    current_user: User = Depends(require_permission("payments:create")),
    db: Session = Depends(get_db),
) -> PaymentOut:
    idem_key = (payload.idempotency_key or idempotency_header or "").strip()
    if len(idem_key) < 8:
        raise AppError(
            "MISSING_IDEMPOTENCY_KEY",
            "Se requiere idempotency_key (mínimo 8 caracteres) en el body o header Idempotency-Key.",
            422,
        )

    membership: Membership | None = None
    if payload.membership_id is not None:
        membership = db.get(Membership, payload.membership_id)
        if not membership or membership.customer_id != payload.customer_id:
            raise AppError(
                "MEMBERSHIP_MISMATCH",
                "La membresía indicada no existe o no pertenece al cliente.",
                422,
            )

    try:
        payment = create_payment_in_tx(
            db,
            customer_id=payload.customer_id,
            membership=membership,
            concept=payload.concept,
            amount=payload.amount,
            payment_method=payload.payment_method,
            payment_method_detail=payload.payment_method_detail,
            idempotency_key=idem_key,
            notes=payload.notes,
            actor=current_user,
        )
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        existing = db.scalar(select(Payment).where(Payment.idempotency_key == idem_key))
        if existing:
            cust = db.get(Customer, existing.customer_id)
            return _serialize_payment(
                existing, f"{cust.first_name} {cust.last_name}" if cust else None
            )
        raise AppError("PAYMENT_CONFLICT", "Conflicto al registrar el pago.", 409) from exc

    db.refresh(payment)
    cust = db.get(Customer, payment.customer_id)
    return _serialize_payment(payment, f"{cust.first_name} {cust.last_name}" if cust else None)


@payments_router.post("/{payment_id}/void", response_model=PaymentOut)
def void_payment(
    payment_id: int,
    payload: VoidPaymentRequest,
    current_user: User = Depends(require_permission("payments:void")),
    db: Session = Depends(get_db),
) -> PaymentOut:
    payment = void_payment_in_tx(
        db, payment_id=payment_id, void_reason=payload.void_reason, actor=current_user
    )
    db.commit()
    db.refresh(payment)
    cust = db.get(Customer, payment.customer_id)
    return _serialize_payment(payment, f"{cust.first_name} {cust.last_name}" if cust else None)


def _get_receipt_or_404(db: Session, payment_id: int) -> PaymentReceipt:
    receipt = db.scalar(select(PaymentReceipt).where(PaymentReceipt.payment_id == payment_id))
    if not receipt:
        raise AppError("RECEIPT_NOT_FOUND", "Comprobante no encontrado para este pago.", 404)
    return receipt


@receipts_router.get("/{payment_id}")
def get_receipt(
    payment_id: int,
    width_mm: int | None = Query(default=None, ge=58, le=80),
    _: User = Depends(require_permission("payments:read")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    receipt = _get_receipt_or_404(db, payment_id)
    cfg = get_or_create_gym_settings(db)
    width = width_mm if width_mm in (58, 80) else cfg.printer_width_mm
    return {
        "payment_id": receipt.payment_id,
        "receipt_number": receipt.receipt_number,
        "issued_at": receipt.issued_at,
        "print_status": receipt.print_status,
        "printed_at": receipt.printed_at,
        "printer_width_mm": width,
        "snapshot": receipt.receipt_snapshot,
        "text_ticket": format_text_ticket(receipt.receipt_snapshot, width),
        "html_ticket": format_html_ticket(receipt.receipt_snapshot, width),
    }


@receipts_router.get("/{payment_id}/html", response_class=HTMLResponse)
def get_receipt_html(
    payment_id: int,
    width_mm: int | None = Query(default=None, ge=58, le=80),
    _: User = Depends(require_permission("payments:read")),
    db: Session = Depends(get_db),
) -> HTMLResponse:
    receipt = _get_receipt_or_404(db, payment_id)
    cfg = get_or_create_gym_settings(db)
    width = width_mm if width_mm in (58, 80) else cfg.printer_width_mm
    return HTMLResponse(content=format_html_ticket(receipt.receipt_snapshot, width))


@receipts_router.post("/{payment_id}/print")
def print_receipt(
    payment_id: int,
    _: User = Depends(require_permission("receipts:print")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    receipt = _get_receipt_or_404(db, payment_id)
    cfg = get_or_create_gym_settings(db)
    result = dispatch_print(receipt.receipt_snapshot, cfg)

    receipt.printer_width_mm = result.width_mm
    if result.printed:
        receipt.print_status = "PRINTED"
        receipt.printed_at = utc_now()
    else:
        receipt.print_status = "FAILED"

    db.commit()
    db.refresh(receipt)

    return {
        "payment_id": receipt.payment_id,
        "receipt_number": receipt.receipt_number,
        "printed": result.printed,
        "print_status": receipt.print_status,
        "mode_used": result.mode_used,
        "width_mm": result.width_mm,
        "error_message": result.error_message,
        "fallback_browser_available": True,
        "text_ticket": result.text_ticket,
        "html_ticket": result.html_ticket,
    }
