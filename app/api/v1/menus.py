"""
AI CFO - Menu Management API
CRUD operations for menu items and sales tracking.
"""
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select, func
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional, List
from datetime import date, datetime
from decimal import Decimal
import uuid

from app.database import get_db
from app.models import User, Menu, MenuSale
from app.api.deps import get_current_user

router = APIRouter(prefix="/menus", tags=["Menus"])


# ============ Pydantic Schemas ============

class MenuCreate(BaseModel):
    """Create a new menu item."""
    name: str
    category: Optional[str] = None
    description: Optional[str] = None
    selling_price: Decimal
    cost_per_unit: Decimal = Decimal("0")
    is_active: bool = True


class MenuUpdate(BaseModel):
    """Update menu item."""
    name: Optional[str] = None
    category: Optional[str] = None
    description: Optional[str] = None
    selling_price: Optional[Decimal] = None
    cost_per_unit: Optional[Decimal] = None
    is_active: Optional[bool] = None


class MenuResponse(BaseModel):
    """Menu item response."""
    id: str
    name: str
    category: Optional[str]
    description: Optional[str]
    selling_price: float
    cost_per_unit: float
    margin: float
    margin_percent: float
    is_active: bool
    created_at: datetime


class MenuSaleCreate(BaseModel):
    """Create menu sale record."""
    menu_id: str
    quantity: int
    date: date
    revenue: Optional[Decimal] = None
    shift: Optional[int] = None  # 1=morning, 2=afternoon, 3=evening
    channel: Optional[str] = None  # dine-in, takeaway, delivery


class MenuSaleResponse(BaseModel):
    """Menu sale response."""
    id: str
    menu_id: str
    menu_name: str
    quantity: int
    date: date
    revenue: float
    shift: Optional[int]
    channel: Optional[str]


class MenuAnalyticsResponse(BaseModel):
    """Menu analytics summary."""
    total_items: int
    active_items: int
    avg_margin_percent: float
    top_margin_items: List[dict]
    low_margin_items: List[dict]


# ============ Menu CRUD Endpoints ============

@router.get("", response_model=List[MenuResponse])
def list_menus(
    category: Optional[str] = None,
    active_only: bool = True,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """List all menu items for the company."""
    query = select(Menu).where(Menu.company_id == current_user.company_id)
    
    if category:
        query = query.where(Menu.category == category)
    if active_only:
        query = query.where(Menu.is_active == True)
    
    query = query.order_by(Menu.category, Menu.name)
    
    result = db.execute(query)
    menus = result.scalars().all()
    
    return [
        MenuResponse(
            id=str(m.id),
            name=m.name,
            category=m.category,
            description=m.description,
            selling_price=float(m.selling_price),
            cost_per_unit=float(m.cost_per_unit),
            margin=m.margin,
            margin_percent=m.margin_percent,
            is_active=m.is_active,
            created_at=m.created_at
        )
        for m in menus
    ]


@router.post("", response_model=MenuResponse, status_code=status.HTTP_201_CREATED)
def create_menu(
    menu: MenuCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Create a new menu item."""
    new_menu = Menu(
        company_id=current_user.company_id,
        name=menu.name,
        category=menu.category,
        description=menu.description,
        selling_price=menu.selling_price,
        cost_per_unit=menu.cost_per_unit,
        is_active=menu.is_active
    )
    
    db.add(new_menu)
    db.commit()
    db.refresh(new_menu)
    
    return MenuResponse(
        id=str(new_menu.id),
        name=new_menu.name,
        category=new_menu.category,
        description=new_menu.description,
        selling_price=float(new_menu.selling_price),
        cost_per_unit=float(new_menu.cost_per_unit),
        margin=new_menu.margin,
        margin_percent=new_menu.margin_percent,
        is_active=new_menu.is_active,
        created_at=new_menu.created_at
    )


@router.get("/{menu_id}", response_model=MenuResponse)
def get_menu(
    menu_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get a specific menu item."""
    result = db.execute(
        select(Menu).where(
            Menu.id == uuid.UUID(menu_id),
            Menu.company_id == current_user.company_id
        )
    )
    menu = result.scalar_one_or_none()
    
    if not menu:
        raise HTTPException(status_code=404, detail="Menu not found")
    
    return MenuResponse(
        id=str(menu.id),
        name=menu.name,
        category=menu.category,
        description=menu.description,
        selling_price=float(menu.selling_price),
        cost_per_unit=float(menu.cost_per_unit),
        margin=menu.margin,
        margin_percent=menu.margin_percent,
        is_active=menu.is_active,
        created_at=menu.created_at
    )


@router.patch("/{menu_id}", response_model=MenuResponse)
def update_menu(
    menu_id: str,
    update: MenuUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Update a menu item."""
    result = db.execute(
        select(Menu).where(
            Menu.id == uuid.UUID(menu_id),
            Menu.company_id == current_user.company_id
        )
    )
    menu = result.scalar_one_or_none()
    
    if not menu:
        raise HTTPException(status_code=404, detail="Menu not found")
    
    # Update fields
    if update.name is not None:
        menu.name = update.name
    if update.category is not None:
        menu.category = update.category
    if update.description is not None:
        menu.description = update.description
    if update.selling_price is not None:
        menu.selling_price = update.selling_price
    if update.cost_per_unit is not None:
        menu.cost_per_unit = update.cost_per_unit
    if update.is_active is not None:
        menu.is_active = update.is_active
    
    db.commit()
    db.refresh(menu)
    
    return MenuResponse(
        id=str(menu.id),
        name=menu.name,
        category=menu.category,
        description=menu.description,
        selling_price=float(menu.selling_price),
        cost_per_unit=float(menu.cost_per_unit),
        margin=menu.margin,
        margin_percent=menu.margin_percent,
        is_active=menu.is_active,
        created_at=menu.created_at
    )


@router.delete("/{menu_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_menu(
    menu_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Delete a menu item."""
    result = db.execute(
        select(Menu).where(
            Menu.id == uuid.UUID(menu_id),
            Menu.company_id == current_user.company_id
        )
    )
    menu = result.scalar_one_or_none()
    
    if not menu:
        raise HTTPException(status_code=404, detail="Menu not found")
    
    db.delete(menu)
    db.commit()


# ============ Menu Sales Endpoints ============

@router.post("/{menu_id}/sales", response_model=MenuSaleResponse, status_code=status.HTTP_201_CREATED)
def record_menu_sale(
    menu_id: str,
    sale: MenuSaleCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Record a sale for a menu item."""
    # Verify menu exists
    result = db.execute(
        select(Menu).where(
            Menu.id == uuid.UUID(menu_id),
            Menu.company_id == current_user.company_id
        )
    )
    menu = result.scalar_one_or_none()
    
    if not menu:
        raise HTTPException(status_code=404, detail="Menu not found")
    
    # Calculate revenue if not provided
    revenue = sale.revenue if sale.revenue else menu.selling_price * sale.quantity
    
    new_sale = MenuSale(
        company_id=current_user.company_id,
        menu_id=uuid.UUID(menu_id),
        quantity=sale.quantity,
        date=sale.date,
        revenue=revenue,
        shift=sale.shift,
        channel=sale.channel
    )
    
    db.add(new_sale)
    db.commit()
    db.refresh(new_sale)
    
    return MenuSaleResponse(
        id=str(new_sale.id),
        menu_id=str(new_sale.menu_id),
        menu_name=menu.name,
        quantity=new_sale.quantity,
        date=new_sale.date,
        revenue=float(new_sale.revenue),
        shift=new_sale.shift,
        channel=new_sale.channel
    )


@router.get("/analytics/summary", response_model=MenuAnalyticsResponse)
def get_menu_analytics(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get menu analytics summary."""
    # Get all menus
    result = db.execute(
        select(Menu).where(Menu.company_id == current_user.company_id)
    )
    menus = result.scalars().all()
    
    if not menus:
        return MenuAnalyticsResponse(
            total_items=0,
            active_items=0,
            avg_margin_percent=0,
            top_margin_items=[],
            low_margin_items=[]
        )
    
    active_menus = [m for m in menus if m.is_active]
    
    # Calculate average margin
    margins = [m.margin_percent for m in active_menus if m.selling_price > 0]
    avg_margin = sum(margins) / len(margins) if margins else 0
    
    # Sort by margin
    sorted_menus = sorted(active_menus, key=lambda m: m.margin_percent, reverse=True)
    
    top_margin = [
        {"name": m.name, "margin_percent": round(m.margin_percent, 1), "category": m.category}
        for m in sorted_menus[:5]
    ]
    
    low_margin = [
        {"name": m.name, "margin_percent": round(m.margin_percent, 1), "category": m.category}
        for m in sorted_menus[-5:] if m.margin_percent < 30
    ]
    
    return MenuAnalyticsResponse(
        total_items=len(menus),
        active_items=len(active_menus),
        avg_margin_percent=round(avg_margin, 1),
        top_margin_items=top_margin,
        low_margin_items=low_margin
    )
