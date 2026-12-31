"""Tabla payment_validation_tokens para tokens validadores de un solo uso.

Revision ID: 0003_payment_validation_tokens
Revises: 0002_payment_references
Create Date: 2026-12-31
"""

from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = "0003_payment_validation_tokens"
down_revision: Union[str, None] = "0002_payment_references"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

IdType = sa.BigInteger().with_variant(sa.Integer(), "sqlite")


def upgrade() -> None:
    op.create_table(
        "payment_validation_tokens",
        sa.Column("id", IdType, primary_key=True, autoincrement=True),
        sa.Column(
            "payment_reference_id",
            IdType,
            sa.ForeignKey("payment_references.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("token_hash", sa.String(64), nullable=False, unique=True),
        sa.Column("nonce", sa.String(64), nullable=False),
        sa.Column("actor_id", IdType, sa.ForeignKey("users.id"), nullable=False),
        sa.Column("ip_address", sa.String(45), nullable=True),
        sa.Column("status", sa.String(20), nullable=False, server_default="ACTIVE"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("consumed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("invalidated_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "status IN ('ACTIVE', 'CONSUMED', 'INVALIDATED', 'EXPIRED')",
            name="ck_pay_val_tok_status",
        ),
    )
    op.create_index(
        "idx_pay_val_tok_ref_status",
        "payment_validation_tokens",
        ["payment_reference_id", "status"],
    )
    op.create_index(
        "uq_pay_val_tok_one_active_per_ref",
        "payment_validation_tokens",
        ["payment_reference_id"],
        unique=True,
        postgresql_where=sa.text("status = 'ACTIVE'"),
        sqlite_where=sa.text("status = 'ACTIVE'"),
    )


def downgrade() -> None:
    op.drop_index("uq_pay_val_tok_one_active_per_ref", table_name="payment_validation_tokens")
    op.drop_index("idx_pay_val_tok_ref_status", table_name="payment_validation_tokens")
    op.drop_table("payment_validation_tokens")
