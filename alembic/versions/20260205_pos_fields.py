"""Add POS fields to transactions

Revision ID: 20260205_pos_fields
Revises: 20260204_1325_356227770964_merge_custom_fields
Create Date: 2026-02-05 15:35:00

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '20260205_pos_fields'
down_revision = '20260204_1325_356227770964_merge_custom_fields'
branch_labels = None
depends_on = None


def upgrade():
    # Add POS-specific fields to transactions
    op.add_column('transactions', sa.Column('receipt_no', sa.String(100), nullable=True))
    op.add_column('transactions', sa.Column('external_txn_id', sa.String(100), nullable=True))
    op.add_column('transactions', sa.Column('qty', sa.Numeric(precision=10, scale=2), nullable=True))
    op.add_column('transactions', sa.Column('unit_price', sa.Numeric(precision=10, scale=2), nullable=True))
    op.add_column('transactions', sa.Column('discount', sa.Numeric(precision=10, scale=2), server_default='0'))
    op.add_column('transactions', sa.Column('cogs', sa.Numeric(precision=10, scale=2), nullable=True))
    op.add_column('transactions', sa.Column('gross_profit', sa.Numeric(precision=10, scale=2), nullable=True))
    op.add_column('transactions', sa.Column('payment_method', sa.String(50), nullable=True))
    op.add_column('transactions', sa.Column('order_type', sa.String(50), nullable=True))
    op.add_column('transactions', sa.Column('cashier', sa.String(100), nullable=True))
    op.add_column('transactions', sa.Column('table_no', sa.String(20), nullable=True))
    op.add_column('transactions', sa.Column('category_name', sa.String(100), nullable=True))
    
    # Add indexes for performance
    op.create_index('ix_transaction_company_receipt', 'transactions', ['company_id', 'receipt_no'])
    op.create_index('ix_transaction_payment_method', 'transactions', ['company_id', 'payment_method'])
    op.create_index('ix_transaction_cashier', 'transactions', ['company_id', 'cashier'])
    op.create_index('ix_transaction_order_type', 'transactions', ['company_id', 'order_type'])


def downgrade():
    # Remove indexes
    op.drop_index('ix_transaction_order_type', table_name='transactions')
    op.drop_index('ix_transaction_cashier', table_name='transactions')
    op.drop_index('ix_transaction_payment_method', table_name='transactions')
    op.drop_index('ix_transaction_company_receipt', table_name='transactions')
    
    # Remove columns
    op.drop_column('transactions', 'category_name')
    op.drop_column('transactions', 'table_no')
    op.drop_column('transactions', 'cashier')
    op.drop_column('transactions', 'order_type')
    op.drop_column('transactions', 'payment_method')
    op.drop_column('transactions', 'gross_profit')
    op.drop_column('transactions', 'cogs')
    op.drop_column('transactions', 'discount')
    op.drop_column('transactions', 'unit_price')
    op.drop_column('transactions', 'qty')
    op.drop_column('transactions', 'external_txn_id')
    op.drop_column('transactions', 'receipt_no')
