"""Add custom fields support

Revision ID: 20260204_custom_fields
Revises: 20260203_fb_extension
Create Date: 2026-02-04

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '20260204_custom_fields'
down_revision = '20260203_fb_extension'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Create transaction_custom_fields table
    op.create_table(
        'transaction_custom_fields',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('company_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('companies.id', ondelete='CASCADE'), nullable=False),
        sa.Column('key', sa.String(100), nullable=False, index=True),
        sa.Column('label', sa.String(255), nullable=False),
        sa.Column('field_type', sa.Enum('text', 'number', 'date', 'boolean', 'select', name='fieldtype'), nullable=False, server_default='text'),
        sa.Column('is_required', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('options', sa.JSON(), nullable=True),
        sa.Column('show_in_form', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('show_in_table', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('order_index', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now()),
        sa.UniqueConstraint('company_id', 'key', name='uq_custom_field_company_key'),
    )
    
    # Add custom_data column to transactions
    op.add_column('transactions', sa.Column('custom_data', sa.JSON(), nullable=True))
    
    # Add settings column to companies
    op.add_column('companies', sa.Column('settings', sa.JSON(), nullable=True))
    
    # Add indexes for better query performance
    op.create_index('idx_transactions_company_date', 'transactions', ['company_id', 'occurred_at'])
    op.create_index('idx_transactions_company_type', 'transactions', ['company_id', 'type'])
    op.create_index('idx_transactions_company_product', 'transactions', ['company_id', 'product_name'])


def downgrade() -> None:
    # Remove indexes
    op.drop_index('idx_transactions_company_product')
    op.drop_index('idx_transactions_company_type')
    op.drop_index('idx_transactions_company_date')
    
    # Remove columns
    op.drop_column('companies', 'settings')
    op.drop_column('transactions', 'custom_data')
    
    # Drop table
    op.drop_table('transaction_custom_fields')
    
    # Drop enum type
    op.execute('DROP TYPE IF EXISTS fieldtype')
