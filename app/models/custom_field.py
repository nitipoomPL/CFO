"""
AI CFO - Transaction Custom Field Model

Allows each company to define their own custom fields for transactions.
"""
import enum
from sqlalchemy import Column, String, Boolean, Integer, Enum, ForeignKey, UniqueConstraint, JSON
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.models.base import Base, TimestampMixin, TenantMixin, generate_uuid


class FieldType(str, enum.Enum):
    """Custom field data type."""
    TEXT = "text"
    NUMBER = "number"
    DATE = "date"
    BOOLEAN = "boolean"
    SELECT = "select"


class TransactionCustomField(Base, TimestampMixin, TenantMixin):
    """
    Custom field definition for transactions.
    Each company can define their own custom fields.
    """
    __tablename__ = "transaction_custom_fields"
    __table_args__ = (
        UniqueConstraint("company_id", "key", name="uq_custom_field_company_key"),
    )
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=generate_uuid)
    
    # Field definition
    key = Column(String(100), nullable=False, index=True)  # snake_case identifier
    label = Column(String(255), nullable=False)  # UI display name
    field_type = Column(Enum(FieldType), nullable=False, default=FieldType.TEXT)
    
    # Validation
    is_required = Column(Boolean, default=False, nullable=False)
    options = Column(JSON, nullable=True)  # For select type: ["option1", "option2"]
    
    # Display settings
    show_in_form = Column(Boolean, default=True, nullable=False)
    show_in_table = Column(Boolean, default=False, nullable=False)
    order_index = Column(Integer, default=0, nullable=False)
    
    # Relationships
    company = relationship("Company", back_populates="custom_fields")
    
    def __repr__(self):
        return f"<TransactionCustomField {self.key} ({self.field_type.value})>"
