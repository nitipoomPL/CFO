"""
AI CFO - Transaction API Routes

Endpoints:
- GET /transactions
- POST /transactions
- POST /transactions/bulk-delete
- GET /transactions/{id}
- PUT /transactions/{id}
- DELETE /transactions/{id}
"""
from datetime import datetime
from decimal import Decimal
from typing import List
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api.deps import CurrentUserDep, CurrentCompanyDep, DbSession
from app.models import Transaction, TransactionType, TransactionSource, Category, TransactionCustomField, FieldType
from app.schemas.transaction import (
    TransactionCreate,
    TransactionUpdate,
    TransactionResponse,
    TransactionListResponse,
)

router = APIRouter(prefix="/transactions", tags=["Transactions"])


def validate_custom_data(db, company_id, custom_data: dict | None) -> dict:
    """Validate custom_data against defined custom fields for the company."""
    if not custom_data:
        return {}
    
    # Fetch field definitions for this company
    fields = db.query(TransactionCustomField).filter(
        TransactionCustomField.company_id == company_id
    ).all()
    field_map = {f.key: f for f in fields}
    
    validated = {}
    errors = []
    
    # Check that all provided keys are valid
    for key, value in custom_data.items():
        if key not in field_map:
            errors.append(f"Unknown custom field: {key}")
            continue
        
        field = field_map[key]
        
        # Type validation
        if value is not None:
            if field.field_type == FieldType.NUMBER:
                try:
                    validated[key] = float(value) if value != '' else None
                except (ValueError, TypeError):
                    errors.append(f"Field '{key}' must be a number")
                    continue
            elif field.field_type == FieldType.BOOLEAN:
                if isinstance(value, bool):
                    validated[key] = value
                elif isinstance(value, str):
                    validated[key] = value.lower() in ('true', '1', 'yes')
                else:
                    validated[key] = bool(value)
            elif field.field_type == FieldType.SELECT:
                if field.options and value not in field.options:
                    errors.append(f"Field '{key}' must be one of: {', '.join(field.options)}")
                    continue
                validated[key] = value
            else:
                # Text or date - normalize strings
                validated[key] = ' '.join(str(value).strip().split()) if value else None
        else:
            validated[key] = None
    
    # Check required fields
    for field in fields:
        if field.is_required and (field.key not in custom_data or custom_data.get(field.key) in (None, '')):
            errors.append(f"Required field '{field.key}' is missing")
    
    if errors:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Custom field validation failed: " + "; ".join(errors)
        )
    
    return validated


def transaction_to_response(tx: Transaction) -> TransactionResponse:
    """Convert transaction model to response with category name."""
    return TransactionResponse(
        id=tx.id,
        company_id=tx.company_id,
        occurred_at=tx.occurred_at,
        type=tx.type.value,
        amount=tx.amount,
        category_id=tx.category_id,
        category_name=tx.category.name if tx.category else None,
        channel=tx.channel,
        note=tx.note,
        product_name=tx.product_name,
        custom_data=tx.custom_data,
        source=tx.source.value,
        created_by=tx.created_by,
        created_at=tx.created_at,
    )


@router.get("", response_model=TransactionListResponse)
async def list_transactions(
    current_user: CurrentUserDep,
    company: CurrentCompanyDep,
    db: DbSession,
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=10000),
    type: str | None = None,
    category_id: UUID | None = None,
    channel: str | None = None,
    date_from: datetime | None = None,
    date_to: datetime | None = None,
    min_amount: Decimal | None = None,
    max_amount: Decimal | None = None,
):
    """
    List transactions with filters.
    Automatically filtered by current company (tenant isolation).
    """
    query = db.query(Transaction).filter(Transaction.company_id == company.id)
    
    # Apply filters
    if type:
        query = query.filter(Transaction.type == TransactionType(type))
    if category_id:
        query = query.filter(Transaction.category_id == category_id)
    if channel:
        query = query.filter(Transaction.channel == channel)
    if date_from:
        query = query.filter(Transaction.occurred_at >= date_from)
    if date_to:
        query = query.filter(Transaction.occurred_at <= date_to)
    if min_amount is not None:
        query = query.filter(Transaction.amount >= min_amount)
    if max_amount is not None:
        query = query.filter(Transaction.amount <= max_amount)
    
    # Order by date descending
    query = query.order_by(Transaction.occurred_at.desc())
    
    total = query.count()
    offset = (page - 1) * page_size
    transactions = query.offset(offset).limit(page_size).all()
    
    return TransactionListResponse(
        items=[transaction_to_response(tx) for tx in transactions],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.post("", response_model=TransactionResponse, status_code=status.HTTP_201_CREATED)
async def create_transaction(
    request: TransactionCreate,
    current_user: CurrentUserDep,
    company: CurrentCompanyDep,
    db: DbSession,
):
    """
    Create a new transaction (manual entry).
    """
    # Validate category if provided
    if request.category_id:
        category = db.query(Category).filter(
            Category.id == request.category_id,
            Category.company_id == company.id,
        ).first()
        if not category:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Category not found",
            )
    
    # Compute dedup hash
    dedup_hash = Transaction.compute_dedup_hash(
        company_id=str(company.id),
        occurred_at=str(request.occurred_at),
        amount=str(request.amount),
        type=request.type,
        channel=request.channel,
    )
    
    # Check for duplicate
    existing = db.query(Transaction).filter(
        Transaction.company_id == company.id,
        Transaction.dedup_hash == dedup_hash,
    ).first()
    
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Duplicate transaction detected",
        )
    
    # Normalize product_name if provided
    normalized_product_name = None
    if request.product_name:
        normalized_product_name = ' '.join(request.product_name.strip().split())
    
    # Validate and normalize custom_data
    validated_custom_data = validate_custom_data(db, company.id, request.custom_data)
    
    transaction = Transaction(
        company_id=company.id,
        occurred_at=request.occurred_at,
        type=TransactionType(request.type),
        amount=request.amount,
        category_id=request.category_id,
        channel=request.channel,
        note=request.note,
        product_name=normalized_product_name,
        custom_data=validated_custom_data if validated_custom_data else None,
        source=TransactionSource.MANUAL,
        dedup_hash=dedup_hash,
        created_by=current_user.id,
    )
    
    db.add(transaction)
    db.commit()
    db.refresh(transaction)
    
    return transaction_to_response(transaction)


@router.get("/{transaction_id}", response_model=TransactionResponse)
async def get_transaction(
    transaction_id: UUID,
    current_user: CurrentUserDep,
    company: CurrentCompanyDep,
    db: DbSession,
):
    """
    Get a single transaction by ID.
    """
    transaction = db.query(Transaction).filter(
        Transaction.id == transaction_id,
        Transaction.company_id == company.id,  # Tenant isolation
    ).first()
    
    if not transaction:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Transaction not found",
        )
    
    return transaction_to_response(transaction)


@router.put("/{transaction_id}", response_model=TransactionResponse)
async def update_transaction(
    transaction_id: UUID,
    request: TransactionUpdate,
    current_user: CurrentUserDep,
    company: CurrentCompanyDep,
    db: DbSession,
):
    """
    Update a transaction.
    """
    transaction = db.query(Transaction).filter(
        Transaction.id == transaction_id,
        Transaction.company_id == company.id,  # Tenant isolation
    ).first()
    
    if not transaction:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Transaction not found",
        )
    
    # Update fields if provided
    if request.occurred_at is not None:
        transaction.occurred_at = request.occurred_at
    if request.type is not None:
        transaction.type = TransactionType(request.type)
    if request.amount is not None:
        transaction.amount = request.amount
    if request.category_id is not None:
        # Validate category
        category = db.query(Category).filter(
            Category.id == request.category_id,
            Category.company_id == company.id,
        ).first()
        if not category:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Category not found",
            )
        transaction.category_id = request.category_id
    if request.channel is not None:
        transaction.channel = request.channel
    if request.note is not None:
        transaction.note = request.note
    if request.product_name is not None:
        # Normalize product_name
        transaction.product_name = ' '.join(request.product_name.strip().split()) if request.product_name else None
    if request.custom_data is not None:
        # Validate and update custom_data
        validated_custom_data = validate_custom_data(db, company.id, request.custom_data)
        transaction.custom_data = validated_custom_data if validated_custom_data else None
    
    # Recompute dedup hash if relevant fields changed
    transaction.dedup_hash = Transaction.compute_dedup_hash(
        company_id=str(company.id),
        occurred_at=str(transaction.occurred_at),
        amount=str(transaction.amount),
        type=transaction.type.value,
        channel=transaction.channel,
    )
    
    db.commit()
    db.refresh(transaction)
    
    return transaction_to_response(transaction)


class BulkDeleteRequest(BaseModel):
    ids: List[UUID]


@router.post("/bulk-delete")
async def bulk_delete_transactions(
    request: BulkDeleteRequest,
    current_user: CurrentUserDep,
    company: CurrentCompanyDep,
    db: DbSession,
):
    """
    Bulk delete multiple transactions by IDs.
    """
    if not request.ids:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No transaction IDs provided",
        )
    
    if len(request.ids) > 500:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot delete more than 500 transactions at once",
        )
    
    deleted = db.query(Transaction).filter(
        Transaction.id.in_(request.ids),
        Transaction.company_id == company.id,  # Tenant isolation
    ).delete(synchronize_session='fetch')
    
    db.commit()
    
    return {"deleted": deleted, "requested": len(request.ids)}


@router.delete("/{transaction_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_transaction(
    transaction_id: UUID,
    current_user: CurrentUserDep,
    company: CurrentCompanyDep,
    db: DbSession,
):
    """
    Delete a transaction.
    """
    transaction = db.query(Transaction).filter(
        Transaction.id == transaction_id,
        Transaction.company_id == company.id,  # Tenant isolation
    ).first()
    
    if not transaction:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Transaction not found",
        )
    
    db.delete(transaction)
    db.commit()
