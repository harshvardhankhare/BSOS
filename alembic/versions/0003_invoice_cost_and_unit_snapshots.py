"""Snapshot product cost and unit on invoice lines for reporting.

Revision ID: 0003_invoice_snapshots
Revises: 0002_product_stock
Create Date: 2026-12-01
"""
from alembic import op
import sqlalchemy as sa

revision = "0003_invoice_snapshots"
down_revision = "0002_product_stock"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("invoice_lines", sa.Column("cost_price", sa.Integer(), nullable=True))
    op.add_column("invoice_lines", sa.Column("unit", sa.String(length=24), nullable=True))


def downgrade() -> None:
    op.drop_column("invoice_lines", "unit")
    op.drop_column("invoice_lines", "cost_price")
