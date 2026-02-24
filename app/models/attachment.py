"""
AI CFO - Attachment Model
"""
from sqlalchemy import Column, String, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.models.base import Base, TimestampMixin, TenantMixin, generate_uuid


class Attachment(Base, TimestampMixin, TenantMixin):
    """
    File attachment model for transactions.
    Supports receipts, invoices, and other documents.
    """
    __tablename__ = "attachments"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=generate_uuid)
    transaction_id = Column(
        UUID(as_uuid=True),
        ForeignKey("transactions.id", ondelete="CASCADE"),
        nullable=False
    )
    file_name = Column(String(255), nullable=False)
    file_url = Column(String(500), nullable=False)
    file_type = Column(String(50), nullable=True)  # mime type
    file_size = Column(String(20), nullable=True)  # e.g., "1.5MB"
    
    # Relationships
    transaction = relationship("Transaction", back_populates="attachments")
    
    def __repr__(self):
        return f"<Attachment {self.file_name}>"
