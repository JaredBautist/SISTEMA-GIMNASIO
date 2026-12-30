"""Routers HTTP de Planes (/api/v1/membership-plans) y Membresías (/api/v1/memberships)."""

from datetime import date, datetime, timedelta
from decimal import Decimal
from typing import Literal

from fastapi import APIRouter, Depends, Query, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.audit import record_audit
from app.core.errors import AppError
from app.core.pagination import PaginatedResponse
from app.core.timezone import today_in_tz
from app.db.models import Customer, Membership, MembershipPlan, Payment, User
from app.db.session import get_db
from app.modules.auth.deps import require_permission, user_permission_codes
from app.modules.memberships.service import (
    create_membership_in_tx,
    serialize_membership,
)
from app.modules.payments.service import create_payment_in_tx
from app.modules.settings.router import get_or_create_gym_settings

plans_router = APIRouter(prefix="/membership-plans", tags=["Membership Plans"])
memberships_router = APIRouter(prefix="/memberships", tags=["Memberships"])


class PlanCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=100)
    description: str | None = Field(default=None, max_length=255)
    duration_unit: Literal["DAYS", "MONTHS"]
    duration_value: int = Field(..., gt=0, le=3650)
    price: Decimal = Field(..., ge=0)
    is_active: bool = True


class PlanUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=100)
    description: str | None = Field(default=None, max_length=255)
    duration_unit: Literal["DAYS", "MONTHS"] | None = None
    duration_value: int | None = Field(default=None, gt=0, le=3650)
    price: Decimal | None = Field(default=None, ge=0)
    is_active: bool | None = None


class PlanOut(BaseModel):
    id: int
    name: str
    description: str | None
    duration_unit: str
    duration_value: int
    price: Decimal
    is_active: bool
    created_at: datetime


class InlinePaymentPayload(BaseModel):
    payment_method: Literal["CASH", "TRANSFER", "OTHER"]
    payment_method_detail: str | None = Field(default=None, max_length=100)
    amount: Decimal | None = Field(default=None, gt=0)
    idempotency_key: str = Field(..., min_length=8, max_length=64)
    concept: str | None = Field(default=None, max_length=200)
    notes: str | None = None


class MembershipAssignRequest(BaseModel):
    customer_id: int
    plan_id: int
    start_date: date | None = None
    notes: str | None = None
    payment: InlinePaymentPayload | None = None


class StatusChangeRequest(BaseModel):
    reason: str = Field(..., min_length=5, max_length=255)


@plans_router.get("", response_model=list[PlanOut])
def list_plans(
    include_inactive: bool = Query(default=False),
    _: User = Depends(require_permission("memberships:read")),
    db: Session = Depends(get_db),
) -> list[MembershipPlan]:
    stmt = select(MembershipPlan).order_by(MembershipPlan.price.asc(), MembershipPlan.id.asc())
    if not include_inactive:
        stmt = stmt.where(MembershipPlan.is_active == True)  # noqa: E712
    return list(db.scalars(stmt).all())


@plans_router.post("", response_model=PlanOut, status_code=status.HTTP_201_CREATED)
def create_plan(
    payload: PlanCreate,
    current_user: User = Depends(require_permission("plans:manage")),
    db: Session = Depends(get_db),
) -> MembershipPlan:
    exists = db.scalar(
        select(MembershipPlan).where(MembershipPlan.name.ilike(payload.name.strip()))
    )
    if exists:
        raise AppError("DUPLICATE_PLAN_NAME", "Ya existe un plan con ese nombre.", 409)

    plan = MembershipPlan(
        name=payload.name.strip(),
        description=payload.description,
        duration_unit=payload.duration_unit,
        duration_value=payload.duration_value,
        price=payload.price,
        is_active=payload.is_active,
    )
    db.add(plan)
    db.flush()
    record_audit(
        db,
        user_id=current_user.id,
        action="PLAN_CREATED",
        entity_type="membership_plans",
        entity_id=plan.id,
        new_values={"name": plan.name, "price": str(plan.price)},
    )
    db.commit()
    db.refresh(plan)
    return plan


@plans_router.patch("/{plan_id}", response_model=PlanOut)
def update_plan(
    plan_id: int,
    payload: PlanUpdate,
    current_user: User = Depends(require_permission("plans:manage")),
    db: Session = Depends(get_db),
) -> MembershipPlan:
    plan = db.get(MembershipPlan, plan_id)
    if not plan:
        raise AppError("PLAN_NOT_FOUND", "Plan no encontrado.", 404)

    updates = payload.model_dump(exclude_unset=True)
    if "name" in updates and updates["name"] is not None:
        clean_name = updates["name"].strip()
        clash = db.scalar(
            select(MembershipPlan).where(
                MembershipPlan.name.ilike(clean_name), MembershipPlan.id != plan.id
            )
        )
        if clash:
            raise AppError("DUPLICATE_PLAN_NAME", "Ya existe otro plan con ese nombre.", 409)
        updates["name"] = clean_name

    old_values = {k: str(getattr(plan, k)) for k in updates}
    for k, val in updates.items():
        setattr(plan, k, val)

    record_audit(
        db,
        user_id=current_user.id,
        action="PLAN_UPDATED",
        entity_type="membership_plans",
        entity_id=plan.id,
        old_values=old_values,
        new_values={k: str(v) for k, v in updates.items()},
    )
    db.commit()
    db.refresh(plan)
    return plan


@memberships_router.get("")
def list_memberships(
    status_filter: str | None = Query(
        default=None,
        alias="status",
        pattern="^(ACTIVE|EXPIRING_SOON|EXPIRED|SUSPENDED|CANCELLED|SCHEDULED)$",
    ),
    customer_id: int | None = Query(default=None),
    expiring_in_days: int | None = Query(default=None, ge=0, le=90),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    _: User = Depends(require_permission("memberships:read")),
    db: Session = Depends(get_db),
) -> PaginatedResponse[dict]:
    cfg = get_or_create_gym_settings(db)
    today = today_in_tz(cfg.timezone)

    stmt = (
        select(Membership, Customer)
        .join(Customer, Customer.id == Membership.customer_id)
        .order_by(Membership.end_date.asc(), Membership.id.desc())
    )
    if customer_id is not None:
        stmt = stmt.where(Membership.customer_id == customer_id)

    if expiring_in_days is not None:
        limit_date = today + timedelta(days=expiring_in_days)
        stmt = stmt.where(
            Membership.status == "ACTIVE",
            Membership.end_date >= today,
            Membership.end_date <= limit_date,
        )

    rows = db.execute(stmt).all()
    serialized = [
        serialize_membership(m, cfg, f"{c.first_name} {c.last_name}") for m, c in rows
    ]
    if status_filter:
        serialized = [item for item in serialized if item["effective_status"] == status_filter]

    total = len(serialized)
    start_idx = (page - 1) * page_size
    return PaginatedResponse.build(serialized[start_idx : start_idx + page_size], total, page, page_size)


@memberships_router.post("/assign", status_code=status.HTTP_201_CREATED)
def assign_or_renew_membership(
    payload: MembershipAssignRequest,
    current_user: User = Depends(require_permission("memberships:create")),
    db: Session = Depends(get_db),
) -> dict:
    cfg = get_or_create_gym_settings(db)

    if payload.payment is not None:
        if "payments:create" not in user_permission_codes(current_user):
            raise AppError("FORBIDDEN", "No tiene permiso para registrar pagos.", 403)

        # Idempotencia previa: si ya existe el pago, devolver operación original
        existing_pay = db.scalar(
            select(Payment).where(Payment.idempotency_key == payload.payment.idempotency_key)
        )
        if existing_pay and existing_pay.membership_id:
            existing_mem = db.get(Membership, existing_pay.membership_id)
            if existing_mem:
                return {
                    "membership": serialize_membership(existing_mem, cfg),
                    "payment_id": existing_pay.id,
                    "receipt_number": existing_pay.receipt.receipt_number
                    if existing_pay.receipt
                    else None,
                }

    try:
        membership = create_membership_in_tx(
            db,
            customer_id=payload.customer_id,
            plan_id=payload.plan_id,
            requested_start_date=payload.start_date,
            notes=payload.notes,
            actor=current_user,
        )
        payment_obj: Payment | None = None
        if payload.payment is not None:
            amount = (
                payload.payment.amount
                if payload.payment.amount is not None
                else membership.price_snapshot
            )
            concept = (
                payload.payment.concept
                or f"Membresía {membership.plan_name_snapshot} ({membership.start_date} a {membership.end_date})"
            )
            payment_obj = create_payment_in_tx(
                db,
                customer_id=payload.customer_id,
                membership=membership,
                concept=concept,
                amount=amount,
                payment_method=payload.payment.payment_method,
                payment_method_detail=payload.payment.payment_method_detail,
                idempotency_key=payload.payment.idempotency_key,
                notes=payload.payment.notes,
                actor=current_user,
            )
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        if payload.payment is not None:
            existing_pay = db.scalar(
                select(Payment).where(Payment.idempotency_key == payload.payment.idempotency_key)
            )
            if existing_pay and existing_pay.membership_id:
                existing_mem = db.get(Membership, existing_pay.membership_id)
                if existing_mem:
                    return {
                        "membership": serialize_membership(existing_mem, cfg),
                        "payment_id": existing_pay.id,
                        "receipt_number": existing_pay.receipt.receipt_number
                        if existing_pay.receipt
                        else None,
                    }
        raise AppError("MEMBERSHIP_CONFLICT", "Conflicto al registrar la membresía.", 409) from exc

    db.refresh(membership)
    if payment_obj:
        db.refresh(payment_obj)

    return {
        "membership": serialize_membership(membership, cfg),
        "payment_id": payment_obj.id if payment_obj else None,
        "receipt_number": payment_obj.receipt.receipt_number
        if payment_obj and payment_obj.receipt
        else None,
    }


def _change_membership_status(
    db: Session, membership_id: int, target_status: str, reason: str, actor: User
) -> dict:
    membership = db.get(Membership, membership_id)
    if not membership:
        raise AppError("MEMBERSHIP_NOT_FOUND", "Membresía no encontrada.", 404)

    old_status = membership.status
    membership.status = target_status
    membership.notes = f"{membership.notes + ' | ' if membership.notes else ''}[{target_status}] {reason.strip()}"

    record_audit(
        db,
        user_id=actor.id,
        action=f"MEMBERSHIP_{target_status}",
        entity_type="memberships",
        entity_id=membership.id,
        old_values={"status": old_status},
        new_values={"status": target_status, "reason": reason.strip()},
    )
    db.commit()
    db.refresh(membership)
    cfg = get_or_create_gym_settings(db)
    return serialize_membership(membership, cfg)


@memberships_router.post("/{membership_id}/suspend")
def suspend_membership(
    membership_id: int,
    payload: StatusChangeRequest,
    current_user: User = Depends(require_permission("memberships:manage")),
    db: Session = Depends(get_db),
) -> dict:
    return _change_membership_status(db, membership_id, "SUSPENDED", payload.reason, current_user)


@memberships_router.post("/{membership_id}/cancel")
def cancel_membership(
    membership_id: int,
    payload: StatusChangeRequest,
    current_user: User = Depends(require_permission("memberships:manage")),
    db: Session = Depends(get_db),
) -> dict:
    return _change_membership_status(db, membership_id, "CANCELLED", payload.reason, current_user)
