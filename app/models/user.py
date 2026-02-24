"""
AI CFO - User Model
"""
import enum
from sqlalchemy import Column, String, Boolean, Enum, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.models.base import Base, TimestampMixin, TenantMixin, generate_uuid


class UserRole(str, enum.Enum):
    """User roles for RBAC."""
    PLATFORM_ADMIN = "platform_admin"  # Can manage all companies
    ADMIN = "admin"  # Company admin
    USER = "user"  # Regular user


class User(Base, TimestampMixin, TenantMixin):
    """
    User model with multi-tenant support.
    Users belong to a company except platform_admin.
    """
    __tablename__ = "users"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=generate_uuid)
    email = Column(String(255), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    full_name = Column(String(255), nullable=True)
    role = Column(Enum(UserRole), default=UserRole.USER, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    
    # Override company_id to be nullable for platform_admin
    company_id = Column(
        UUID(as_uuid=True),
        ForeignKey("companies.id", ondelete="CASCADE"),
        nullable=True,  # Nullable for platform_admin
        index=True
    )
    
    # Relationships
    company = relationship("Company", back_populates="users")
    transactions = relationship("Transaction", back_populates="created_by_user")
    
    def __repr__(self):
        return f"<User {self.email} ({self.role.value})>"
    
    @property
    def is_platform_admin(self) -> bool:
        return self.role == UserRole.PLATFORM_ADMIN
