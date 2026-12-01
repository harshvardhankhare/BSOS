"""Add product cost/selling prices and fractional stock quantities.

Revision ID: 0002_product_stock
Revises: 0001_initial
Create Date: 2026-12-01
"""
from alembic import op
import sqlalchemy as sa

revision = "0002_product_stock"
down_revision = "0001_initial"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("products", sa.Column("cost_price", sa.Integer(), nullable=False, server_default="0"))
    op.alter_column("products", "unit_price", new_column_name="selling_price")
    op.alter_column("products", "quantity_on_hand", type_=sa.Numeric(14, 3), existing_type=sa.Integer())
    op.alter_column("products", "reorder_level", type_=sa.Numeric(14, 3), existing_type=sa.Integer())
    op.alter_column("stock_movements", "quantity_delta", type_=sa.Numeric(14, 3), existing_type=sa.Integer())
    op.alter_column("invoice_lines", "quantity", type_=sa.Numeric(14, 3), existing_type=sa.Integer())
    op.alter_column("products", "cost_price", server_default=None)


def downgrade() -> None:
    op.alter_column("invoice_lines", "quantity", type_=sa.Integer(), existing_type=sa.Numeric(14, 3))
    op.alter_column("stock_movements", "quantity_delta", type_=sa.Integer(), existing_type=sa.Numeric(14, 3))
    op.alter_column("products", "reorder_level", type_=sa.Integer(), existing_type=sa.Numeric(14, 3))
    op.alter_column("products", "quantity_on_hand", type_=sa.Integer(), existing_type=sa.Numeric(14, 3))
    op.alter_column("products", "selling_price", new_column_name="unit_price")
    op.drop_column("products", "cost_price")

