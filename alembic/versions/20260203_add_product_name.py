"""Add product_name to transactions

Revision ID: 20260203_add_product_name
Revises: 20260203_fb_extension
Create Date: 2026-02-03

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '20260203_add_product_name'
down_revision: Union[str, None] = '20260203_fb_extension'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Add product_name column to transactions
    with op.batch_alter_table('transactions', schema=None) as batch_op:
        batch_op.add_column(sa.Column('product_name', sa.String(255), nullable=True))
        batch_op.create_index('ix_transactions_product_name', ['product_name'])


def downgrade() -> None:
    with op.batch_alter_table('transactions', schema=None) as batch_op:
        batch_op.drop_index('ix_transactions_product_name')
        batch_op.drop_column('product_name')
