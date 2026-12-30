"""Módulo de contabilidad básica y cierres de caja atómicos (/api/v1/finance, /api/v1/cash-closings)."""

from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from fastapi import APIRouter, Depends, Query, status
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.audit import record_audit
from app.core.errors import AppError
from app.core.pagination import PaginatedResponse
from app.core.timezone import date_range_bounds_utc, today_in_tz, utc_now
from app.db.models import CashClosing, FinancialCategory, FinancialTransaction, User
from app.db.session import get_db
from app.modules.auth.deps import require_permission
from app.modules.settings.router import get_or_create_gym_settings

finance_router = APIRouter(prefix="/finance", tags=["Finance"])
closings_router = APIRouter(prefix="/cash-closings", tags=["Cash Closings"])


class CategoryCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=100)
    type: Literal["INCOME", "EXPENSE"]


class CategoryOut(BaseModel):
    id: int
    name: str
    type: str
    is_system: bool
    is_active: bool


class TransactionCreate(BaseModel):
    type: Literal["INCOME", "EXPENSE"]
    category_id: int
    concept: str = Field(..., min_length=2, max_length=200)
    amount: Decimal = Field(..., gt=0)
    payment_method: Literal["CASH", "TRANSFER", "OTHER"]
    transaction_at: datetime | None = None
    notes: str | None = None


class TransactionOut(BaseModel):
    id: int
    type: str
    category_id: int
    category_name: str | None = None
    payment_id: int | None
    cash_closing_id: int | None
    concept: str
    amount: Decimal
    payment_method: str
    transaction_at: datetime
    status: str
    registered_by: int
    notes: str | None


class CashClosingCreate(BaseModel):
    period_type: Literal["DAILY", "WEEKLY", "MONTHLY", "CUSTOM"] = "DAILY"
    from_date: date
    to_date: date
    counted_cash: Decimal | None = Field(default=None, ge=0)
    notes: str | None = None


def _summarize_transactions(txs: list[FinancialTransaction]) -> dict[str, Decimal]:
    inc_cash = Decimal("0.00")
    inc_transfer = Decimal("0.00")
    inc_other = Decimal("0.00")
    exp_total = Decimal("0.00")
    exp_cash = Decimal("0.00")

    for tx in txs:
        if tx.status != "ACTIVE":
            continue
        if tx.type == "INCOME":
            if tx.payment_method == "CASH":
                inc_cash += tx.amount
            elif tx.payment_method == "TRANSFER":
                inc_transfer += tx.amount
            else:
                inc_other += tx.amount
        elif tx.type == "EXPENSE":
            exp_total += tx.amount
            if tx.payment_method == "CASH":
                exp_cash += tx.amount

    total_income = inc_cash + inc_transfer + inc_other
    return {
        "total_income": total_income,
        "total_income_cash": inc_cash,
        "total_income_transfer": inc_transfer,
        "total_income_other": inc_other,
        "total_expenses": exp_total,
        "total_expenses_cash": exp_cash,
        "expected_cash_in_drawer": inc_cash - exp_cash,
        "net_balance": total_income - exp_total,
    }


@finance_router.get("/categories", response_model=list[CategoryOut])
def list_categories(
    cat_type: str | None = Query(default=None, alias="type", pattern="^(INCOME|EXPENSE)$"),
    _: User = Depends(require_permission("finance:read")),
    db: Session = Depends(get_db),
) -> list[FinancialCategory]:
    stmt = select(FinancialCategory).where(FinancialCategory.is_active == True)  # noqa: E712
    if cat_type:
        stmt = stmt.where(FinancialCategory.type == cat_type)
    return list(db.scalars(stmt.order_by(FinancialCategory.type.asc(), FinancialCategory.name.asc())).all())


@finance_router.post("/categories", response_model=CategoryOut, status_code=status.HTTP_201_CREATED)
def create_category(
    payload: CategoryCreate,
    _: User = Depends(require_permission("finance:manage")),
    db: Session = Depends(get_db),
) -> FinancialCategory:
    clean_name = payload.name.strip()
    if db.scalar(select(FinancialCategory).where(FinancialCategory.name.ilike(clean_name))):
        raise AppError("DUPLICATE_CATEGORY", "Ya existe una categoría financiera con ese nombre.", 409)

    cat = FinancialCategory(
        name=clean_name,
        type=payload.type,
        is_system=False,
        is_active=True,
    )
    db.add(cat)
    db.commit()
    db.refresh(cat)
    return cat


@finance_router.get("/transactions", response_model=PaginatedResponse[TransactionOut])
def list_transactions(
    tx_type: str | None = Query(default=None, alias="type", pattern="^(INCOME|EXPENSE)$"),
    from_date: date | None = Query(default=None),
    to_date: date | None = Query(default=None),
    only_open: bool = Query(default=False),
    include_voided: bool = Query(default=False),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    _: User = Depends(require_permission("finance:read")),
    db: Session = Depends(get_db),
) -> PaginatedResponse[TransactionOut]:
    cfg = get_or_create_gym_settings(db)
    stmt = select(FinancialTransaction, FinancialCategory).join(
        FinancialCategory, FinancialCategory.id == FinancialTransaction.category_id
    )
    if not include_voided:
        stmt = stmt.where(FinancialTransaction.status == "ACTIVE")
    if tx_type:
        stmt = stmt.where(FinancialTransaction.type == tx_type)
    if only_open:
        stmt = stmt.where(FinancialTransaction.cash_closing_id.is_(None))
    if from_date or to_date:
        start_d = from_date or date(2000, 1, 1)
        end_d = to_date or date(2100, 12, 31)
        start_utc, end_utc = date_range_bounds_utc(start_d, end_d, cfg.timezone)
        stmt = stmt.where(
            FinancialTransaction.transaction_at >= start_utc,
            FinancialTransaction.transaction_at < end_utc,
        )

    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    rows = db.execute(
        stmt.order_by(FinancialTransaction.transaction_at.desc(), FinancialTransaction.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    items = [
        TransactionOut(
            id=tx.id,
            type=tx.type,
            category_id=tx.category_id,
            category_name=cat.name,
            payment_id=tx.payment_id,
            cash_closing_id=tx.cash_closing_id,
            concept=tx.concept,
            amount=tx.amount,
            payment_method=tx.payment_method,
            transaction_at=tx.transaction_at,
            status=tx.status,
            registered_by=tx.registered_by,
            notes=tx.notes,
        )
        for tx, cat in rows
    ]
    return PaginatedResponse.build(items, total, page, page_size)


@finance_router.post(
    "/transactions", response_model=TransactionOut, status_code=status.HTTP_201_CREATED
)
def create_transaction(
    payload: TransactionCreate,
    current_user: User = Depends(require_permission("finance:manage")),
    db: Session = Depends(get_db),
) -> TransactionOut:
    cat = db.get(FinancialCategory, payload.category_id)
    if not cat or not cat.is_active:
        raise AppError("CATEGORY_NOT_FOUND", "Categoría financiera no encontrada o inactiva.", 404)
    if cat.type != payload.type:
        raise AppError(
            "CATEGORY_TYPE_MISMATCH",
            f"La categoría '{cat.name}' es de tipo {cat.type}, no coincide con {payload.type}.",
            422,
        )
    if cat.is_system:
        # RN-FIN-01: Evitar doble digitación manual en la categoría automática de Pagos de Clientes
        raise AppError(
            "SYSTEM_CATEGORY_RESERVED",
            "Esta categoría es automática para pagos de clientes. Registre el cobro en el módulo de Pagos.",
            422,
        )

    tx = FinancialTransaction(
        type=payload.type,
        category_id=cat.id,
        payment_id=None,
        concept=payload.concept.strip(),
        amount=payload.amount,
        payment_method=payload.payment_method,
        transaction_at=payload.transaction_at or utc_now(),
        status="ACTIVE",
        registered_by=current_user.id,
        notes=payload.notes,
    )
    db.add(tx)
    db.flush()
    record_audit(
        db,
        user_id=current_user.id,
        action="FINANCE_TX_CREATED",
        entity_type="financial_transactions",
        entity_id=tx.id,
        new_values={"type": tx.type, "amount": str(tx.amount), "category": cat.name},
    )
    db.commit()
    db.refresh(tx)
    return TransactionOut(
        id=tx.id,
        type=tx.type,
        category_id=tx.category_id,
        category_name=cat.name,
        payment_id=tx.payment_id,
        cash_closing_id=tx.cash_closing_id,
        concept=tx.concept,
        amount=tx.amount,
        payment_method=tx.payment_method,
        transaction_at=tx.transaction_at,
        status=tx.status,
        registered_by=tx.registered_by,
        notes=tx.notes,
    )


@finance_router.get("/balance")
def get_balance(
    from_date: date | None = Query(default=None),
    to_date: date | None = Query(default=None),
    _: User = Depends(require_permission("finance:read")),
    db: Session = Depends(get_db),
) -> dict:
    cfg = get_or_create_gym_settings(db)
    today = today_in_tz(cfg.timezone)
    start_d = from_date or today.replace(day=1)
    end_d = to_date or today
    start_utc, end_utc = date_range_bounds_utc(start_d, end_d, cfg.timezone)

    txs = list(
        db.scalars(
            select(FinancialTransaction).where(
                FinancialTransaction.status == "ACTIVE",
                FinancialTransaction.transaction_at >= start_utc,
                FinancialTransaction.transaction_at < end_utc,
            )
        ).all()
    )
    summary = _summarize_transactions(txs)
    return {
        "from_date": start_d,
        "to_date": end_d,
        "transaction_count": len(txs),
        **summary,
    }


@closings_router.get("/preview")
def preview_cash_closing(
    from_date: date = Query(...),
    to_date: date = Query(...),
    _: User = Depends(require_permission("cash_closings:manage")),
    db: Session = Depends(get_db),
) -> dict:
    if to_date < from_date:
        raise AppError("INVALID_DATE_RANGE", "to_date debe ser mayor o igual a from_date.", 422)

    cfg = get_or_create_gym_settings(db)
    start_utc, end_utc = date_range_bounds_utc(from_date, to_date, cfg.timezone)

    open_txs = list(
        db.scalars(
            select(FinancialTransaction).where(
                FinancialTransaction.status == "ACTIVE",
                FinancialTransaction.cash_closing_id.is_(None),
                FinancialTransaction.transaction_at >= start_utc,
                FinancialTransaction.transaction_at < end_utc,
            )
        ).all()
    )
    summary = _summarize_transactions(open_txs)
    return {
        "from_date": from_date,
        "to_date": to_date,
        "open_transaction_count": len(open_txs),
        **summary,
    }


@closings_router.post("", status_code=status.HTTP_201_CREATED)
def confirm_cash_closing(
    payload: CashClosingCreate,
    current_user: User = Depends(require_permission("cash_closings:manage")),
    db: Session = Depends(get_db),
) -> dict:
    if payload.to_date < payload.from_date:
        raise AppError("INVALID_DATE_RANGE", "to_date debe ser mayor o igual a from_date.", 422)

    cfg = get_or_create_gym_settings(db)
    start_utc, end_utc = date_range_bounds_utc(payload.from_date, payload.to_date, cfg.timezone)

    # RN-FIN-02 / EDGE-06: Bloqueo FOR UPDATE sobre transacciones abiertas para evitar doble cierre
    open_txs = list(
        db.scalars(
            select(FinancialTransaction)
            .where(
                FinancialTransaction.status == "ACTIVE",
                FinancialTransaction.cash_closing_id.is_(None),
                FinancialTransaction.transaction_at >= start_utc,
                FinancialTransaction.transaction_at < end_utc,
            )
            .order_by(FinancialTransaction.id.asc())
            .with_for_update()
        ).all()
    )
    if not open_txs:
        raise AppError(
            "NO_OPEN_TRANSACTIONS",
            "No existen movimientos abiertos pendientes de cierre en el periodo indicado.",
            409,
        )

    summary = _summarize_transactions(open_txs)
    cash_diff: Decimal | None = None
    if payload.counted_cash is not None:
        cash_diff = payload.counted_cash - summary["expected_cash_in_drawer"]

    closing = CashClosing(
        period_type=payload.period_type,
        period_start=start_utc,
        period_end=end_utc,
        total_income_cash=summary["total_income_cash"],
        total_income_transfer=summary["total_income_transfer"],
        total_income_other=summary["total_income_other"],
        total_expenses=summary["total_expenses"],
        net_balance=summary["net_balance"],
        counted_cash=payload.counted_cash,
        cash_difference=cash_diff,
        notes=payload.notes,
        status="CONFIRMED",
        closed_by=current_user.id,
        closed_at=utc_now(),
    )
    db.add(closing)
    db.flush()

    for tx in open_txs:
        tx.cash_closing_id = closing.id

    record_audit(
        db,
        user_id=current_user.id,
        action="CASH_CLOSING_CONFIRMED",
        entity_type="cash_closings",
        entity_id=closing.id,
        new_values={
            "transaction_count": len(open_txs),
            "net_balance": str(closing.net_balance),
            "from_date": str(payload.from_date),
            "to_date": str(payload.to_date),
        },
    )
    db.commit()
    db.refresh(closing)

    return {
        "id": closing.id,
        "period_type": closing.period_type,
        "period_start": closing.period_start,
        "period_end": closing.period_end,
        "closed_transaction_count": len(open_txs),
        "total_income_cash": closing.total_income_cash,
        "total_income_transfer": closing.total_income_transfer,
        "total_income_other": closing.total_income_other,
        "total_expenses": closing.total_expenses,
        "net_balance": closing.net_balance,
        "counted_cash": closing.counted_cash,
        "cash_difference": closing.cash_difference,
        "notes": closing.notes,
        "status": closing.status,
        "closed_by": closing.closed_by,
        "closed_at": closing.closed_at,
    }


@closings_router.get("")
def list_cash_closings(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    _: User = Depends(require_permission("cash_closings:read")),
    db: Session = Depends(get_db),
) -> PaginatedResponse[dict]:
    stmt = select(CashClosing)
    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    rows = db.scalars(
        stmt.order_by(CashClosing.closed_at.desc(), CashClosing.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    items = [
        {
            "id": c.id,
            "period_type": c.period_type,
            "period_start": c.period_start,
            "period_end": c.period_end,
            "total_income_cash": c.total_income_cash,
            "total_income_transfer": c.total_income_transfer,
            "total_income_other": c.total_income_other,
            "total_expenses": c.total_expenses,
            "net_balance": c.net_balance,
            "counted_cash": c.counted_cash,
            "cash_difference": c.cash_difference,
            "notes": c.notes,
            "status": c.status,
            "closed_by": c.closed_by,
            "closed_at": c.closed_at,
        }
        for c in rows
    ]
    return PaginatedResponse.build(items, total, page, page_size)
