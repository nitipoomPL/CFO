"""
AI CFO - Category API Routes

Endpoints:
- GET /categories
- POST /categories
- PUT /categories/{id}
"""
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import CurrentUserDep, CurrentCompanyDep, DbSession
from app.models import Category
from app.schemas.transaction import (
    CategoryCreate,
    CategoryUpdate,
    CategoryResponse,
    CategoryListResponse,
)

router = APIRouter(prefix="/categories", tags=["Categories"])


@router.get("", response_model=CategoryListResponse)
async def list_categories(
    current_user: CurrentUserDep,
    company: CurrentCompanyDep,
    db: DbSession,
    include_inactive: bool = False,
):
    """
    List all categories for the company.
    """
    query = db.query(Category).filter(Category.company_id == company.id)
    
    if not include_inactive:
        query = query.filter(Category.is_active == True)
    
    categories = query.order_by(Category.name).all()
    
    return CategoryListResponse(
        items=[CategoryResponse.model_validate(c) for c in categories],
        total=len(categories),
    )


@router.post("", response_model=CategoryResponse, status_code=status.HTTP_201_CREATED)
async def create_category(
    request: CategoryCreate,
    current_user: CurrentUserDep,
    company: CurrentCompanyDep,
    db: DbSession,
):
    """
    Create a new category.
    """
    # Check for duplicate name
    existing = db.query(Category).filter(
        Category.company_id == company.id,
        Category.name == request.name,
    ).first()
    
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Category with this name already exists",
        )
    
    category = Category(
        company_id=company.id,
        name=request.name,
        type=request.type,
        color=request.color,
        icon=request.icon,
    )
    
    db.add(category)
    db.commit()
    db.refresh(category)
    
    return CategoryResponse.model_validate(category)


@router.put("/{category_id}", response_model=CategoryResponse)
async def update_category(
    category_id: UUID,
    request: CategoryUpdate,
    current_user: CurrentUserDep,
    company: CurrentCompanyDep,
    db: DbSession,
):
    """
    Update a category.
    """
    category = db.query(Category).filter(
        Category.id == category_id,
        Category.company_id == company.id,
    ).first()
    
    if not category:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Category not found",
        )
    
    if request.name is not None:
        # Check for duplicate name
        existing = db.query(Category).filter(
            Category.company_id == company.id,
            Category.name == request.name,
            Category.id != category_id,
        ).first()
        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Category with this name already exists",
            )
        category.name = request.name
    
    if request.type is not None:
        category.type = request.type
    if request.color is not None:
        category.color = request.color
    if request.icon is not None:
        category.icon = request.icon
    if request.is_active is not None:
        category.is_active = request.is_active
    
    db.commit()
    db.refresh(category)
    
    return CategoryResponse.model_validate(category)
