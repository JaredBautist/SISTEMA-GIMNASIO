"""Esquema inicial de 19 tablas normalizadas (07-database-design.md).

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-12-30
"""

from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "0001_initial_schema"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

IdType = sa.BigInteger().with_variant(sa.Integer(), "sqlite")
JSONType = sa.JSON().with_variant(postgresql.JSONB(), "postgresql")


def upgrade() -> None:
    op.create_table(
        "roles",
        sa.Column("id", IdType, primary_key=True, autoincrement=True),
        sa.Column("code", sa.String(40), nullable=False, unique=True),
        sa.Column("name", sa.String(80), nullable=False),
        sa.Column("description", sa.String(255)),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "permissions",
        sa.Column("id", IdType, primary_key=True, autoincrement=True),
        sa.Column("code", sa.String(80), nullable=False, unique=True),
        sa.Column("module", sa.String(50), nullable=False),
        sa.Column("description", sa.String(255)),
    )

    op.create_table(
        "role_permissions",
        sa.Column("role_id", IdType, sa.ForeignKey("roles.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("permission_id", IdType, sa.ForeignKey("permissions.id", ondelete="CASCADE"), primary_key=True),
    )

    op.create_table(
        "users",
        sa.Column("id", IdType, primary_key=True, autoincrement=True),
        sa.Column("role_id", IdType, sa.ForeignKey("roles.id"), nullable=False),
        sa.Column("username", sa.String(60), nullable=False, unique=True),
        sa.Column("email", sa.String(120), nullable=False, unique=True),
        sa.Column("full_name", sa.String(120), nullable=False),
        sa.Column("password_hash", sa.String(255), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("revoked_jtis", JSONType, nullable=False),
        sa.Column("last_login_at", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "gym_settings",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("gym_name", sa.String(150), nullable=False),
        sa.Column("tax_id", sa.String(50)),
        sa.Column("phone", sa.String(40)),
        sa.Column("address", sa.String(200)),
        sa.Column("timezone", sa.String(64), nullable=False),
        sa.Column("expiring_soon_days", sa.Integer(), nullable=False),
        sa.Column("printer_mode", sa.String(30), nullable=False),
        sa.Column("printer_width_mm", sa.Integer(), nullable=False),
        sa.Column("printer_host", sa.String(120)),
        sa.Column("printer_port", sa.Integer()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("expiring_soon_days >= 0", name="ck_gym_settings_expiring_days"),
        sa.CheckConstraint("printer_width_mm IN (58, 80)", name="ck_gym_settings_printer_width"),
    )

    op.create_table(
        "customers",
        sa.Column("id", IdType, primary_key=True, autoincrement=True),
        sa.Column("internal_code", sa.String(30), nullable=False, unique=True),
        sa.Column("first_name", sa.String(100), nullable=False),
        sa.Column("last_name", sa.String(100), nullable=False),
        sa.Column("document_number", sa.String(40), nullable=False, unique=True),
        sa.Column("phone", sa.String(30), nullable=False),
        sa.Column("email", sa.String(120)),
        sa.Column("birth_date", sa.Date()),
        sa.Column("address", sa.String(200)),
        sa.Column("photo_url", sa.String(500)),
        sa.Column("notes", sa.Text()),
        sa.Column("data_consent", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("data_consent_at", sa.DateTime(timezone=True)),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("idx_customers_phone", "customers", ["phone"])
    op.create_index("idx_customers_status", "customers", ["status"])

    op.create_table(
        "membership_plans",
        sa.Column("id", IdType, primary_key=True, autoincrement=True),
        sa.Column("name", sa.String(100), nullable=False, unique=True),
        sa.Column("description", sa.String(255)),
        sa.Column("duration_unit", sa.String(15), nullable=False),
        sa.Column("duration_value", sa.Integer(), nullable=False),
        sa.Column("price", sa.Numeric(12, 2), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("duration_value > 0", name="ck_membership_plans_duration_pos"),
        sa.CheckConstraint("price >= 0", name="ck_membership_plans_price_nonneg"),
        sa.CheckConstraint("duration_unit IN ('DAYS', 'MONTHS')", name="ck_membership_plans_unit"),
    )

    op.create_table(
        "memberships",
        sa.Column("id", IdType, primary_key=True, autoincrement=True),
        sa.Column("customer_id", IdType, sa.ForeignKey("customers.id"), nullable=False),
        sa.Column("plan_id", IdType, sa.ForeignKey("membership_plans.id"), nullable=False),
        sa.Column("previous_membership_id", IdType, sa.ForeignKey("memberships.id")),
        sa.Column("plan_name_snapshot", sa.String(100), nullable=False),
        sa.Column("price_snapshot", sa.Numeric(12, 2), nullable=False),
        sa.Column("start_date", sa.Date(), nullable=False),
        sa.Column("end_date", sa.Date(), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("notes", sa.Text()),
        sa.Column("created_by", IdType, sa.ForeignKey("users.id"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("end_date >= start_date", name="ck_memberships_dates"),
        sa.CheckConstraint("status IN ('ACTIVE', 'SUSPENDED', 'CANCELLED')", name="ck_memberships_status"),
    )
    op.create_index("idx_memberships_customer_dates", "memberships", ["customer_id", "end_date"])

    op.create_table(
        "payments",
        sa.Column("id", IdType, primary_key=True, autoincrement=True),
        sa.Column("customer_id", IdType, sa.ForeignKey("customers.id"), nullable=False),
        sa.Column("membership_id", IdType, sa.ForeignKey("memberships.id")),
        sa.Column("concept", sa.String(200), nullable=False),
        sa.Column("amount", sa.Numeric(12, 2), nullable=False),
        sa.Column("payment_method", sa.String(30), nullable=False),
        sa.Column("payment_method_detail", sa.String(100)),
        sa.Column("paid_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("idempotency_key", sa.String(64), nullable=False, unique=True),
        sa.Column("registered_by", IdType, sa.ForeignKey("users.id"), nullable=False),
        sa.Column("voided_by", IdType, sa.ForeignKey("users.id")),
        sa.Column("voided_at", sa.DateTime(timezone=True)),
        sa.Column("void_reason", sa.String(255)),
        sa.Column("notes", sa.Text()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("amount > 0", name="ck_payments_amount_pos"),
        sa.CheckConstraint("status IN ('COMPLETED', 'VOIDED')", name="ck_payments_status"),
    )
    op.create_index("idx_payments_customer_paid", "payments", ["customer_id", "paid_at"])
    op.create_index("idx_payments_paid_at", "payments", ["paid_at"])

    op.create_table(
        "payment_receipts",
        sa.Column("id", IdType, primary_key=True, autoincrement=True),
        sa.Column("payment_id", IdType, sa.ForeignKey("payments.id"), nullable=False, unique=True),
        sa.Column("receipt_number", sa.String(30), nullable=False, unique=True),
        sa.Column("issued_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("print_status", sa.String(20), nullable=False),
        sa.Column("printed_at", sa.DateTime(timezone=True)),
        sa.Column("printer_width_mm", sa.Integer(), nullable=False),
        sa.Column("receipt_snapshot", JSONType, nullable=False),
    )

    op.create_table(
        "attendance_records",
        sa.Column("id", IdType, primary_key=True, autoincrement=True),
        sa.Column("customer_id", IdType, sa.ForeignKey("customers.id"), nullable=False),
        sa.Column("membership_id", IdType, sa.ForeignKey("memberships.id")),
        sa.Column("attendance_date", sa.Date(), nullable=False),
        sa.Column("check_in_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("check_out_at", sa.DateTime(timezone=True)),
        sa.Column("identification_method", sa.String(20), nullable=False),
        sa.Column("is_exception", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("override_reason", sa.String(255)),
        sa.Column("authorized_by", IdType, sa.ForeignKey("users.id")),
        sa.Column("registered_by", IdType, sa.ForeignKey("users.id"), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
    )
    op.create_index("idx_attendance_date", "attendance_records", ["attendance_date", "check_in_at"])
    op.create_index(
        "uq_attendance_open_customer_day",
        "attendance_records",
        ["customer_id", "attendance_date"],
        unique=True,
        postgresql_where=sa.text("check_out_at IS NULL"),
        sqlite_where=sa.text("check_out_at IS NULL"),
    )

    op.create_table(
        "exercises",
        sa.Column("id", IdType, primary_key=True, autoincrement=True),
        sa.Column("name", sa.String(120), nullable=False, unique=True),
        sa.Column("muscle_group", sa.String(80), nullable=False),
        sa.Column("description", sa.Text()),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "routines",
        sa.Column("id", IdType, primary_key=True, autoincrement=True),
        sa.Column("name", sa.String(120), nullable=False),
        sa.Column("description", sa.Text()),
        sa.Column("goal", sa.String(120)),
        sa.Column("created_by", IdType, sa.ForeignKey("users.id"), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "routine_exercises",
        sa.Column("id", IdType, primary_key=True, autoincrement=True),
        sa.Column("routine_id", IdType, sa.ForeignKey("routines.id", ondelete="CASCADE"), nullable=False),
        sa.Column("exercise_id", IdType, sa.ForeignKey("exercises.id"), nullable=False),
        sa.Column("sort_order", sa.Integer(), nullable=False),
        sa.Column("sets", sa.Integer(), nullable=False),
        sa.Column("reps", sa.String(50), nullable=False),
        sa.Column("rest_seconds", sa.Integer(), nullable=False),
        sa.Column("notes", sa.String(255)),
        sa.CheckConstraint("sets > 0", name="ck_routine_exercises_sets_pos"),
        sa.CheckConstraint("rest_seconds >= 0", name="ck_routine_exercises_rest_nonneg"),
    )

    op.create_table(
        "customer_routines",
        sa.Column("id", IdType, primary_key=True, autoincrement=True),
        sa.Column("customer_id", IdType, sa.ForeignKey("customers.id"), nullable=False),
        sa.Column("routine_id", IdType, sa.ForeignKey("routines.id"), nullable=False),
        sa.Column("assigned_by", IdType, sa.ForeignKey("users.id"), nullable=False),
        sa.Column("assigned_date", sa.Date(), nullable=False),
        sa.Column("end_date", sa.Date()),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("notes", sa.Text()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index(
        "uq_customer_active_routine",
        "customer_routines",
        ["customer_id"],
        unique=True,
        postgresql_where=sa.text("is_active = true"),
        sqlite_where=sa.text("is_active = 1"),
    )

    op.create_table(
        "financial_categories",
        sa.Column("id", IdType, primary_key=True, autoincrement=True),
        sa.Column("name", sa.String(100), nullable=False, unique=True),
        sa.Column("type", sa.String(20), nullable=False),
        sa.Column("is_system", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.CheckConstraint("type IN ('INCOME', 'EXPENSE')", name="ck_fin_categories_type"),
    )

    op.create_table(
        "cash_closings",
        sa.Column("id", IdType, primary_key=True, autoincrement=True),
        sa.Column("period_type", sa.String(20), nullable=False),
        sa.Column("period_start", sa.DateTime(timezone=True), nullable=False),
        sa.Column("period_end", sa.DateTime(timezone=True), nullable=False),
        sa.Column("total_income_cash", sa.Numeric(12, 2), nullable=False),
        sa.Column("total_income_transfer", sa.Numeric(12, 2), nullable=False),
        sa.Column("total_income_other", sa.Numeric(12, 2), nullable=False),
        sa.Column("total_expenses", sa.Numeric(12, 2), nullable=False),
        sa.Column("net_balance", sa.Numeric(12, 2), nullable=False),
        sa.Column("counted_cash", sa.Numeric(12, 2)),
        sa.Column("cash_difference", sa.Numeric(12, 2)),
        sa.Column("notes", sa.Text()),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("closed_by", IdType, sa.ForeignKey("users.id"), nullable=False),
        sa.Column("closed_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "financial_transactions",
        sa.Column("id", IdType, primary_key=True, autoincrement=True),
        sa.Column("type", sa.String(20), nullable=False),
        sa.Column("category_id", IdType, sa.ForeignKey("financial_categories.id"), nullable=False),
        sa.Column("payment_id", IdType, sa.ForeignKey("payments.id"), unique=True),
        sa.Column("cash_closing_id", IdType, sa.ForeignKey("cash_closings.id")),
        sa.Column("concept", sa.String(200), nullable=False),
        sa.Column("amount", sa.Numeric(12, 2), nullable=False),
        sa.Column("payment_method", sa.String(30), nullable=False),
        sa.Column("transaction_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("registered_by", IdType, sa.ForeignKey("users.id"), nullable=False),
        sa.Column("notes", sa.Text()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("amount > 0", name="ck_fin_tx_amount_pos"),
        sa.CheckConstraint("type IN ('INCOME', 'EXPENSE')", name="ck_fin_tx_type"),
        sa.CheckConstraint("status IN ('ACTIVE', 'VOIDED')", name="ck_fin_tx_status"),
    )
    op.create_index("idx_fin_tx_open", "financial_transactions", ["cash_closing_id", "status", "transaction_at"])

    op.create_table(
        "audit_logs",
        sa.Column("id", IdType, primary_key=True, autoincrement=True),
        sa.Column("user_id", IdType, sa.ForeignKey("users.id")),
        sa.Column("action", sa.String(80), nullable=False),
        sa.Column("entity_type", sa.String(50), nullable=False),
        sa.Column("entity_id", IdType, nullable=False),
        sa.Column("old_values", JSONType),
        sa.Column("new_values", JSONType),
        sa.Column("ip_address", sa.String(45)),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("idx_audit_entity", "audit_logs", ["entity_type", "entity_id", "created_at"])


def downgrade() -> None:
    for table in [
        "audit_logs",
        "financial_transactions",
        "cash_closings",
        "financial_categories",
        "customer_routines",
        "routine_exercises",
        "routines",
        "exercises",
        "attendance_records",
        "payment_receipts",
        "payments",
        "memberships",
        "membership_plans",
        "customers",
        "gym_settings",
        "users",
        "role_permissions",
        "permissions",
        "roles",
    ]:
        op.drop_table(table)
