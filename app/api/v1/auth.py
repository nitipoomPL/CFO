"""
AI CFO - Authentication API Routes

Endpoints:
- POST /auth/login
- POST /auth/register (via invite)
- POST /auth/refresh
- POST /auth/forgot-password
- POST /auth/reset-password
- POST /auth/change-password
- GET /auth/me
"""
from datetime import datetime, timezone, timedelta
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.api.deps import CurrentUserDep, DbSession
from app.models import User, UserRole, Invite, PasswordResetToken
from app.schemas.auth import (
    LoginRequest,
    TokenResponse,
    RefreshTokenRequest,
    RegisterRequest,
    ForgotPasswordRequest,
    ResetPasswordRequest,
    ChangePasswordRequest,
    UserResponse,
    MessageResponse,
)
from app.utils.security import (
    verify_password,
    get_password_hash,
    create_access_token,
    create_refresh_token,
    decode_token,
)
from app.config import get_settings

router = APIRouter(prefix="/auth", tags=["Authentication"])
settings = get_settings()


@router.post("/login", response_model=TokenResponse)
async def login(request: LoginRequest, db: DbSession):
    """
    Authenticate user and return JWT tokens.
    """
    user = db.query(User).filter(User.email == request.email).first()
    
    if not user or not verify_password(request.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
        )
    
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is disabled",
        )
    
    # Auto-create default company if user doesn't have one
    if user.company_id is None:
        from app.models import Company
        
        # Check if user already has a company (edge case)
        existing_company = db.query(Company).filter(
            Company.name == f"{user.full_name or user.email}'s Company"
        ).first()
        
        if existing_company:
            user.company_id = existing_company.id
        else:
            # Create new default company
            new_company = Company(
                name=f"{user.full_name or user.email}'s Company",
                is_active=True,
            )
            db.add(new_company)
            db.flush()  # Get the ID
            user.company_id = new_company.id
        
        db.commit()
        db.refresh(user)
    
    access_token = create_access_token(
        user_id=user.id,
        company_id=user.company_id,
        role=user.role.value,
    )
    refresh_token = create_refresh_token(
        user_id=user.id,
        company_id=user.company_id,
        role=user.role.value,
    )
    
    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        expires_in=settings.access_token_expire_minutes * 60,
    )



@router.post("/register", response_model=UserResponse)
async def register(request: RegisterRequest, db: DbSession):
    """
    Register a new user via invite token.
    No public registration - invite required.
    """
    invite = db.query(Invite).filter(Invite.token == request.token).first()
    
    if not invite:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Invalid invite token",
        )
    
    if not invite.is_valid:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invite token is expired or already used",
        )
    
    # Check if email already exists
    existing_user = db.query(User).filter(User.email == invite.email).first()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered",
        )
    
    # Create user
    user = User(
        email=invite.email,
        password_hash=get_password_hash(request.password),
        full_name=request.full_name,
        role=invite.role,
        company_id=invite.company_id,
        is_active=True,
    )
    
    # Mark invite as used
    invite.used_at = datetime.now(timezone.utc)
    
    db.add(user)
    db.commit()
    db.refresh(user)
    
    return UserResponse.model_validate(user)


@router.post("/refresh", response_model=TokenResponse)
async def refresh_token(request: RefreshTokenRequest, db: DbSession):
    """
    Refresh access token using refresh token.
    """
    payload = decode_token(request.refresh_token)
    
    if not payload or payload.type != "refresh":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token",
        )
    
    user = db.query(User).filter(User.id == UUID(payload.sub)).first()
    
    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found or disabled",
        )
    
    access_token = create_access_token(
        user_id=user.id,
        company_id=user.company_id,
        role=user.role.value,
    )
    refresh_token = create_refresh_token(
        user_id=user.id,
        company_id=user.company_id,
        role=user.role.value,
    )
    
    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        expires_in=settings.access_token_expire_minutes * 60,
    )


@router.post("/forgot-password", response_model=MessageResponse)
async def forgot_password(request: ForgotPasswordRequest, db: DbSession):
    """
    Request password reset token.
    NOTE: Email sending is stubbed - just creates token.
    """
    user = db.query(User).filter(User.email == request.email).first()
    
    # Always return success to prevent email enumeration
    if not user:
        return MessageResponse(message="If the email exists, a reset link has been sent")
    
    # Create reset token
    reset_token = PasswordResetToken(
        user_id=user.id,
        expires_at=datetime.now(timezone.utc) + timedelta(hours=settings.password_reset_expire_hours),
    )
    
    db.add(reset_token)
    db.commit()
    
    # TODO: Send email with reset token
    # For now, log it (in real app, integrate with email service)
    print(f"Password reset token for {user.email}: {reset_token.token}")
    
    return MessageResponse(message="If the email exists, a reset link has been sent")


@router.post("/reset-password", response_model=MessageResponse)
async def reset_password(request: ResetPasswordRequest, db: DbSession):
    """
    Reset password using token.
    """
    reset_token = db.query(PasswordResetToken).filter(
        PasswordResetToken.token == request.token
    ).first()
    
    if not reset_token or not reset_token.is_valid:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired reset token",
        )
    
    user = db.query(User).filter(User.id == reset_token.user_id).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )
    
    # Update password
    user.password_hash = get_password_hash(request.new_password)
    reset_token.used_at = datetime.now(timezone.utc)
    
    db.commit()
    
    return MessageResponse(message="Password reset successfully")


@router.post("/change-password", response_model=MessageResponse)
async def change_password(
    request: ChangePasswordRequest,
    current_user: CurrentUserDep,
    db: DbSession
):
    """
    Change password for authenticated user.
    """
    if not verify_password(request.current_password, current_user.user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect",
        )
    
    current_user.user.password_hash = get_password_hash(request.new_password)
    db.commit()
    
    return MessageResponse(message="Password changed successfully")


@router.get("/me", response_model=UserResponse)
async def get_current_user_info(current_user: CurrentUserDep):
    """
    Get current authenticated user info.
    """
    return UserResponse.model_validate(current_user.user)
