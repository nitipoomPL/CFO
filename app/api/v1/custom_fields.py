"""
AI CFO - Custom Fields API Routes

Endpoints:
- GET /custom-fields/transactions
- POST /custom-fields/transactions
- PUT /custom-fields/transactions/{id}
- DELETE /custom-fields/transactions/{id}
"""
from uuid import UUID
import re

from fastapi import APIRouter, HTTPException, status, Query
from sqlalchemy.orm import Session

from app.api.deps import CurrentUserDep, CurrentCompanyDep, DbSession
from app.models import TransactionCustomField, FieldType
from app.schemas.custom_field import (
    CustomFieldCreate,
    CustomFieldUpdate,
    CustomFieldResponse,
    CustomFieldListResponse,
)

router = APIRouter(prefix="/custom-fields", tags=["Custom Fields"])


def field_to_response(field: TransactionCustomField) -> CustomFieldResponse:
    """Convert custom field model to response."""
    return CustomFieldResponse(
        id=field.id,
        company_id=field.company_id,
        key=field.key,
        label=field.label,
        field_type=field.field_type.value,
        is_required=field.is_required,
        options=field.options,
        show_in_form=field.show_in_form,
        show_in_table=field.show_in_table,
        order_index=field.order_index,
        created_at=field.created_at,
    )


@router.get("/transactions", response_model=CustomFieldListResponse)
async def list_custom_fields(
    current_user: CurrentUserDep,
    company: CurrentCompanyDep,
    db: DbSession,
):
    """
    List all custom fields for transactions.
    Automatically filtered by current company (tenant isolation).
    """
    fields = db.query(TransactionCustomField).filter(
        TransactionCustomField.company_id == company.id
    ).order_by(TransactionCustomField.order_index).all()
    
    return CustomFieldListResponse(
        items=[field_to_response(f) for f in fields],
        total=len(fields),
    )


@router.post("/transactions", response_model=CustomFieldResponse, status_code=status.HTTP_201_CREATED)
async def create_custom_field(
    request: CustomFieldCreate,
    current_user: CurrentUserDep,
    company: CurrentCompanyDep,
    db: DbSession,
):
    """
    Create a new custom field for transactions.
    """
    # Validate key format (snake_case)
    if not re.match(r'^[a-z][a-z0-9_]*$', request.key):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Key must be snake_case (lowercase letters, numbers, underscores, starting with a letter)",
        )
    
    # Check for duplicate key
    existing = db.query(TransactionCustomField).filter(
        TransactionCustomField.company_id == company.id,
        TransactionCustomField.key == request.key,
    ).first()
    
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Custom field with key '{request.key}' already exists",
        )
    
    # Validate options for select type
    if request.field_type == "select":
        if not request.options or len(request.options) == 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Options list is required for select field type",
            )
    
    field = TransactionCustomField(
        company_id=company.id,
        key=request.key,
        label=request.label,
        field_type=FieldType(request.field_type),
        is_required=request.is_required,
        options=request.options,
        show_in_form=request.show_in_form,
        show_in_table=request.show_in_table,
        order_index=request.order_index,
    )
    
    db.add(field)
    db.commit()
    db.refresh(field)
    
    return field_to_response(field)


@router.put("/transactions/{field_id}", response_model=CustomFieldResponse)
async def update_custom_field(
    field_id: UUID,
    request: CustomFieldUpdate,
    current_user: CurrentUserDep,
    company: CurrentCompanyDep,
    db: DbSession,
):
    """
    Update a custom field.
    """
    field = db.query(TransactionCustomField).filter(
        TransactionCustomField.id == field_id,
        TransactionCustomField.company_id == company.id,  # Tenant isolation
    ).first()
    
    if not field:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Custom field not found",
        )
    
    # Update fields if provided
    if request.label is not None:
        field.label = request.label
    if request.is_required is not None:
        field.is_required = request.is_required
    if request.options is not None:
        # Validate options for select type
        if field.field_type == FieldType.SELECT and len(request.options) == 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Options list cannot be empty for select field type",
            )
        field.options = request.options
    if request.show_in_form is not None:
        field.show_in_form = request.show_in_form
    if request.show_in_table is not None:
        field.show_in_table = request.show_in_table
    if request.order_index is not None:
        field.order_index = request.order_index
    
    db.commit()
    db.refresh(field)
    
    return field_to_response(field)


@router.delete("/transactions/{field_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_custom_field(
    field_id: UUID,
    current_user: CurrentUserDep,
    company: CurrentCompanyDep,
    db: DbSession,
    force: bool = Query(False, description="Force delete even if field is in use"),
):
    """
    Delete a custom field.
    """
    field = db.query(TransactionCustomField).filter(
        TransactionCustomField.id == field_id,
        TransactionCustomField.company_id == company.id,  # Tenant isolation
    ).first()
    
    if not field:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Custom field not found",
        )
    
    # Note: We don't check for usage in transactions because custom_data is JSONB
    # and doesn't have foreign key constraints. The data remains in custom_data but
    # the field definition is removed.
    
    db.delete(field)
    db.commit()
