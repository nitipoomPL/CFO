"""
AI CFO - Admin API Routes (Platform Admin Only)

Endpoints:
- POST /admin/companies
- GET /admin/companies
- GET /admin/companies/{id}
- POST /admin/companies/{company_id}/invites
- GET /admin/invites
"""
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session

from app.api.deps import CurrentUserDep, DbSession, require_platform_admin
from app.models import Company, User, UserRole, Invite
from app.schemas.company import (
    CompanyCreate,
    CompanyResponse,
    CompanyListResponse,
)
from app.schemas.user import (
    InviteCreate,
    InviteResponse,
    InviteListResponse,
)

router = APIRouter(
    prefix="/admin",
    tags=["Admin"],
    dependencies=[Depends(require_platform_admin())]
)


@router.post("/companies", response_model=CompanyResponse, status_code=status.HTTP_201_CREATED)
async def create_company(request: CompanyCreate, db: DbSession):
    """
    Create a new company (platform admin only).
    """
    # Check if slug already exists
    existing = db.query(Company).filter(Company.slug == request.slug).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Company slug already exists",
        )
    
    company = Company(
        name=request.name,
        slug=request.slug,
        timezone=request.timezone,
        currency=request.currency,
    )
    
    db.add(company)
    db.commit()
    db.refresh(company)
    
    return CompanyResponse.model_validate(company)


@router.get("/companies", response_model=CompanyListResponse)
async def list_companies(
    db: DbSession,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
):
    """
    List all companies (platform admin only).
    """
    total = db.query(Company).count()
    companies = db.query(Company).offset(skip).limit(limit).all()
    
    return CompanyListResponse(
        items=[CompanyResponse.model_validate(c) for c in companies],
        total=total,
    )


@router.get("/companies/{company_id}", response_model=CompanyResponse)
async def get_company(company_id: UUID, db: DbSession):
    """
    Get company by ID (platform admin only).
    """
    company = db.query(Company).filter(Company.id == company_id).first()
    
    if not company:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Company not found",
        )
    
    return CompanyResponse.model_validate(company)


@router.post(
    "/companies/{company_id}/invites",
    response_model=InviteResponse,
    status_code=status.HTTP_201_CREATED
)
async def create_invite(
    company_id: UUID,
    request: InviteCreate,
    db: DbSession,
):
    """
    Create an invite for a company (platform admin only).
    """
    # Check company exists
    company = db.query(Company).filter(Company.id == company_id).first()
    if not company:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Company not found",
        )
    
    # Check if email already invited or registered
    existing_user = db.query(User).filter(User.email == request.email).first()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered",
        )
    
    existing_invite = db.query(Invite).filter(
        Invite.email == request.email,
        Invite.company_id == company_id,
        Invite.used_at.is_(None),
    ).first()
    if existing_invite:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Active invite already exists for this email",
        )
    
    # Create invite
    role = UserRole.ADMIN if request.role == "admin" else UserRole.USER
    invite = Invite(
        email=request.email,
        role=role,
        company_id=company_id,
    )
    
    db.add(invite)
    db.commit()
    db.refresh(invite)
    
    return InviteResponse.model_validate(invite)


@router.get("/invites", response_model=InviteListResponse)
async def list_all_invites(
    db: DbSession,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    company_id: UUID | None = None,
):
    """
    List all invites across companies (platform admin only).
    """
    query = db.query(Invite)
    
    if company_id:
        query = query.filter(Invite.company_id == company_id)
    
    total = query.count()
    invites = query.offset(skip).limit(limit).all()
    
    return InviteListResponse(
        items=[InviteResponse.model_validate(i) for i in invites],
        total=total,
    )
