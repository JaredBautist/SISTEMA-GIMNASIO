"""Módulo de clientes: CRUD, unicidad de documento, búsqueda rápida e historial (/api/v1/customers)."""

from datetime import date, datetime
import re
from uuid import uuid4

from fastapi import APIRouter, Depends, Query, status
from pydantic import BaseModel, Field
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.audit import record_audit
from app.core.errors import AppError
from app.core.pagination import PaginatedResponse
from app.core.timezone import today_in_tz, utc_now
from app.db.models import (
    AttendanceRecord,
    Customer,
    CustomerRoutine,
    Membership,
    Payment,
    User,
)
from app.db.session import get_db
from app.modules.auth.deps import require_permission
from app.modules.memberships.service import (
    get_current_or_latest_membership,
    serialize_membership,
)
from app.modules.settings.router import get_or_create_gym_settings

router = APIRouter(prefix="/customers", tags=["Customers"])


def normalize_document(doc: str) -> str:
    cleaned = re.sub(r"[\s\-\.]+", "", doc.strip()).upper()
    if not cleaned:
        raise AppError("INVALID_DOCUMENT", "El número de documento no puede estar vacío.", 422)
    return cleaned


class CustomerCreate(BaseModel):
    first_name: str = Field(..., min_length=1, max_length=100)
    last_name: str = Field(..., min_length=1, max_length=100)
    document_number: str = Field(..., min_length=3, max_length=40)
    phone: str = Field(..., min_length=5, max_length=30)
    email: str | None = Field(default=None, max_length=120)
    birth_date: date | None = None
    address: str | None = Field(default=None, max_length=200)
    photo_url: str | None = Field(default=None, max_length=500)
    notes: str | None = None
    data_consent: bool = False


class CustomerUpdate(BaseModel):
    first_name: str | None = Field(default=None, min_length=1, max_length=100)
    last_name: str | None = Field(default=None, min_length=1, max_length=100)
    document_number: str | None = Field(default=None, min_length=3, max_length=40)
    phone: str | None = Field(default=None, min_length=5, max_length=30)
    email: str | None = Field(default=None, max_length=120)
    birth_date: date | None = None
    address: str | None = Field(default=None, max_length=200)
    photo_url: str | None = Field(default=None, max_length=500)
    notes: str | None = None
    data_consent: bool | None = None


class CustomerOut(BaseModel):
    id: int
    internal_code: str
    first_name: str
    last_name: str
    full_name: str
    document_number: str
    phone: str
    email: str | None
    birth_date: date | None
    address: str | None
    photo_url: str | None
    notes: str | None
    data_consent: bool
    data_consent_at: datetime | None
    status: str
    current_membership: dict | None = None
    created_at: datetime
    updated_at: datetime


def _serialize_customer(db: Session, customer: Customer, include_membership: bool = True) -> CustomerOut:
    current_mem_dict = None
    if include_membership:
        cfg = get_or_create_gym_settings(db)
        today = today_in_tz(cfg.timezone)
        mem = get_current_or_latest_membership(db, customer.id, today)
        if mem:
            current_mem_dict = serialize_membership(
                mem, cfg, f"{customer.first_name} {customer.last_name}"
            )

    return CustomerOut(
        id=customer.id,
        internal_code=customer.internal_code,
        first_name=customer.first_name,
        last_name=customer.last_name,
        full_name=f"{customer.first_name} {customer.last_name}",
        document_number=customer.document_number,
        phone=customer.phone,
        email=customer.email,
        birth_date=customer.birth_date,
        address=customer.address,
        photo_url=customer.photo_url,
        notes=customer.notes,
        data_consent=customer.data_consent,
        data_consent_at=customer.data_consent_at,
        status=customer.status,
        current_membership=current_mem_dict,
        created_at=customer.created_at,
        updated_at=customer.updated_at,
    )


@router.get("", response_model=PaginatedResponse[CustomerOut])
def list_customers(
    q: str | None = Query(default=None, description="Buscar por nombre, documento o teléfono"),
    status_filter: str | None = Query(default=None, alias="status", pattern="^(ACTIVE|INACTIVE)$"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    current_user: User = Depends(require_permission("customers:read")),
    db: Session = Depends(get_db),
) -> PaginatedResponse[CustomerOut]:
    stmt = select(Customer)

    # Entrenador solo puede ver clientes activos (10-security-specification.md)
    if current_user.role.code == "TRAINER":
        stmt = stmt.where(Customer.status == "ACTIVE")
    elif status_filter:
        stmt = stmt.where(Customer.status == status_filter)

    if q and q.strip():
        term = f"%{q.strip()}%"
        norm_q = f"%{re.sub(r'[\\s\\-\\.]+', '', q.strip()).upper()}%"
        full_expr = Customer.first_name + " " + Customer.last_name
        stmt = stmt.where(
            or_(
                Customer.first_name.ilike(term),
                Customer.last_name.ilike(term),
                full_expr.ilike(term),
                Customer.document_number.ilike(norm_q),
                Customer.phone.ilike(term),
            )
        )

    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    rows = db.scalars(
        stmt.order_by(Customer.id.desc()).offset((page - 1) * page_size).limit(page_size)
    ).all()
    items = [_serialize_customer(db, c) for c in rows]
    return PaginatedResponse.build(items, total, page, page_size)


@router.post("", response_model=CustomerOut, status_code=status.HTTP_201_CREATED)
def create_customer(
    payload: CustomerCreate,
    current_user: User = Depends(require_permission("customers:create")),
    db: Session = Depends(get_db),
) -> CustomerOut:
    norm_doc = normalize_document(payload.document_number)
    existing = db.scalar(select(Customer).where(Customer.document_number == norm_doc))
    if existing:
        raise AppError(
            "DUPLICATE_DOCUMENT",
            "Ya existe un cliente registrado con ese número de documento.",
            409,
            {"existing_customer_id": existing.id, "existing_status": existing.status},
        )

    customer = Customer(
        internal_code=f"TMP-{uuid4().hex[:12]}",
        first_name=payload.first_name.strip(),
        last_name=payload.last_name.strip(),
        document_number=norm_doc,
        phone=payload.phone.strip(),
        email=payload.email.strip().lower() if payload.email else None,
        birth_date=payload.birth_date,
        address=payload.address.strip() if payload.address else None,
        photo_url=payload.photo_url,
        notes=payload.notes,
        data_consent=payload.data_consent,
        data_consent_at=utc_now() if payload.data_consent else None,
        status="ACTIVE",
    )
    db.add(customer)
    try:
        db.flush()
    except IntegrityError as exc:
        db.rollback()
        raise AppError(
            "DUPLICATE_DOCUMENT",
            "Ya existe un cliente registrado con ese número de documento.",
            409,
        ) from exc

    customer.internal_code = f"CLI-{customer.id:06d}"
    record_audit(
        db,
        user_id=current_user.id,
        action="CUSTOMER_CREATED",
        entity_type="customers",
        entity_id=customer.id,
        new_values={"document_number": norm_doc, "internal_code": customer.internal_code},
    )
    db.commit()
    db.refresh(customer)
    return _serialize_customer(db, customer)


@router.get("/{customer_id}", response_model=CustomerOut)
def get_customer(
    customer_id: int,
    current_user: User = Depends(require_permission("customers:read")),
    db: Session = Depends(get_db),
) -> CustomerOut:
    customer = db.get(Customer, customer_id)
    if not customer or (current_user.role.code == "TRAINER" and customer.status != "ACTIVE"):
        raise AppError("CUSTOMER_NOT_FOUND", "Cliente no encontrado.", 404)
    return _serialize_customer(db, customer)


@router.patch("/{customer_id}", response_model=CustomerOut)
def update_customer(
    customer_id: int,
    payload: CustomerUpdate,
    current_user: User = Depends(require_permission("customers:update")),
    db: Session = Depends(get_db),
) -> CustomerOut:
    customer = db.get(Customer, customer_id)
    if not customer:
        raise AppError("CUSTOMER_NOT_FOUND", "Cliente no encontrado.", 404)

    updates = payload.model_dump(exclude_unset=True)
    old_values = {}

    if "document_number" in updates and updates["document_number"] is not None:
        norm_doc = normalize_document(updates["document_number"])
        clash = db.scalar(
            select(Customer).where(Customer.document_number == norm_doc, Customer.id != customer.id)
        )
        if clash:
            raise AppError(
                "DUPLICATE_DOCUMENT",
                "El número de documento ya pertenece a otro cliente.",
                409,
                {"existing_customer_id": clash.id},
            )
        updates["document_number"] = norm_doc

    for field, val in updates.items():
        old_values[field] = str(getattr(customer, field)) if getattr(customer, field) is not None else None
        if isinstance(val, str) and field in ("first_name", "last_name", "phone", "address"):
            val = val.strip()
        elif isinstance(val, str) and field == "email":
            val = val.strip().lower()
        setattr(customer, field, val)

    if updates.get("data_consent") is True and customer.data_consent_at is None:
        customer.data_consent_at = utc_now()

    record_audit(
        db,
        user_id=current_user.id,
        action="CUSTOMER_UPDATED",
        entity_type="customers",
        entity_id=customer.id,
        old_values=old_values,
        new_values={k: str(v) if v is not None else None for k, v in updates.items()},
    )
    db.commit()
    db.refresh(customer)
    return _serialize_customer(db, customer)


@router.post("/{customer_id}/deactivate", response_model=CustomerOut)
def deactivate_customer(
    customer_id: int,
    current_user: User = Depends(require_permission("customers:deactivate")),
    db: Session = Depends(get_db),
) -> CustomerOut:
    customer = db.get(Customer, customer_id)
    if not customer:
        raise AppError("CUSTOMER_NOT_FOUND", "Cliente no encontrado.", 404)

    customer.status = "INACTIVE"
    customer.deleted_at = utc_now()
    record_audit(
        db,
        user_id=current_user.id,
        action="CUSTOMER_DEACTIVATED",
        entity_type="customers",
        entity_id=customer.id,
        old_values={"status": "ACTIVE"},
        new_values={"status": "INACTIVE"},
    )
    db.commit()
    db.refresh(customer)
    return _serialize_customer(db, customer)


@router.post("/{customer_id}/reactivate", response_model=CustomerOut)
def reactivate_customer(
    customer_id: int,
    current_user: User = Depends(require_permission("customers:deactivate")),
    db: Session = Depends(get_db),
) -> CustomerOut:
    customer = db.get(Customer, customer_id)
    if not customer:
        raise AppError("CUSTOMER_NOT_FOUND", "Cliente no encontrado.", 404)

    customer.status = "ACTIVE"
    customer.deleted_at = None
    record_audit(
        db,
        user_id=current_user.id,
        action="CUSTOMER_REACTIVATED",
        entity_type="customers",
        entity_id=customer.id,
        old_values={"status": "INACTIVE"},
        new_values={"status": "ACTIVE"},
    )
    db.commit()
    db.refresh(customer)
    return _serialize_customer(db, customer)


@router.get("/{customer_id}/history")
def get_customer_history(
    customer_id: int,
    current_user: User = Depends(require_permission("customers:read")),
    db: Session = Depends(get_db),
) -> dict:
    customer = db.get(Customer, customer_id)
    if not customer or (current_user.role.code == "TRAINER" and customer.status != "ACTIVE"):
        raise AppError("CUSTOMER_NOT_FOUND", "Cliente no encontrado.", 404)

    cfg = get_or_create_gym_settings(db)
    full_name = f"{customer.first_name} {customer.last_name}"

    routines = db.scalars(
        select(CustomerRoutine)
        .where(CustomerRoutine.customer_id == customer_id)
        .order_by(CustomerRoutine.is_active.desc(), CustomerRoutine.id.desc())
    ).all()
    routines_out = [
        {
            "id": cr.id,
            "routine_id": cr.routine_id,
            "routine_name": cr.routine.name if cr.routine else None,
            "assigned_date": cr.assigned_date,
            "end_date": cr.end_date,
            "is_active": cr.is_active,
            "notes": cr.notes,
        }
        for cr in routines
    ]

    # Entrenador solo ve perfil y rutinas, no pagos financieros
    if current_user.role.code == "TRAINER":
        return {
            "customer": _serialize_customer(db, customer, include_membership=False),
            "memberships": [],
            "payments": [],
            "attendance": [],
            "routines": routines_out,
        }

    memberships = db.scalars(
        select(Membership)
        .where(Membership.customer_id == customer_id)
        .order_by(Membership.end_date.desc(), Membership.id.desc())
    ).all()

    payments = db.scalars(
        select(Payment)
        .where(Payment.customer_id == customer_id)
        .order_by(Payment.paid_at.desc(), Payment.id.desc())
    ).all()

    attendance = db.scalars(
        select(AttendanceRecord)
        .where(AttendanceRecord.customer_id == customer_id)
        .order_by(AttendanceRecord.check_in_at.desc())
        .limit(100)
    ).all()

    return {
        "customer": _serialize_customer(db, customer),
        "memberships": [serialize_membership(m, cfg, full_name) for m in memberships],
        "payments": [
            {
                "id": p.id,
                "membership_id": p.membership_id,
                "concept": p.concept,
                "amount": p.amount,
                "payment_method": p.payment_method,
                "paid_at": p.paid_at,
                "status": p.status,
                "receipt_number": p.receipt.receipt_number if p.receipt else None,
                "void_reason": p.void_reason,
            }
            for p in payments
        ],
        "attendance": [
            {
                "id": a.id,
                "attendance_date": a.attendance_date,
                "check_in_at": a.check_in_at,
                "check_out_at": a.check_out_at,
                "identification_method": a.identification_method,
                "is_exception": a.is_exception,
                "override_reason": a.override_reason,
                "status": a.status,
            }
            for a in attendance
        ],
        "routines": routines_out,
    }
