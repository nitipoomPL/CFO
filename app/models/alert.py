"""
AI CFO - Alert Model
"""
import enum
from sqlalchemy import Column, String, Boolean, Text, Enum
from sqlalchemy.dialects.postgresql import UUID

from app.models.base import Base, TimestampMixin, TenantMixin, generate_uuid


class AlertType(str, enum.Enum):
    """Type of alert."""
    EXPENSE_THRESHOLD = "expense_threshold"
    CASHFLOW_NEGATIVE = "cashflow_negative"
    ABNORMAL_SPIKE = "abnormal_spike"
    CUSTOM = "custom"


class AlertSeverity(str, enum.Enum):
    """Severity level of alert."""
    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"


class Alert(Base, TimestampMixin, TenantMixin):
    """
    Alert model for notifications and warnings.
    """
    __tablename__ = "alerts"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=generate_uuid)
    type = Column(Enum(AlertType), nullable=False)
    severity = Column(Enum(AlertSeverity), default=AlertSeverity.WARNING, nullable=False)
    title = Column(String(255), nullable=False)
    message = Column(Text, nullable=False)
    acknowledged = Column(Boolean, default=False, nullable=False)
    
    # Reference data (JSON as text)
    ref_json = Column(Text, nullable=True)
    
    # Relationships
    from sqlalchemy.orm import relationship
    company = relationship("Company", back_populates="alerts")
    
    def __repr__(self):
        return f"<Alert {self.type.value} ({self.severity.value})>"
