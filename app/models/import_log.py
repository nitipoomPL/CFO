"""
AI CFO - Import Log Models
"""
import enum
from sqlalchemy import Column, String, Integer, Text, Enum, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.models.base import Base, TimestampMixin, TenantMixin, generate_uuid


class ImportStatus(str, enum.Enum):
    """Status of an import job."""
    PENDING = "pending"
    VALIDATING = "validating"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    PARTIAL = "partial"  # Some rows failed
    ROLLED_BACK = "rolled_back"


class ImportLog(Base, TimestampMixin, TenantMixin):
    """
    Import log model for tracking CSV/Excel imports.
    """
    __tablename__ = "import_logs"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=generate_uuid)
    filename = Column(String(255), nullable=False)
    status = Column(Enum(ImportStatus), default=ImportStatus.PENDING, nullable=False)
    total_rows = Column(Integer, default=0, nullable=False)
    success_rows = Column(Integer, default=0, nullable=False)
    error_rows = Column(Integer, default=0, nullable=False)
    duplicate_rows = Column(Integer, default=0, nullable=False)
    
    # Column mapping used (JSON stored as text)
    column_mapping = Column(Text, nullable=True)
    
    # User who initiated the import
    created_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    
    # Relationships
    company = relationship("Company", back_populates="import_logs")
    errors = relationship("ImportError", back_populates="import_log", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<ImportLog {self.filename} ({self.status.value})>"


class ImportError(Base, TimestampMixin):
    """
    Import error details for each failed row.
    """
    __tablename__ = "import_errors"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=generate_uuid)
    import_id = Column(
        UUID(as_uuid=True),
        ForeignKey("import_logs.id", ondelete="CASCADE"),
        nullable=False
    )
    row_number = Column(Integer, nullable=False)
    error_message = Column(Text, nullable=False)
    row_data = Column(Text, nullable=True)  # Original row data as JSON
    
    # Relationships
    import_log = relationship("ImportLog", back_populates="errors")
    
    def __repr__(self):
        return f"<ImportError row={self.row_number}>"
