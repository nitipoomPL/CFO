"""add F&B extension tables

Revision ID: 20260203_fb_extension
Revises: d3e550102b75
Create Date: 2026-02-03

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '20260203_fb_extension'
down_revision = 'd3e550102b75'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Create business_type enum
    business_type_enum = postgresql.ENUM('cafe', 'restaurant', name='businesstype', create_type=False)
    business_type_enum.create(op.get_bind(), checkfirst=True)
    
    # Create expense_type enum
    expense_type_enum = postgresql.ENUM('cogs', 'labor', 'rent', 'utility', 'marketing', 'other', name='expensetype', create_type=False)
    expense_type_enum.create(op.get_bind(), checkfirst=True)
    
    # Add business_type to companies
    op.add_column('companies', sa.Column('business_type', sa.Enum('cafe', 'restaurant', name='businesstype'), nullable=True))
    
    # Add expense_type to transactions
    op.add_column('transactions', sa.Column('expense_type', sa.Enum('cogs', 'labor', 'rent', 'utility', 'marketing', 'other', name='expensetype'), nullable=True))
    
    # Create menus table
    op.create_table('menus',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('company_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('name', sa.String(255), nullable=False),
        sa.Column('category', sa.String(100), nullable=True),
        sa.Column('description', sa.String(500), nullable=True),
        sa.Column('selling_price', sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column('cost_per_unit', sa.Numeric(precision=10, scale=2), nullable=False, server_default='0'),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['company_id'], ['companies.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_menus_company_id', 'menus', ['company_id'])
    
    # Create menu_sales table
    op.create_table('menu_sales',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('company_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('menu_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('quantity', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('date', sa.Date(), nullable=False),
        sa.Column('revenue', sa.Numeric(precision=12, scale=2), nullable=False, server_default='0'),
        sa.Column('shift', sa.Integer(), nullable=True),
        sa.Column('channel', sa.String(50), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['company_id'], ['companies.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['menu_id'], ['menus.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_menu_sales_company_id', 'menu_sales', ['company_id'])
    op.create_index('ix_menu_sales_menu_id', 'menu_sales', ['menu_id'])
    op.create_index('ix_menu_sales_date', 'menu_sales', ['date'])


def downgrade() -> None:
    # Drop tables
    op.drop_index('ix_menu_sales_date', table_name='menu_sales')
    op.drop_index('ix_menu_sales_menu_id', table_name='menu_sales')
    op.drop_index('ix_menu_sales_company_id', table_name='menu_sales')
    op.drop_table('menu_sales')
    
    op.drop_index('ix_menus_company_id', table_name='menus')
    op.drop_table('menus')
    
    # Drop columns
    op.drop_column('transactions', 'expense_type')
    op.drop_column('companies', 'business_type')
    
    # Drop enums
    op.execute('DROP TYPE IF EXISTS expensetype')
    op.execute('DROP TYPE IF EXISTS businesstype')
