"""
AI CFO - Company Model
"""
import enum
from sqlalchemy import Column, String, DateTime, Enum, JSON
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.models.base import Base, TimestampMixin, generate_uuid


class BusinessType(str, enum.Enum):
    """Business type for F&B routing."""
    CAFE = "cafe"
    RESTAURANT = "restaurant"


class Company(Base, TimestampMixin):
    """
    Company/Tenant model.
    Each company is a separate tenant with isolated data.
    """
    __tablename__ = "companies"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=generate_uuid)
    name = Column(String(255), nullable=False)
    slug = Column(String(100), unique=True, nullable=False, index=True)
    timezone = Column(String(50), default="Asia/Bangkok", nullable=False)
    currency = Column(String(3), default="THB", nullable=False)
    business_type = Column(Enum(BusinessType), nullable=True)  # null = legacy/not set
    
    # Company settings (customizable preferences)
    settings = Column(JSON, nullable=True, default=dict)
    # Example settings structure:
    # {
    #     "dashboard_prefs": {"enabled_sections": ["top_products"], "default_date_range": "30d"},
    # }
    
    # Relationships
    users = relationship("User", back_populates="company", cascade="all, delete-orphan")
    transactions = relationship("Transaction", back_populates="company", cascade="all, delete-orphan")
    categories = relationship("Category", back_populates="company", cascade="all, delete-orphan")
    alerts = relationship("Alert", back_populates="company", cascade="all, delete-orphan")
    import_logs = relationship("ImportLog", back_populates="company", cascade="all, delete-orphan")
    menus = relationship("Menu", back_populates="company", cascade="all, delete-orphan")
    menu_sales = relationship("MenuSale", back_populates="company", cascade="all, delete-orphan")
    custom_fields = relationship("TransactionCustomField", back_populates="company", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<Company {self.name} ({self.slug})>"


