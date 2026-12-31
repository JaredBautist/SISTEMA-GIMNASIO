"""Modelo relacional normalizado de 19 tablas (07-database-design.md)."""

from datetime import date, datetime
from decimal import Decimal
from typing import Annotated, Any

from sqlalchemy import (
    JSON,
    BigInteger,
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.timezone import utc_now
from app.db.session import Base

IdType = BigInteger().with_variant(Integer, "sqlite")
IdPK = Annotated[int, mapped_column(IdType, primary_key=True, autoincrement=True)]
JSONType = JSON().with_variant(JSONB(), "postgresql")
Money = Numeric(12, 2)


# ---------------------------------------------------------------------------
# 2.1 Seguridad y Configuración
# ---------------------------------------------------------------------------
class Role(Base):
    __tablename__ = "roles"

    id: Mapped[IdPK]
    code: Mapped[str] = mapped_column(String(40), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(80), nullable=False)
    description: Mapped[str | None] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)

    permissions: Mapped[list["Permission"]] = relationship(
        secondary="role_permissions", back_populates="roles", lazy="selectin"
    )


class Permission(Base):
    __tablename__ = "permissions"

    id: Mapped[IdPK]
    code: Mapped[str] = mapped_column(String(80), unique=True, nullable=False)
    module: Mapped[str] = mapped_column(String(50), nullable=False)
    description: Mapped[str | None] = mapped_column(String(255))

    roles: Mapped[list["Role"]] = relationship(
        secondary="role_permissions", back_populates="permissions"
    )


class RolePermission(Base):
    __tablename__ = "role_permissions"

    role_id: Mapped[int] = mapped_column(
        IdType, ForeignKey("roles.id", ondelete="CASCADE"), primary_key=True
    )
    permission_id: Mapped[int] = mapped_column(
        IdType, ForeignKey("permissions.id", ondelete="CASCADE"), primary_key=True
    )


class User(Base):
    __tablename__ = "users"

    id: Mapped[IdPK]
    role_id: Mapped[int] = mapped_column(IdType, ForeignKey("roles.id"), nullable=False)
    username: Mapped[str] = mapped_column(String(60), unique=True, nullable=False)
    email: Mapped[str] = mapped_column(String(120), unique=True, nullable=False)
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    revoked_jtis: Mapped[list[str]] = mapped_column(JSONType, default=list, nullable=False)
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False
    )

    role: Mapped["Role"] = relationship(lazy="selectin")


class GymSettings(Base):
    __tablename__ = "gym_settings"
    __table_args__ = (
        CheckConstraint("expiring_soon_days >= 0", name="ck_gym_settings_expiring_days"),
        CheckConstraint("printer_width_mm IN (58, 80)", name="ck_gym_settings_printer_width"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, default=1)
    gym_name: Mapped[str] = mapped_column(String(150), default="Mi Gimnasio", nullable=False)
    tax_id: Mapped[str | None] = mapped_column(String(50))
    phone: Mapped[str | None] = mapped_column(String(40))
    address: Mapped[str | None] = mapped_column(String(200))
    timezone: Mapped[str] = mapped_column(String(64), default="America/Bogota", nullable=False)
    expiring_soon_days: Mapped[int] = mapped_column(Integer, default=5, nullable=False)
    printer_mode: Mapped[str] = mapped_column(String(30), default="BROWSER_PRINT", nullable=False)
    printer_width_mm: Mapped[int] = mapped_column(Integer, default=80, nullable=False)
    printer_host: Mapped[str | None] = mapped_column(String(120))
    printer_port: Mapped[int | None] = mapped_column(Integer)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False
    )


# ---------------------------------------------------------------------------
# 2.2 Clientes y Membresías
# ---------------------------------------------------------------------------
class Customer(Base):
    __tablename__ = "customers"
    __table_args__ = (
        Index("idx_customers_phone", "phone"),
        Index("idx_customers_status", "status"),
    )

    id: Mapped[IdPK]
    internal_code: Mapped[str] = mapped_column(String(30), unique=True, nullable=False)
    first_name: Mapped[str] = mapped_column(String(100), nullable=False)
    last_name: Mapped[str] = mapped_column(String(100), nullable=False)
    document_number: Mapped[str] = mapped_column(String(40), unique=True, nullable=False)
    phone: Mapped[str] = mapped_column(String(30), nullable=False)
    email: Mapped[str | None] = mapped_column(String(120))
    birth_date: Mapped[date | None] = mapped_column(Date)
    address: Mapped[str | None] = mapped_column(String(200))
    photo_url: Mapped[str | None] = mapped_column(String(500))
    notes: Mapped[str | None] = mapped_column(Text)
    data_consent: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    data_consent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    status: Mapped[str] = mapped_column(String(20), default="ACTIVE", nullable=False)
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False
    )


class MembershipPlan(Base):
    __tablename__ = "membership_plans"
    __table_args__ = (
        CheckConstraint("duration_value > 0", name="ck_membership_plans_duration_pos"),
        CheckConstraint("price >= 0", name="ck_membership_plans_price_nonneg"),
        CheckConstraint("duration_unit IN ('DAYS', 'MONTHS')", name="ck_membership_plans_unit"),
    )

    id: Mapped[IdPK]
    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    description: Mapped[str | None] = mapped_column(String(255))
    duration_unit: Mapped[str] = mapped_column(String(15), nullable=False)
    duration_value: Mapped[int] = mapped_column(Integer, nullable=False)
    price: Mapped[Decimal] = mapped_column(Money, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False
    )


class Membership(Base):
    __tablename__ = "memberships"
    __table_args__ = (
        CheckConstraint("end_date >= start_date", name="ck_memberships_dates"),
        CheckConstraint(
            "status IN ('ACTIVE', 'SUSPENDED', 'CANCELLED')", name="ck_memberships_status"
        ),
        Index("idx_memberships_customer_dates", "customer_id", "end_date"),
    )

    id: Mapped[IdPK]
    customer_id: Mapped[int] = mapped_column(IdType, ForeignKey("customers.id"), nullable=False)
    plan_id: Mapped[int] = mapped_column(IdType, ForeignKey("membership_plans.id"), nullable=False)
    previous_membership_id: Mapped[int | None] = mapped_column(IdType, ForeignKey("memberships.id"))
    plan_name_snapshot: Mapped[str] = mapped_column(String(100), nullable=False)
    price_snapshot: Mapped[Decimal] = mapped_column(Money, nullable=False)
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[date] = mapped_column(Date, nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="ACTIVE", nullable=False)
    notes: Mapped[str | None] = mapped_column(Text)
    created_by: Mapped[int] = mapped_column(IdType, ForeignKey("users.id"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False
    )


# ---------------------------------------------------------------------------
# 2.3 Pagos y Comprobantes
# ---------------------------------------------------------------------------
class Payment(Base):
    __tablename__ = "payments"
    __table_args__ = (
        CheckConstraint("amount > 0", name="ck_payments_amount_pos"),
        CheckConstraint("status IN ('COMPLETED', 'VOIDED')", name="ck_payments_status"),
        Index("idx_payments_customer_paid", "customer_id", "paid_at"),
        Index("idx_payments_paid_at", "paid_at"),
    )

    id: Mapped[IdPK]
    customer_id: Mapped[int] = mapped_column(IdType, ForeignKey("customers.id"), nullable=False)
    membership_id: Mapped[int | None] = mapped_column(IdType, ForeignKey("memberships.id"))
    concept: Mapped[str] = mapped_column(String(200), nullable=False)
    amount: Mapped[Decimal] = mapped_column(Money, nullable=False)
    payment_method: Mapped[str] = mapped_column(String(30), nullable=False)
    payment_method_detail: Mapped[str | None] = mapped_column(String(100))
    paid_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="COMPLETED", nullable=False)
    idempotency_key: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    registered_by: Mapped[int] = mapped_column(IdType, ForeignKey("users.id"), nullable=False)
    voided_by: Mapped[int | None] = mapped_column(IdType, ForeignKey("users.id"))
    voided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    void_reason: Mapped[str | None] = mapped_column(String(255))
    notes: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)

    receipt: Mapped["PaymentReceipt | None"] = relationship(back_populates="payment", lazy="selectin")


class PaymentReceipt(Base):
    __tablename__ = "payment_receipts"

    id: Mapped[IdPK]
    payment_id: Mapped[int] = mapped_column(
        IdType, ForeignKey("payments.id"), unique=True, nullable=False
    )
    receipt_number: Mapped[str] = mapped_column(String(30), unique=True, nullable=False)
    issued_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
    print_status: Mapped[str] = mapped_column(String(20), default="PENDING", nullable=False)
    printed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    printer_width_mm: Mapped[int] = mapped_column(Integer, default=80, nullable=False)
    receipt_snapshot: Mapped[dict[str, Any]] = mapped_column(JSONType, nullable=False)

    payment: Mapped["Payment"] = relationship(back_populates="receipt")


# ---------------------------------------------------------------------------
# 2.4 Control de Asistencia
# ---------------------------------------------------------------------------
class AttendanceRecord(Base):
    __tablename__ = "attendance_records"
    __table_args__ = (
        Index("idx_attendance_date", "attendance_date", "check_in_at"),
        Index(
            "uq_attendance_open_customer_day",
            "customer_id",
            "attendance_date",
            unique=True,
            postgresql_where=text("check_out_at IS NULL"),
            sqlite_where=text("check_out_at IS NULL"),
        ),
    )

    id: Mapped[IdPK]
    customer_id: Mapped[int] = mapped_column(IdType, ForeignKey("customers.id"), nullable=False)
    membership_id: Mapped[int | None] = mapped_column(IdType, ForeignKey("memberships.id"))
    attendance_date: Mapped[date] = mapped_column(Date, nullable=False)
    check_in_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
    check_out_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    identification_method: Mapped[str] = mapped_column(String(20), default="MANUAL", nullable=False)
    is_exception: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    override_reason: Mapped[str | None] = mapped_column(String(255))
    authorized_by: Mapped[int | None] = mapped_column(IdType, ForeignKey("users.id"))
    registered_by: Mapped[int] = mapped_column(IdType, ForeignKey("users.id"), nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="OPEN", nullable=False)


# ---------------------------------------------------------------------------
# 2.5 Rutinas (Etapa 2)
# ---------------------------------------------------------------------------
class Exercise(Base):
    __tablename__ = "exercises"

    id: Mapped[IdPK]
    name: Mapped[str] = mapped_column(String(120), unique=True, nullable=False)
    muscle_group: Mapped[str] = mapped_column(String(80), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)


class Routine(Base):
    __tablename__ = "routines"

    id: Mapped[IdPK]
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    goal: Mapped[str | None] = mapped_column(String(120))
    created_by: Mapped[int] = mapped_column(IdType, ForeignKey("users.id"), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False
    )

    items: Mapped[list["RoutineExercise"]] = relationship(
        back_populates="routine", cascade="all, delete-orphan", order_by="RoutineExercise.sort_order", lazy="selectin"
    )


class RoutineExercise(Base):
    __tablename__ = "routine_exercises"
    __table_args__ = (
        CheckConstraint("sets > 0", name="ck_routine_exercises_sets_pos"),
        CheckConstraint("rest_seconds >= 0", name="ck_routine_exercises_rest_nonneg"),
    )

    id: Mapped[IdPK]
    routine_id: Mapped[int] = mapped_column(
        IdType, ForeignKey("routines.id", ondelete="CASCADE"), nullable=False
    )
    exercise_id: Mapped[int] = mapped_column(IdType, ForeignKey("exercises.id"), nullable=False)
    sort_order: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    sets: Mapped[int] = mapped_column(Integer, nullable=False)
    reps: Mapped[str] = mapped_column(String(50), nullable=False)
    rest_seconds: Mapped[int] = mapped_column(Integer, default=60, nullable=False)
    notes: Mapped[str | None] = mapped_column(String(255))

    routine: Mapped["Routine"] = relationship(back_populates="items")
    exercise: Mapped["Exercise"] = relationship(lazy="selectin")


class CustomerRoutine(Base):
    __tablename__ = "customer_routines"
    __table_args__ = (
        Index(
            "uq_customer_active_routine",
            "customer_id",
            unique=True,
            postgresql_where=text("is_active = true"),
            sqlite_where=text("is_active = 1"),
        ),
    )

    id: Mapped[IdPK]
    customer_id: Mapped[int] = mapped_column(IdType, ForeignKey("customers.id"), nullable=False)
    routine_id: Mapped[int] = mapped_column(IdType, ForeignKey("routines.id"), nullable=False)
    assigned_by: Mapped[int] = mapped_column(IdType, ForeignKey("users.id"), nullable=False)
    assigned_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[date | None] = mapped_column(Date)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    notes: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)

    routine: Mapped["Routine"] = relationship(lazy="selectin")


# ---------------------------------------------------------------------------
# 2.6 Contabilidad Básica y Cierres de Caja (Etapa 2)
# ---------------------------------------------------------------------------
class FinancialCategory(Base):
    __tablename__ = "financial_categories"
    __table_args__ = (
        CheckConstraint("type IN ('INCOME', 'EXPENSE')", name="ck_fin_categories_type"),
    )

    id: Mapped[IdPK]
    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    type: Mapped[str] = mapped_column(String(20), nullable=False)
    is_system: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class CashClosing(Base):
    __tablename__ = "cash_closings"

    id: Mapped[IdPK]
    period_type: Mapped[str] = mapped_column(String(20), nullable=False)
    period_start: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    period_end: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    total_income_cash: Mapped[Decimal] = mapped_column(Money, nullable=False)
    total_income_transfer: Mapped[Decimal] = mapped_column(Money, nullable=False)
    total_income_other: Mapped[Decimal] = mapped_column(Money, nullable=False)
    total_expenses: Mapped[Decimal] = mapped_column(Money, nullable=False)
    net_balance: Mapped[Decimal] = mapped_column(Money, nullable=False)
    counted_cash: Mapped[Decimal | None] = mapped_column(Money)
    cash_difference: Mapped[Decimal | None] = mapped_column(Money)
    notes: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(20), default="CONFIRMED", nullable=False)
    closed_by: Mapped[int] = mapped_column(IdType, ForeignKey("users.id"), nullable=False)
    closed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)


class FinancialTransaction(Base):
    __tablename__ = "financial_transactions"
    __table_args__ = (
        CheckConstraint("amount > 0", name="ck_fin_tx_amount_pos"),
        CheckConstraint("type IN ('INCOME', 'EXPENSE')", name="ck_fin_tx_type"),
        CheckConstraint("status IN ('ACTIVE', 'VOIDED')", name="ck_fin_tx_status"),
        Index("idx_fin_tx_open", "cash_closing_id", "status", "transaction_at"),
    )

    id: Mapped[IdPK]
    type: Mapped[str] = mapped_column(String(20), nullable=False)
    category_id: Mapped[int] = mapped_column(
        IdType, ForeignKey("financial_categories.id"), nullable=False
    )
    payment_id: Mapped[int | None] = mapped_column(
        IdType, ForeignKey("payments.id"), unique=True
    )
    cash_closing_id: Mapped[int | None] = mapped_column(IdType, ForeignKey("cash_closings.id"))
    concept: Mapped[str] = mapped_column(String(200), nullable=False)
    amount: Mapped[Decimal] = mapped_column(Money, nullable=False)
    payment_method: Mapped[str] = mapped_column(String(30), nullable=False)
    transaction_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )
    status: Mapped[str] = mapped_column(String(20), default="ACTIVE", nullable=False)
    registered_by: Mapped[int] = mapped_column(IdType, ForeignKey("users.id"), nullable=False)
    notes: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)


# ---------------------------------------------------------------------------
# 2.7 Auditoría (append-only)
# ---------------------------------------------------------------------------
class AuditLog(Base):
    __tablename__ = "audit_logs"
    __table_args__ = (Index("idx_audit_entity", "entity_type", "entity_id", "created_at"),)

    id: Mapped[IdPK]
    user_id: Mapped[int | None] = mapped_column(IdType, ForeignKey("users.id"))
    action: Mapped[str] = mapped_column(String(80), nullable=False)
    entity_type: Mapped[str] = mapped_column(String(50), nullable=False)
    entity_id: Mapped[int] = mapped_column(IdType, nullable=False)
    old_values: Mapped[dict[str, Any] | None] = mapped_column(JSONType)
    new_values: Mapped[dict[str, Any] | None] = mapped_column(JSONType)
    ip_address: Mapped[str | None] = mapped_column(String(45))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)


# ---------------------------------------------------------------------------
# 2.8 Vinculación y Seguridad de Pagos (Anti-clonación / Anti-reúso)
# ---------------------------------------------------------------------------
class PaymentReference(Base):
    __tablename__ = "payment_references"
    __table_args__ = (
        CheckConstraint("expected_amount > 0", name="ck_pay_ref_amount_pos"),
        CheckConstraint(
            "concept_type IN ('MEMBERSHIP', 'REGISTRATION', 'CLASS', 'PRODUCT')",
            name="ck_pay_ref_concept_type",
        ),
        CheckConstraint(
            "status IN ('PENDING', 'PAID', 'EXPIRED', 'MANUAL_REVIEW', 'REJECTED')",
            name="ck_pay_ref_status",
        ),
        Index("idx_pay_ref_status_exp", "status", "expires_at"),
        Index("idx_pay_ref_customer", "customer_id", "created_at"),
    )

    id: Mapped[IdPK]
    payment_reference: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    customer_id: Mapped[int] = mapped_column(IdType, ForeignKey("customers.id"), nullable=False)
    plan_id: Mapped[int | None] = mapped_column(IdType, ForeignKey("membership_plans.id"))
    concept_type: Mapped[str] = mapped_column(String(30), nullable=False)
    concept: Mapped[str] = mapped_column(String(200), nullable=False)
    expected_amount: Mapped[Decimal] = mapped_column(Money, nullable=False)
    # Solo alias/identificador público del comercio; nunca cuentas ni tarjetas en texto plano
    expected_recipient_alias: Mapped[str | None] = mapped_column(String(120))
    status: Mapped[str] = mapped_column(String(20), default="PENDING", nullable=False)
    anomaly_flags: Mapped[list[str]] = mapped_column(JSONType, default=list, nullable=False)
    provider_tx_id: Mapped[str | None] = mapped_column(String(120), unique=True)
    payment_id: Mapped[int | None] = mapped_column(IdType, ForeignKey("payments.id"), unique=True)
    membership_id: Mapped[int | None] = mapped_column(IdType, ForeignKey("memberships.id"))
    created_by: Mapped[int] = mapped_column(IdType, ForeignKey("users.id"), nullable=False)
    validated_by: Mapped[int | None] = mapped_column(IdType, ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    confirmed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    notes: Mapped[str | None] = mapped_column(Text)


class PaymentAuditLog(Base):
    __tablename__ = "payment_audit_log"
    __table_args__ = (
        Index("idx_pay_audit_ref", "payment_reference_id", "created_at"),
        Index("idx_pay_audit_code", "payment_reference_code", "created_at"),
        Index("idx_pay_audit_action", "action", "created_at"),
    )

    id: Mapped[IdPK]
    payment_reference_id: Mapped[int | None] = mapped_column(
        IdType, ForeignKey("payment_references.id")
    )
    payment_reference_code: Mapped[str | None] = mapped_column(String(64))
    action: Mapped[str] = mapped_column(String(60), nullable=False)
    actor_id: Mapped[int | None] = mapped_column(IdType, ForeignKey("users.id"))
    customer_id: Mapped[int | None] = mapped_column(IdType, ForeignKey("customers.id"))
    ip_address: Mapped[str | None] = mapped_column(String(45))
    user_agent: Mapped[str | None] = mapped_column(String(255))
    result: Mapped[str] = mapped_column(String(30), nullable=False)
    details: Mapped[dict[str, Any] | None] = mapped_column(JSONType)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)


class PaymentValidationToken(Base):
    """Token validador de un solo uso (solo hash SHA-256 en BD) antes de consultar PaymentProvider."""

    __tablename__ = "payment_validation_tokens"
    __table_args__ = (
        CheckConstraint(
            "status IN ('ACTIVE', 'CONSUMED', 'INVALIDATED', 'EXPIRED')",
            name="ck_pay_val_tok_status",
        ),
        Index("idx_pay_val_tok_ref_status", "payment_reference_id", "status"),
        Index(
            "uq_pay_val_tok_one_active_per_ref",
            "payment_reference_id",
            unique=True,
            postgresql_where=text("status = 'ACTIVE'"),
            sqlite_where=text("status = 'ACTIVE'"),
        ),
    )

    id: Mapped[IdPK]
    payment_reference_id: Mapped[int] = mapped_column(
        IdType, ForeignKey("payment_references.id", ondelete="CASCADE"), nullable=False
    )
    token_hash: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    nonce: Mapped[str] = mapped_column(String(64), nullable=False)
    actor_id: Mapped[int] = mapped_column(IdType, ForeignKey("users.id"), nullable=False)
    ip_address: Mapped[str | None] = mapped_column(String(45))
    status: Mapped[str] = mapped_column(String(20), default="ACTIVE", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    consumed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    invalidated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
