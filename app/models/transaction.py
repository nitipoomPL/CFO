"""
AI CFO - Transaction Model (Central Ledger)
"""
import enum
import hashlib
from sqlalchemy import Column, String, Numeric, DateTime, Enum, ForeignKey, UniqueConstraint, Text, JSON, Index
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.models.base import Base, TimestampMixin, TenantMixin, generate_uuid


class TransactionType(str, enum.Enum):
    """Transaction type: income or expense."""
    INCOME = "income"
    EXPENSE = "expense"


class TransactionSource(str, enum.Enum):
    """Source of the transaction."""
    MANUAL = "manual"
    CSV_IMPORT = "csv_import"
    POS_IMPORT = "pos_import"
    LINE_BOT = "line_bot"
    # TODO: Add 'odoo' when Odoo integration is implemented


class ExpenseType(str, enum.Enum):
    """Expense classification for F&B businesses."""
    COGS = "cogs"           # Cost of Goods Sold (food/beverage costs)
    LABOR = "labor"         # Staff wages, benefits
    RENT = "rent"           # Rent, lease payments
    UTILITY = "utility"     # Electricity, water, gas
    MARKETING = "marketing" # Ads, promotions
    OTHER = "other"         # Miscellaneous


class Transaction(Base, TimestampMixin, TenantMixin):
    """
    Central ledger transaction model.
    This is the single source of truth for all financial data.
    Supports both simple transactions and POS-style item-level data.
    """
    __tablename__ = "transactions"
    __table_args__ = (
        UniqueConstraint("company_id", "dedup_hash", name="uq_transaction_dedup"),
        Index("ix_transaction_company_occurred", "company_id", "occurred_at"),
        Index("ix_transaction_company_type", "company_id", "type"),
        Index("ix_transaction_company_product", "company_id", "product_name"),
        Index("ix_transaction_company_receipt", "company_id", "receipt_no"),
    )
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=generate_uuid)
    
    # Core transaction data
    occurred_at = Column(DateTime(timezone=True), nullable=False, index=True)
    type = Column(Enum(TransactionType), nullable=False)
    amount = Column(Numeric(precision=18, scale=2), nullable=False)
    
    # Classification
    category_id = Column(
        UUID(as_uuid=True),
        ForeignKey("categories.id", ondelete="SET NULL"),
        nullable=True
    )
    channel = Column(String(100), nullable=True)  # e.g., "bank_transfer", "cash", "credit_card"
    expense_type = Column(Enum(ExpenseType), nullable=True)  # F&B expense classification
    
    # Metadata
    note = Column(Text, nullable=True)
    product_name = Column(String(255), nullable=True, index=True)  # For tracking top products
    source = Column(Enum(TransactionSource), default=TransactionSource.MANUAL, nullable=False)
    dedup_hash = Column(String(64), nullable=False, index=True)
    
    # POS-specific fields
    receipt_no = Column(String(100), nullable=True, index=True)  # ReceiptNo
    external_txn_id = Column(String(100), nullable=True)  # TransactionID from POS
    qty = Column(Numeric(precision=10, scale=2), nullable=True)  # Quantity sold
    unit_price = Column(Numeric(precision=10, scale=2), nullable=True)  # Price per unit
    discount = Column(Numeric(precision=10, scale=2), default=0)  # Discount amount
    cogs = Column(Numeric(precision=10, scale=2), nullable=True)  # Cost of Goods Sold
    gross_profit = Column(Numeric(precision=10, scale=2), nullable=True)  # Gross profit
    payment_method = Column(String(50), nullable=True)  # Cash, Card, PromptPay, etc.
    order_type = Column(String(50), nullable=True)  # Dine-in, Takeaway, Delivery
    cashier = Column(String(100), nullable=True)  # Cashier name
    table_no = Column(String(20), nullable=True)  # Table number
    category_name = Column(String(100), nullable=True)  # Category from POS (e.g., Coffee, Tea, Bakery)
    
    # Audit
    created_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    import_id = Column(UUID(as_uuid=True), ForeignKey("import_logs.id", ondelete="CASCADE"), nullable=True)
    
    # Custom fields data (dynamic per-company fields)
    custom_data = Column(JSON, nullable=True, default=dict)
    # Example: {"branch": "Central", "order_id": "12345"}
    
    
    # Relationships
    company = relationship("Company", back_populates="transactions")
    category = relationship("Category", back_populates="transactions")
    created_by_user = relationship("User", back_populates="transactions")
    attachments = relationship("Attachment", back_populates="transaction", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<Transaction {self.type.value} {self.amount} on {self.occurred_at}>"
    
    @classmethod
    def compute_dedup_hash(
        cls,
        company_id: str,
        occurred_at: str,
        amount: str,
        type: str,
        channel: str | None = None,
        # POS-specific fields for more precise deduplication
        external_txn_id: str | None = None,
        receipt_no: str | None = None,
        product_name: str | None = None,
        qty: str | None = None,
    ) -> str:
        """
        Compute deduplication hash for a transaction.
        Used to prevent duplicate entries from imports.
        
        For POS imports, uses: company_id + external_txn_id + receipt_no + occurred_at + product_name + qty + amount
        For regular imports: company_id + occurred_at + amount + type + channel
        """
        # Normalize product name for consistent dedup
        product_key = product_name.lower().strip() if product_name else ''
        
        # Use POS-style hash if external_txn_id or receipt_no is present
        if external_txn_id or receipt_no:
            data = f"{company_id}:{external_txn_id or ''}:{receipt_no or ''}:{occurred_at}:{product_key}:{qty or ''}:{amount}"
        else:
            data = f"{company_id}:{occurred_at}:{amount}:{type}:{channel or ''}"
        
        return hashlib.sha256(data.encode()).hexdigest()

