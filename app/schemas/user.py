"""
AI CFO - User & Invite Schemas
"""
from datetime import datetime
from uuid import UUID
from pydantic import BaseModel, EmailStr, Field


class InviteCreate(BaseModel):
    """Create invite request."""
    email: EmailStr
    role: str = Field(default="user", pattern=r"^(admin|user)$")


class InviteResponse(BaseModel):
    """Invite response schema."""
    id: UUID
    email: str
    role: str
    token: str
    expires_at: datetime
    used_at: datetime | None
    created_at: datetime
    company_id: UUID
    
    model_config = {"from_attributes": True}


class InviteListResponse(BaseModel):
    """List of invites response."""
    items: list[InviteResponse]
    total: int


class UserCreate(BaseModel):
    """Admin create user (without invite)."""
    email: EmailStr
    full_name: str = Field(..., min_length=2, max_length=255)
    password: str = Field(..., min_length=8)
    role: str = Field(default="user", pattern=r"^(admin|user)$")


class UserUpdate(BaseModel):
    """Update user request."""
    full_name: str | None = Field(None, min_length=2, max_length=255)
    is_active: bool | None = None
    role: str | None = Field(None, pattern=r"^(admin|user)$")


class UserResponse(BaseModel):
    """User response schema."""
    id: UUID
    email: str
    full_name: str | None
    role: str
    is_active: bool
    company_id: UUID | None
    created_at: datetime
    
    model_config = {"from_attributes": True}


class UserListResponse(BaseModel):
    """List of users response."""
    items: list[UserResponse]
    total: int
