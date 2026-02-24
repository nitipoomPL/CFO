"""
AI CFO - Transaction Schemas
"""
from datetime import datetime
from decimal import Decimal
from uuid import UUID
from pydantic import BaseModel, Field
from typing import Literal, Any


class TransactionCreate(BaseModel):
    """Create transaction request."""
    occurred_at: datetime
    type: Literal["income", "expense"]
    amount: Decimal = Field(..., gt=0, decimal_places=2)
    category_id: UUID | None = None
    channel: str | None = None
    note: str | None = None
    product_name: str | None = None
    custom_data: dict[str, Any] | None = None  # Dynamic custom fields


class TransactionUpdate(BaseModel):
    """Update transaction request."""
    occurred_at: datetime | None = None
    type: Literal["income", "expense"] | None = None
    amount: Decimal | None = Field(None, gt=0, decimal_places=2)
    category_id: UUID | None = None
    channel: str | None = None
    note: str | None = None
    product_name: str | None = None
    custom_data: dict[str, Any] | None = None  # Dynamic custom fields


class TransactionResponse(BaseModel):
    """Transaction response schema."""
    id: UUID
    company_id: UUID
    occurred_at: datetime
    type: str
    amount: Decimal
    category_id: UUID | None
    category_name: str | None = None
    channel: str | None
    note: str | None
    product_name: str | None = None
    custom_data: dict[str, Any] | None = None  # Dynamic custom fields
    source: str
    created_by: UUID | None
    created_at: datetime
    
    model_config = {"from_attributes": True}


class TransactionListResponse(BaseModel):
    """List of transactions response."""
    items: list[TransactionResponse]
    total: int
    page: int
    page_size: int


class TransactionFilter(BaseModel):
    """Transaction filter parameters."""
    type: Literal["income", "expense"] | None = None
    category_id: UUID | None = None
    channel: str | None = None
    date_from: datetime | None = None
    date_to: datetime | None = None
    min_amount: Decimal | None = None
    max_amount: Decimal | None = None


class CategoryCreate(BaseModel):
    """Create category request."""
    name: str = Field(..., min_length=1, max_length=100)
    type: Literal["income", "expense", "both"] = "both"
    color: str | None = Field(None, pattern=r"^#[0-9A-Fa-f]{6}$")
    icon: str | None = None


class CategoryUpdate(BaseModel):
    """Update category request."""
    name: str | None = Field(None, min_length=1, max_length=100)
    type: Literal["income", "expense", "both"] | None = None
    color: str | None = Field(None, pattern=r"^#[0-9A-Fa-f]{6}$")
    icon: str | None = None
    is_active: bool | None = None


class CategoryResponse(BaseModel):
    """Category response schema."""
    id: UUID
    name: str
    type: str
    color: str | None
    icon: str | None
    is_active: bool
    created_at: datetime
    
    model_config = {"from_attributes": True}


class CategoryListResponse(BaseModel):
    """List of categories response."""
    items: list[CategoryResponse]
    total: int
