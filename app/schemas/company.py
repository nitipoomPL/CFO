"""
AI CFO - Company Schemas
"""
from datetime import datetime
from uuid import UUID
from pydantic import BaseModel, Field


class CompanyCreate(BaseModel):
    """Create company request (platform admin only)."""
    name: str = Field(..., min_length=2, max_length=255)
    slug: str = Field(..., min_length=2, max_length=100, pattern=r"^[a-z0-9-]+$")
    timezone: str = "Asia/Bangkok"
    currency: str = Field(default="THB", max_length=3)


class CompanyUpdate(BaseModel):
    """Update company request."""
    name: str | None = Field(None, min_length=2, max_length=255)
    timezone: str | None = None
    currency: str | None = Field(None, max_length=3)


class CompanyResponse(BaseModel):
    """Company response schema."""
    id: UUID
    name: str
    slug: str
    timezone: str
    currency: str
    created_at: datetime
    
    model_config = {"from_attributes": True}


class CompanyListResponse(BaseModel):
    """List of companies response."""
    items: list[CompanyResponse]
    total: int
