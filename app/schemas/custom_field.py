"""
AI CFO - Custom Field Schemas
"""
from uuid import UUID
from datetime import datetime
from pydantic import BaseModel, Field
from typing import Literal, Any


class CustomFieldCreate(BaseModel):
    """Create custom field request."""
    key: str = Field(..., min_length=1, max_length=100, pattern=r'^[a-z][a-z0-9_]*$')
    label: str = Field(..., min_length=1, max_length=255)
    field_type: Literal["text", "number", "date", "boolean", "select"] = "text"
    is_required: bool = False
    options: list[str] | None = None  # For select type
    show_in_form: bool = True
    show_in_table: bool = False
    order_index: int = 0


class CustomFieldUpdate(BaseModel):
    """Update custom field request."""
    label: str | None = Field(None, min_length=1, max_length=255)
    is_required: bool | None = None
    options: list[str] | None = None
    show_in_form: bool | None = None
    show_in_table: bool | None = None
    order_index: int | None = None


class CustomFieldResponse(BaseModel):
    """Custom field response schema."""
    id: UUID
    company_id: UUID
    key: str
    label: str
    field_type: str
    is_required: bool
    options: list[str] | None = None
    show_in_form: bool
    show_in_table: bool
    order_index: int
    created_at: datetime
    
    model_config = {"from_attributes": True}


class CustomFieldListResponse(BaseModel):
    """List of custom fields response."""
    items: list[CustomFieldResponse]
    total: int
