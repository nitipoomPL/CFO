"""
AI CFO - Business Setup API
Handles business type selection and configuration for F&B businesses.
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional
from enum import Enum

from app.database import get_db
from app.models import User, Company, BusinessType
from app.api.deps import CurrentUserDep, CurrentCompanyDep, DbSession

router = APIRouter(prefix="/business", tags=["Business"])


class BusinessTypeInput(str, Enum):
    """Business type input options."""
    CAFE = "cafe"
    RESTAURANT = "restaurant"


class BusinessSetupRequest(BaseModel):
    """Request to set business type."""
    business_type: BusinessTypeInput


class BusinessProfileResponse(BaseModel):
    """Business profile response."""
    company_id: str
    company_name: str
    business_type: Optional[str]
    needs_setup: bool
    
    # F&B module availability
    modules: dict


def get_modules_for_business_type(business_type: Optional[BusinessType]) -> dict:
    """Get available modules based on business type."""
    base_modules = {
        "ledger": True,
        "import": True,
        "dashboard": True,
        "alerts": True,
        "ai_chat": True,
    }
    
    if business_type is None:
        return {
            **base_modules,
            "menu": False,
            "menu_sales": False,
            "menu_analysis": False,
            "cost_ratio": False,
            "break_even": False,
            "price_simulation": False,
            "menu_engineering": False,
            "shift_analysis": False,
            "delivery_analysis": False,
            "promo_analysis": False,
        }
    
    if business_type == BusinessType.CAFE:
        return {
            **base_modules,
            "menu": True,
            "menu_sales": True,
            "menu_analysis": True,
            "cost_ratio": True,
            "break_even": True,
            "price_simulation": True,
            "menu_engineering": False,
            "shift_analysis": False,
            "delivery_analysis": False,
            "promo_analysis": False,
        }
    
    if business_type == BusinessType.RESTAURANT:
        return {
            **base_modules,
            "menu": True,
            "menu_sales": True,
            "menu_analysis": True,
            "cost_ratio": True,
            "break_even": True,
            "price_simulation": False,
            "menu_engineering": True,
            "shift_analysis": True,
            "delivery_analysis": True,
            "promo_analysis": True,
        }
    
    return base_modules


@router.get("/profile", response_model=BusinessProfileResponse)
def get_business_profile(
    current_user: CurrentUserDep,
    company: CurrentCompanyDep,
    db: DbSession
):
    """
    Get business profile and module availability.
    Used by frontend to determine routing and UI.
    """
    
    return BusinessProfileResponse(
        company_id=str(company.id),
        company_name=company.name,
        business_type=company.business_type.value if company.business_type else None,
        needs_setup=company.business_type is None,
        modules=get_modules_for_business_type(company.business_type)
    )


@router.post("/setup", response_model=BusinessProfileResponse)
def setup_business_type(
    request: BusinessSetupRequest,
    current_user: CurrentUserDep,
    company: CurrentCompanyDep,
    db: DbSession
):
    """
    Set business type for the company.
    This should be called after first login or when changing business type.
    """
    
    # Map input to model enum
    if request.business_type == BusinessTypeInput.CAFE:
        company.business_type = BusinessType.CAFE
    elif request.business_type == BusinessTypeInput.RESTAURANT:
        company.business_type = BusinessType.RESTAURANT
    
    db.commit()
    db.refresh(company)
    
    return BusinessProfileResponse(
        company_id=str(company.id),
        company_name=company.name,
        business_type=company.business_type.value if company.business_type else None,
        needs_setup=False,
        modules=get_modules_for_business_type(company.business_type)
    )
