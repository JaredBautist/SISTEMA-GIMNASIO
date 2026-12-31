"""Tablas payment_references y payment_audit_log para vinculación segura de pagos.

Revision ID: 0002_payment_references
Revises: 0001_initial_schema
Create Date: 2026-12-30
"""

from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "0002_payment_references"
down_revision: Union[str, None] = "0001_initial_schema"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

IdType = sa.BigInteger().with_variant(sa.Integer(), "sqlite")
JSONType = sa.JSON().with_variant(postgresql.JSONB(), "postgresql")


def upgrade() -> None:
    op.create_table(
        "payment_references",
        sa.Column("id", IdType, primary_key=True, autoincrement=True),
        sa.Column("payment_reference", sa.String(64), nullable=False, unique=True),
        sa.Column("customer_id", IdType, sa.ForeignKey("customers.id"), nullable=False),
        sa.Column("plan_id", IdType, sa.ForeignKey("membership_plans.id"), nullable=True),
        sa.Column("concept_type", sa.String(30), nullable=False),
        sa.Column("concept", sa.String(200), nullable=False),
        sa.Column("expected_amount", sa.Numeric(12, 2), nullable=False),
        sa.Column("expected_recipient_alias", sa.String(120), nullable=True),
        sa.Column("status", sa.String(20), nullable=False, server_default="PENDING"),
        sa.Column("anomaly_flags", JSONType, nullable=False),
        sa.Column("provider_tx_id", sa.String(120), nullable=True, unique=True),
        sa.Column("payment_id", IdType, sa.ForeignKey("payments.id"), nullable=True, unique=True),
        sa.Column("membership_id", IdType, sa.ForeignKey("memberships.id"), nullable=True),
        sa.Column("created_by", IdType, sa.ForeignKey("users.id"), nullable=False),
        sa.Column("validated_by", IdType, sa.ForeignKey("users.id"), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("confirmed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.CheckConstraint("expected_amount > 0", name="ck_pay_ref_amount_pos"),
        sa.CheckConstraint(
            "concept_type IN ('MEMBERSHIP', 'REGISTRATION', 'CLASS', 'PRODUCT')",
            name="ck_pay_ref_concept_type",
        ),
        sa.CheckConstraint(
            "status IN ('PENDING', 'PAID', 'EXPIRED', 'MANUAL_REVIEW', 'REJECTED')",
            name="ck_pay_ref_status",
        ),
    )
    op.create_index("idx_pay_ref_status_exp", "payment_references", ["status", "expires_at"])
    op.create_index("idx_pay_ref_customer", "payment_references", ["customer_id", "created_at"])

    op.create_table(
        "payment_audit_log",
        sa.Column("id", IdType, primary_key=True, autoincrement=True),
        sa.Column(
            "payment_reference_id",
            IdType,
            sa.ForeignKey("payment_references.id"),
            nullable=True,
        ),
        sa.Column("payment_reference_code", sa.String(64), nullable=True),
        sa.Column("action", sa.String(60), nullable=False),
        sa.Column("actor_id", IdType, sa.ForeignKey("users.id"), nullable=True),
        sa.Column("customer_id", IdType, sa.ForeignKey("customers.id"), nullable=True),
        sa.Column("ip_address", sa.String(45), nullable=True),
        sa.Column("user_agent", sa.String(255), nullable=True),
        sa.Column("result", sa.String(30), nullable=False),
        sa.Column("details", JSONType, nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index(
        "idx_pay_audit_ref", "payment_audit_log", ["payment_reference_id", "created_at"]
    )
    op.create_index(
        "idx_pay_audit_code", "payment_audit_log", ["payment_reference_code", "created_at"]
    )
    op.create_index("idx_pay_audit_action", "payment_audit_log", ["action", "created_at"])


def downgrade() -> None:
    op.drop_index("idx_pay_audit_action", table_name="payment_audit_log")
    op.drop_index("idx_pay_audit_code", table_name="payment_audit_log")
    op.drop_index("idx_pay_audit_ref", table_name="payment_audit_log")
    op.drop_table("payment_audit_log")
    op.drop_index("idx_pay_ref_customer", table_name="payment_references")
    op.drop_index("idx_pay_ref_status_exp", table_name="payment_references")
    op.drop_table("payment_references")
