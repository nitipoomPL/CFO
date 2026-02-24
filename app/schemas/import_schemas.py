"""
AI CFO - Import Schemas (Flexible)

Only Date + Amount are truly required.
Type defaults to income if not mapped (common for POS data).
All other fields are dynamically detected from the uploaded file.
"""
from datetime import datetime
from uuid import UUID
from pydantic import BaseModel, Field
from typing import Any


class ColumnMapping(BaseModel):
    """
    Flexible column mapping for import.
    
    Required: occurred_at, amount
    Optional: everything else — system auto-detects and handles defaults.
    """
    # Required fields
    occurred_at: str = Field(..., description="Source column for date")
    amount: str = Field(..., description="Source column for amount")
    
    # Semi-required — defaults to "income" if not mapped
    type: str | None = Field(None, description="Source column for type (income/expense). If not mapped, defaults to income.")
    
    # Standard optional fields
    category: str | None = Field(None, description="Source column for category name")
    channel: str | None = Field(None, description="Source column for channel")
    note: str | None = Field(None, description="Source column for note")
    product_name: str | None = Field(None, description="Source column for product name")
    
    # POS-specific field mappings
    receipt_no: str | None = Field(None, description="Source column for receipt number")
    external_txn_id: str | None = Field(None, description="Source column for external transaction ID")
    qty: str | None = Field(None, description="Source column for quantity")
    unit_price: str | None = Field(None, description="Source column for unit price")
    discount: str | None = Field(None, description="Source column for discount amount")
    cogs: str | None = Field(None, description="Source column for cost of goods sold")
    gross_profit: str | None = Field(None, description="Source column for gross profit")
    payment_method: str | None = Field(None, description="Source column for payment method")
    order_type: str | None = Field(None, description="Source column for order type")
    cashier: str | None = Field(None, description="Source column for cashier name")
    table_no: str | None = Field(None, description="Source column for table number")
    
    # Custom field mappings: {custom_field_key: source_column_name}
    custom_field_mapping: dict[str, str] | None = Field(None, description="Mapping of custom field keys to source columns")


class ImportValidateRequest(BaseModel):
    """Validate import request."""
    file_id: str  # Temp file ID from upload
    column_mapping: ColumnMapping


class ImportValidateResponse(BaseModel):
    """Validate import response with preview."""
    file_id: str
    total_rows: int
    valid_rows: int
    error_rows: int
    duplicate_rows: int
    unmapped_columns: list[str] = []
    preview: list[dict[str, Any]]
    errors: list[dict[str, Any]]



class ImportExecuteRequest(BaseModel):
    """Execute import request."""
    file_id: str
    column_mapping: ColumnMapping


class ImportExecuteResponse(BaseModel):
    """Execute import response."""
    import_id: UUID
    status: str
    message: str


class ImportLogResponse(BaseModel):
    """Import log response."""
    id: UUID
    filename: str
    status: str
    total_rows: int
    success_rows: int
    error_rows: int
    duplicate_rows: int
    created_at: datetime
    
    model_config = {"from_attributes": True}


class ImportLogListResponse(BaseModel):
    """List of import logs response."""
    items: list[ImportLogResponse]
    total: int


class ImportErrorResponse(BaseModel):
    """Import error response."""
    row_number: int
    error_message: str
    row_data: str | None = None
    
    model_config = {"from_attributes": True}


class ImportDetailResponse(BaseModel):
    """Import detail with errors."""
    import_log: ImportLogResponse
    errors: list[ImportErrorResponse]
