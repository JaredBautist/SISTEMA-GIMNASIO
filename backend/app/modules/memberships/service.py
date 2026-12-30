"""Servicio de dominio de planes y membresías (RN-MEM-01 a RN-MEM-06, ADR-04)."""

from datetime import date, timedelta
from decimal import Decimal
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.audit import record_audit
from app.core.errors import AppError
from app.core.timezone import calculate_end_date, today_in_tz
from app.db.models import Customer, GymSettings, Membership, MembershipPlan, User
from app.modules.settings.router import get_or_create_gym_settings


def evaluate_membership_status(
    membership: Membership, today: date, expiring_soon_days: int
) -> tuple[str, int]:
    """RN-MEM-02 / ADR-04: Calcula estado efectivo en tiempo real; una vencida jamás es ACTIVE."""
    if membership.status in ("SUSPENDED", "CANCELLED"):
        return membership.status, 0
    if today > membership.end_date:
        return "EXPIRED", 0
    if today < membership.start_date:
        # Renovación anticipada programada para iniciar tras la vigente
        days_span = (membership.end_date - membership.start_date).days + 1
        return "SCHEDULED", days_span
    remaining = (membership.end_date - today).days
    if remaining <= expiring_soon_days:
        return "EXPIRING_SOON", remaining
    return "ACTIVE", remaining


def serialize_membership(
    membership: Membership, cfg: GymSettings, customer_name: str | None = None
) -> dict:
    today = today_in_tz(cfg.timezone)
    eff_status, remaining = evaluate_membership_status(membership, today, cfg.expiring_soon_days)
    return {
        "id": membership.id,
        "customer_id": membership.customer_id,
        "customer_name": customer_name,
        "plan_id": membership.plan_id,
        "previous_membership_id": membership.previous_membership_id,
        "plan_name_snapshot": membership.plan_name_snapshot,
        "price_snapshot": membership.price_snapshot,
        "start_date": membership.start_date,
        "end_date": membership.end_date,
        "persisted_status": membership.status,
        "effective_status": eff_status,
        "remaining_days": remaining,
        "notes": membership.notes,
        "created_by": membership.created_by,
        "created_at": membership.created_at,
    }


def get_current_or_latest_membership(
    db: Session, customer_id: int, today: date
) -> Membership | None:
    """Prioriza la membresía activa que cubre `today`; si no hay, devuelve la más reciente."""
    covering = db.scalar(
        select(Membership)
        .where(
            Membership.customer_id == customer_id,
            Membership.status == "ACTIVE",
            Membership.start_date <= today,
            Membership.end_date >= today,
        )
        .order_by(Membership.end_date.desc(), Membership.id.desc())
    )
    if covering:
        return covering
    return db.scalar(
        select(Membership)
        .where(Membership.customer_id == customer_id)
        .order_by(Membership.end_date.desc(), Membership.id.desc())
    )


def create_membership_in_tx(
    db: Session,
    *,
    customer_id: int,
    plan_id: int,
    requested_start_date: date | None,
    notes: str | None,
    actor: User,
) -> Membership:
    cfg = get_or_create_gym_settings(db)
    today = today_in_tz(cfg.timezone)

    customer = db.get(Customer, customer_id)
    if not customer:
        raise AppError("CUSTOMER_NOT_FOUND", "Cliente no encontrado.", 404)
    if customer.status != "ACTIVE":
        raise AppError(
            "CUSTOMER_INACTIVE",
            "No se puede asignar membresía a un cliente inactivo.",
            422,
        )

    plan = db.get(MembershipPlan, plan_id)
    if not plan or not plan.is_active:
        raise AppError("PLAN_NOT_AVAILABLE", "El plan seleccionado no existe o está inactivo.", 404)

    # Última membresía activa (vigente hoy o futura ya renovada)
    latest_active = db.scalar(
        select(Membership)
        .where(
            Membership.customer_id == customer_id,
            Membership.status == "ACTIVE",
        )
        .order_by(Membership.end_date.desc(), Membership.id.desc())
    )

    previous_id: int | None = latest_active.id if latest_active else None

    if latest_active and latest_active.end_date >= today:
        # RN-MEM-03: Renovación anticipada inicia al día siguiente del vencimiento actual
        expected_start = latest_active.end_date + timedelta(days=1)
        if requested_start_date is not None and requested_start_date <= latest_active.end_date:
            raise AppError(
                "OVERLAPPING_MEMBERSHIP",
                f"El cliente ya tiene una membresía vigente hasta {latest_active.end_date}.",
                409,
                {"current_end_date": str(latest_active.end_date)},
            )
        start_date = requested_start_date or expected_start
    else:
        # RN-MEM-04: Renovación después del vencimiento o primera membresía inicia hoy
        if not previous_id:
            last_any = db.scalar(
                select(Membership)
                .where(Membership.customer_id == customer_id)
                .order_by(Membership.end_date.desc(), Membership.id.desc())
            )
            previous_id = last_any.id if last_any else None
        start_date = requested_start_date or today

    end_date = calculate_end_date(start_date, plan.duration_unit, plan.duration_value)

    membership = Membership(
        customer_id=customer.id,
        plan_id=plan.id,
        previous_membership_id=previous_id,
        plan_name_snapshot=plan.name,
        price_snapshot=Decimal(plan.price),
        start_date=start_date,
        end_date=end_date,
        status="ACTIVE",
        notes=notes,
        created_by=actor.id,
    )
    db.add(membership)
    db.flush()

    record_audit(
        db,
        user_id=actor.id,
        action="MEMBERSHIP_ASSIGNED",
        entity_type="memberships",
        entity_id=membership.id,
        new_values={
            "customer_id": customer.id,
            "plan": plan.name,
            "start_date": str(start_date),
            "end_date": str(end_date),
            "previous_membership_id": previous_id,
        },
    )
    return membership
