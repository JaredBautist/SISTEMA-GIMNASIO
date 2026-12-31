"""Router HTTP para referencias de pago seguras (/api/v1/payment-references)."""

from datetime import datetime
from decimal import Decimal
from typing import Any, Literal

from fastapi import APIRouter, Depends, Query, Request, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.db.models import PaymentAuditLog, PaymentReference, User
from app.db.session import get_db
from app.modules.auth.deps import require_permission
from app.modules.payment_references.provider import (
    BankMovement,
    PaymentProvider,
    get_payment_provider,
)
from app.modules.payment_references.service import (
    DEFAULT_TTL_MINUTES,
    confirm_cash_reference,
    create_payment_reference,
    issue_validation_token,
    reconcile_movements,
    validate_payment_reference,
)

router = APIRouter(prefix="/payment-references", tags=["Payment References"])


class PaymentReferenceCreate(BaseModel):
    customer_id: int
    concept_type: Literal["MEMBERSHIP", "REGISTRATION", "CLASS", "PRODUCT"]
    concept: str = Field(..., min_length=2, max_length=200)
    expected_amount: Decimal = Field(..., gt=0)
    plan_id: int | None = None
    expected_recipient_alias: str | None = Field(default=None, max_length=120)
    ttl_minutes: int = Field(default=DEFAULT_TTL_MINUTES, ge=1, le=1440)
    notes: str | None = None


class PaymentReferenceOut(BaseModel):
    id: int
    payment_reference: str
    customer_id: int
    plan_id: int | None
    concept_type: str
    concept: str
    expected_amount: Decimal
    expected_recipient_alias: str | None
    status: str
    anomaly_flags: list[str]
    provider_tx_id: str | None
    payment_id: int | None
    membership_id: int | None
    created_by: int
    validated_by: int | None
    created_at: datetime
    expires_at: datetime
    confirmed_at: datetime | None


class ValidationTokenOut(BaseModel):
    payment_reference: str
    validation_token: str
    nonce: str
    expires_at: datetime


class ValidateReceiptRequest(BaseModel):
    payment_reference: str = Field(..., min_length=8, max_length=64)
    validation_token: str = Field(..., min_length=16, max_length=128)
    customer_id: int
    claimed_amount: Decimal | None = Field(default=None, gt=0)
    claimed_recipient_alias: str | None = Field(default=None, max_length=120)


class ConfirmCashRequest(BaseModel):
    payment_reference: str = Field(..., min_length=8, max_length=64)
    customer_id: int
    received_amount: Decimal = Field(..., gt=0)


class StatementMovementInput(BaseModel):
    provider_tx_id: str = Field(..., min_length=3, max_length=120)
    reference: str | None = Field(default=None, max_length=64)
    amount: Decimal = Field(..., gt=0)
    occurred_at: datetime
    recipient_alias: str | None = Field(default=None, max_length=120)
    payment_method: Literal["CASH", "TRANSFER", "OTHER"] = "TRANSFER"


class ReconcileRequest(BaseModel):
    movements: list[StatementMovementInput] | None = None
    since: datetime | None = None


def _client_meta(request: Request) -> tuple[str | None, str | None]:
    return (
        request.client.host if request.client else None,
        request.headers.get("User-Agent"),
    )


@router.post("", response_model=PaymentReferenceOut, status_code=status.HTTP_201_CREATED)
def create_reference_endpoint(
    payload: PaymentReferenceCreate,
    request: Request,
    current_user: User = Depends(require_permission("payments:create")),
    db: Session = Depends(get_db),
) -> PaymentReference:
    ip, ua = _client_meta(request)
    return create_payment_reference(
        db,
        customer_id=payload.customer_id,
        concept_type=payload.concept_type,
        concept=payload.concept,
        expected_amount=payload.expected_amount,
        plan_id=payload.plan_id,
        expected_recipient_alias=payload.expected_recipient_alias,
        ttl_minutes=payload.ttl_minutes,
        notes=payload.notes,
        actor=current_user,
        ip_address=ip,
        user_agent=ua,
    )


@router.get("/audit-log/entries")
def list_payment_audit_log(
    reference_code: str | None = Query(default=None),
    action: str | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
    _: User = Depends(require_permission("payments:void")),
    db: Session = Depends(get_db),
) -> list[dict[str, Any]]:
    stmt = select(PaymentAuditLog).order_by(PaymentAuditLog.id.desc()).limit(limit)
    if reference_code:
        stmt = stmt.where(PaymentAuditLog.payment_reference_code == reference_code.strip())
    if action:
        stmt = stmt.where(PaymentAuditLog.action == action.strip())
    rows = db.scalars(stmt).all()
    return [
        {
            "id": r.id,
            "payment_reference_id": r.payment_reference_id,
            "payment_reference_code": r.payment_reference_code,
            "action": r.action,
            "actor_id": r.actor_id,
            "customer_id": r.customer_id,
            "ip_address": r.ip_address,
            "user_agent": r.user_agent,
            "result": r.result,
            "details": r.details,
            "created_at": r.created_at,
        }
        for r in rows
    ]


@router.get("/{payment_reference}", response_model=PaymentReferenceOut)
def get_reference_status(
    payment_reference: str,
    _: User = Depends(require_permission("payments:read")),
    db: Session = Depends(get_db),
) -> PaymentReference:
    ref = db.scalar(
        select(PaymentReference).where(
            PaymentReference.payment_reference == payment_reference.strip()
        )
    )
    if not ref:
        raise AppError("REFERENCE_NOT_FOUND", "Referencia de pago no encontrada.", 404)
    return ref


@router.post(
    "/{payment_reference}/validation-tokens",
    response_model=ValidationTokenOut,
    status_code=status.HTTP_201_CREATED,
)
def issue_validation_token_endpoint(
    payment_reference: str,
    request: Request,
    current_user: User = Depends(require_permission("payments:create")),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    ip, ua = _client_meta(request)
    return issue_validation_token(
        db,
        payment_reference=payment_reference,
        actor=current_user,
        ip_address=ip,
        user_agent=ua,
    )


@router.post("/validate", response_model=PaymentReferenceOut)
def validate_receipt_endpoint(
    payload: ValidateReceiptRequest,
    request: Request,
    current_user: User = Depends(require_permission("payments:create")),
    provider: PaymentProvider = Depends(get_payment_provider),
    db: Session = Depends(get_db),
) -> PaymentReference:
    ip, ua = _client_meta(request)
    return validate_payment_reference(
        db,
        payment_reference=payload.payment_reference,
        validation_token=payload.validation_token,
        customer_id=payload.customer_id,
        claimed_amount=payload.claimed_amount,
        claimed_recipient_alias=payload.claimed_recipient_alias,
        provider=provider,
        actor=current_user,
        ip_address=ip,
        user_agent=ua,
    )


@router.post("/confirm-cash", response_model=PaymentReferenceOut)
def confirm_cash_endpoint(
    payload: ConfirmCashRequest,
    request: Request,
    current_user: User = Depends(require_permission("payments:create")),
    db: Session = Depends(get_db),
) -> PaymentReference:
    ip, ua = _client_meta(request)
    return confirm_cash_reference(
        db,
        payment_reference=payload.payment_reference,
        customer_id=payload.customer_id,
        received_amount=payload.received_amount,
        actor=current_user,
        ip_address=ip,
        user_agent=ua,
    )


@router.post("/reconcile")
def reconcile_endpoint(
    payload: ReconcileRequest,
    current_user: User = Depends(require_permission("payments:void")),
    provider: PaymentProvider = Depends(get_payment_provider),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    if payload.movements is not None:
        mvs = [
            BankMovement(
                provider_tx_id=m.provider_tx_id,
                reference=m.reference,
                amount=m.amount,
                occurred_at=m.occurred_at,
                recipient_alias=m.recipient_alias,
                payment_method=m.payment_method,
            )
            for m in payload.movements
        ]
    else:
        from datetime import datetime, timezone

        since = payload.since or datetime(2000, 1, 1, tzinfo=timezone.utc)
        mvs = provider.list_movements_since(since)
    return reconcile_movements(db, movements=mvs, actor=current_user)
