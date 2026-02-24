"""
AI CFO - API Dependencies

Authentication, authorization, and tenant isolation dependencies.
CRITICAL: All tenant-scoped endpoints MUST use get_current_company dependency.
"""
from typing import Annotated
from uuid import UUID

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User, UserRole, Company
from app.utils.security import decode_token, TokenPayload

# HTTP Bearer token scheme
bearer_scheme = HTTPBearer()


class CurrentUser:
    """Current authenticated user with context."""
    
    def __init__(self, user: User, company_id: UUID | None, token: TokenPayload):
        self.user = user
        self.company_id = company_id
        self.token = token
    
    @property
    def id(self) -> UUID:
        return self.user.id
    
    @property
    def email(self) -> str:
        return self.user.email
    
    @property
    def role(self) -> UserRole:
        return self.user.role
    
    @property
    def is_platform_admin(self) -> bool:
        return self.user.role == UserRole.PLATFORM_ADMIN
    
    @property
    def is_admin(self) -> bool:
        return self.user.role in [UserRole.ADMIN, UserRole.PLATFORM_ADMIN]


async def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials, Depends(bearer_scheme)],
    db: Annotated[Session, Depends(get_db)]
) -> CurrentUser:
    """
    Get the current authenticated user from JWT token.
    
    Raises:
        HTTPException: If token is invalid or user not found.
    """
    token = credentials.credentials
    payload = decode_token(token)
    
    if payload is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    if payload.type != "access":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token type",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    user = db.query(User).filter(User.id == UUID(payload.sub)).first()
    
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is disabled",
        )
    
    company_id = UUID(payload.company_id) if payload.company_id else None
    return CurrentUser(user=user, company_id=company_id, token=payload)


async def get_current_company(
    current_user: Annotated[CurrentUser, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)]
) -> Company:
    """
    Get the current user's company.
    
    CRITICAL: This dependency enforces tenant isolation.
    All tenant-specific endpoints MUST use this dependency.
    
    Raises:
        HTTPException: If user has no company (platform admin accessing tenant endpoint).
    """
    if current_user.company_id is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This endpoint requires a company context",
        )
    
    company = db.query(Company).filter(Company.id == current_user.company_id).first()
    
    if company is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Company not found",
        )
    
    return company


def require_role(*roles: UserRole):
    """
    Dependency factory to require specific roles.
    
    Usage:
        @router.post("/admin-only", dependencies=[Depends(require_role(UserRole.ADMIN))])
    """
    async def role_checker(
        current_user: Annotated[CurrentUser, Depends(get_current_user)]
    ) -> CurrentUser:
        if current_user.role not in roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Requires one of roles: {[r.value for r in roles]}",
            )
        return current_user
    
    return role_checker


def require_platform_admin():
    """Dependency to require platform admin role."""
    return require_role(UserRole.PLATFORM_ADMIN)


def require_admin():
    """Dependency to require admin or platform admin role."""
    return require_role(UserRole.ADMIN, UserRole.PLATFORM_ADMIN)


# Type aliases for cleaner code
CurrentUserDep = Annotated[CurrentUser, Depends(get_current_user)]
CurrentCompanyDep = Annotated[Company, Depends(get_current_company)]
DbSession = Annotated[Session, Depends(get_db)]
