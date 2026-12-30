"""Módulo de control de asistencia: entradas, salidas, validación de membresía y excepciones (/api/v1/attendance)."""

from datetime import date, datetime, time
from typing import Literal

from fastapi import APIRouter, Depends, Query, status
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.audit import record_audit
from app.core.errors import AppError
from app.core.pagination import PaginatedResponse
from app.core.timezone import get_zone, today_in_tz, utc_now
from app.db.models import AttendanceRecord, Customer, Membership, User
from app.db.session import get_db
from app.modules.auth.deps import require_permission, user_permission_codes
from app.modules.memberships.service import (
    evaluate_membership_status,
    get_current_or_latest_membership,
)
from app.modules.settings.router import get_or_create_gym_settings

router = APIRouter(prefix="/attendance", tags=["Attendance"])


class CheckInRequest(BaseModel):
    customer_id: int
    identification_method: Literal["MANUAL", "QR"] = "MANUAL"
    is_exception: bool = False
    override_reason: str | None = Field(default=None, max_length=255)


class AttendanceOut(BaseModel):
    id: int
    customer_id: int
    customer_name: str | None = None
    customer_document: str | None = None
    membership_id: int | None
    attendance_date: date
    check_in_at: datetime
    check_out_at: datetime | None
    identification_method: str
    is_exception: bool
    override_reason: str | None
    authorized_by: int | None
    registered_by: int
    status: str


def _serialize_attendance(rec: AttendanceRecord, customer: Customer | None = None) -> AttendanceOut:
    return AttendanceOut(
        id=rec.id,
        customer_id=rec.customer_id,
        customer_name=f"{customer.first_name} {customer.last_name}" if customer else None,
        customer_document=customer.document_number if customer else None,
        membership_id=rec.membership_id,
        attendance_date=rec.attendance_date,
        check_in_at=rec.check_in_at,
        check_out_at=rec.check_out_at,
        identification_method=rec.identification_method,
        is_exception=rec.is_exception,
        override_reason=rec.override_reason,
        authorized_by=rec.authorized_by,
        registered_by=rec.registered_by,
        status=rec.status,
    )


@router.get("", response_model=PaginatedResponse[AttendanceOut])
def list_attendance(
    customer_id: int | None = Query(default=None),
    from_date: date | None = Query(default=None),
    to_date: date | None = Query(default=None),
    only_open: bool = Query(default=False),
    only_exceptions: bool = Query(default=False),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    _: User = Depends(require_permission("attendance:read")),
    db: Session = Depends(get_db),
) -> PaginatedResponse[AttendanceOut]:
    stmt = select(AttendanceRecord, Customer).join(
        Customer, Customer.id == AttendanceRecord.customer_id
    )
    if customer_id is not None:
        stmt = stmt.where(AttendanceRecord.customer_id == customer_id)
    if from_date is not None:
        stmt = stmt.where(AttendanceRecord.attendance_date >= from_date)
    if to_date is not None:
        stmt = stmt.where(AttendanceRecord.attendance_date <= to_date)
    if only_open:
        stmt = stmt.where(AttendanceRecord.check_out_at.is_(None))
    if only_exceptions:
        stmt = stmt.where(AttendanceRecord.is_exception == True)  # noqa: E712

    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    rows = db.execute(
        stmt.order_by(AttendanceRecord.check_in_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    items = [_serialize_attendance(rec, cust) for rec, cust in rows]
    return PaginatedResponse.build(items, total, page, page_size)


@router.post("/check-in", response_model=AttendanceOut, status_code=status.HTTP_201_CREATED)
def check_in(
    payload: CheckInRequest,
    current_user: User = Depends(require_permission("attendance:create")),
    db: Session = Depends(get_db),
) -> AttendanceOut:
    cfg = get_or_create_gym_settings(db)
    tz = get_zone(cfg.timezone)
    today = today_in_tz(cfg.timezone)

    customer = db.get(Customer, payload.customer_id)
    if not customer:
        raise AppError("CUSTOMER_NOT_FOUND", "Cliente no encontrado.", 404)
    if customer.status != "ACTIVE":
        raise AppError(
            "CUSTOMER_INACTIVE",
            "El cliente está inactivo y no puede registrar asistencia.",
            422,
        )

    # RN-ATT-02: Auto-cerrar entradas olvidadas de días anteriores
    stale_open = db.scalars(
        select(AttendanceRecord).where(
            AttendanceRecord.customer_id == customer.id,
            AttendanceRecord.attendance_date < today,
            AttendanceRecord.check_out_at.is_(None),
        )
    ).all()
    for stale in stale_open:
        end_of_stale = datetime.combine(stale.attendance_date, time(23, 59, 59), tzinfo=tz)
        stale.check_out_at = end_of_stale
        stale.status = "AUTO_CLOSED"

    # RN-ATT-02 / EDGE-05: Impedir doble entrada abierta hoy
    open_today = db.scalar(
        select(AttendanceRecord).where(
            AttendanceRecord.customer_id == customer.id,
            AttendanceRecord.attendance_date == today,
            AttendanceRecord.check_out_at.is_(None),
        )
    )
    if open_today:
        raise AppError(
            "DUPLICATE_OPEN_ATTENDANCE",
            "El cliente ya tiene una entrada abierta hoy sin registrar salida.",
            409,
            {"open_attendance_id": open_today.id, "check_in_at": str(open_today.check_in_at)},
        )

    # RN-ATT-01: Validar estado de membresía
    membership: Membership | None = get_current_or_latest_membership(db, customer.id, today)
    eff_status = "NONE"
    if membership:
        eff_status, _ = evaluate_membership_status(membership, today, cfg.expiring_soon_days)

    authorized_by_id: int | None = None
    clean_reason: str | None = None
    is_exc = False

    if eff_status not in ("ACTIVE", "EXPIRING_SOON"):
        if not payload.is_exception:
            raise AppError(
                "MEMBERSHIP_NOT_ACTIVE",
                f"Ingreso bloqueado: membresía en estado {eff_status}. Requiere renovar o autorizar excepción.",
                422,
                {
                    "membership_status": eff_status,
                    "end_date": str(membership.end_date) if membership else None,
                },
            )
        # RN-ATT-03: Validar permiso y motivo de excepción manual
        if "attendance:override" not in user_permission_codes(current_user):
            raise AppError("FORBIDDEN", "No tiene permiso para autorizar excepciones de ingreso.", 403)
        clean_reason = (payload.override_reason or "").strip()
        if len(clean_reason) < 5:
            raise AppError(
                "INVALID_OVERRIDE_REASON",
                "Debe ingresar un motivo de excepción de al menos 5 caracteres.",
                422,
            )
        is_exc = True
        authorized_by_id = current_user.id

    record = AttendanceRecord(
        customer_id=customer.id,
        membership_id=membership.id if membership else None,
        attendance_date=today,
        check_in_at=utc_now(),
        identification_method=payload.identification_method,
        is_exception=is_exc,
        override_reason=clean_reason,
        authorized_by=authorized_by_id,
        registered_by=current_user.id,
        status="OPEN",
    )
    db.add(record)
    try:
        db.flush()
    except IntegrityError as exc:
        db.rollback()
        raise AppError(
            "DUPLICATE_OPEN_ATTENDANCE",
            "El cliente ya tiene una entrada abierta hoy sin registrar salida.",
            409,
        ) from exc

    if is_exc:
        record_audit(
            db,
            user_id=current_user.id,
            action="ATTENDANCE_OVERRIDE",
            entity_type="attendance_records",
            entity_id=record.id,
            new_values={
                "customer_id": customer.id,
                "membership_status": eff_status,
                "override_reason": clean_reason,
            },
        )

    db.commit()
    db.refresh(record)
    return _serialize_attendance(record, customer)


@router.post("/{attendance_id}/check-out", response_model=AttendanceOut)
def check_out(
    attendance_id: int,
    _: User = Depends(require_permission("attendance:create")),
    db: Session = Depends(get_db),
) -> AttendanceOut:
    record = db.get(AttendanceRecord, attendance_id)
    if not record:
        raise AppError("ATTENDANCE_NOT_FOUND", "Registro de asistencia no encontrado.", 404)
    if record.check_out_at is not None:
        raise AppError("ALREADY_CHECKED_OUT", "La salida ya fue registrada previamente.", 409)

    record.check_out_at = utc_now()
    record.status = "CLOSED"
    db.commit()
    db.refresh(record)
    customer = db.get(Customer, record.customer_id)
    return _serialize_attendance(record, customer)
