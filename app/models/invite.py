"""
AI CFO - Invite Model
"""
import secrets
from datetime import datetime, timezone, timedelta
from sqlalchemy import Column, String, DateTime, ForeignKey, Enum
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.models.base import Base, TimestampMixin, TenantMixin, generate_uuid
from app.models.user import UserRole


def generate_invite_token():
    """Generate a secure random token for invites."""
    return secrets.token_urlsafe(32)


def default_expires_at():
    """Default expiry: 7 days from now."""
    return datetime.now(timezone.utc) + timedelta(days=7)


class Invite(Base, TimestampMixin, TenantMixin):
    """
    Invite model for user registration.
    Only invited users can register (no public registration).
    """
    __tablename__ = "invites"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=generate_uuid)
    email = Column(String(255), nullable=False, index=True)
    role = Column(Enum(UserRole), default=UserRole.USER, nullable=False)
    token = Column(String(255), unique=True, nullable=False, default=generate_invite_token)
    expires_at = Column(DateTime(timezone=True), nullable=False, default=default_expires_at)
    used_at = Column(DateTime(timezone=True), nullable=True)
    
    # Relationships
    company = relationship("Company")
    
    def __repr__(self):
        return f"<Invite {self.email} for {self.company_id}>"
    
    @property
    def is_expired(self) -> bool:
        return datetime.now(timezone.utc) > self.expires_at
    
    @property
    def is_used(self) -> bool:
        return self.used_at is not None
    
    @property
    def is_valid(self) -> bool:
        return not self.is_expired and not self.is_used


class PasswordResetToken(Base, TimestampMixin):
    """Password reset token model."""
    __tablename__ = "password_reset_tokens"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=generate_uuid)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    token = Column(String(255), unique=True, nullable=False, default=generate_invite_token)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    used_at = Column(DateTime(timezone=True), nullable=True)
    
    # Relationships
    user = relationship("User")
    
    @property
    def is_valid(self) -> bool:
        return (
            datetime.now(timezone.utc) <= self.expires_at
            and self.used_at is None
        )
