"""Authentication API endpoints."""

from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from ..core.database import get_db
from ..core.security import (
    hash_password,
    verify_password,
    create_access_token,
    validate_password_strength,
)
from ..models.models import User, UserRole, Team
from ..schemas.schemas import UserCreate, UserLogin, UserResponse, Token
from .dependencies import get_current_user

router = APIRouter()


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register(
    user_data: UserCreate,
    db: AsyncSession = Depends(get_db)
) -> User:
    """Register a new user.

    First user becomes superadmin, subsequent users become team admins with their own team.

    Args:
        user_data: User registration data.
        db: Database session.

    Returns:
        Created user object.

    Raises:
        HTTPException: If email already exists or password is weak.
    """
    # Validate password strength
    is_valid, error_msg = validate_password_strength(user_data.password)
    if not is_valid:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=error_msg
        )

    # Check if user exists
    result = await db.execute(
        select(User).where(User.email == user_data.email)
    )
    existing_user = result.scalar_one_or_none()

    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email already registered"
        )

    # Check if this is the first user (becomes superadmin)
    user_count_result = await db.execute(select(User))
    all_users = user_count_result.scalars().all()
    is_first_user = len(all_users) == 0

    # Determine role and team
    if is_first_user:
        # First user becomes superadmin with no team
        role = UserRole.SUPERADMIN
        team = None
        team_id = None
    else:
        # Subsequent users get their own team and become admin
        role = UserRole.ADMIN
        team = Team(name=f"{user_data.name}'s Team")
        db.add(team)
        await db.flush()
        team_id = team.id

    # Create user with HASHED password
    user = User(
        email=user_data.email,
        password_hash=hash_password(user_data.password),  # HASHED with bcrypt
        name=user_data.name,
        role=role,
        team_id=team_id,
        is_active=True,
    )

    db.add(user)
    await db.commit()
    await db.refresh(user)

    return user


@router.post("/login", response_model=Token)
async def login(
    credentials: UserLogin,
    db: AsyncSession = Depends(get_db)
) -> dict:
    """Authenticate user and return JWT token.

    Args:
        credentials: User login credentials.
        db: Database session.

    Returns:
        JWT access token with user claims.

    Raises:
        HTTPException: If credentials are invalid.
    """
    # Get user
    result = await db.execute(
        select(User).where(User.email == credentials.email)
    )
    user = result.scalar_one_or_none()

    if not user or not verify_password(credentials.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is disabled"
        )

    # Update last login
    user.last_login = datetime.utcnow()
    await db.commit()

    # Create token with full user claims
    access_token = create_access_token(data={
        "sub": str(user.id),
        "email": user.email,
        "role": user.role.value,
        "team_id": str(user.team_id) if user.team_id else None,
    })

    return {"access_token": access_token, "token_type": "bearer"}


@router.get("/me", response_model=UserResponse)
async def get_current_user_info(
    current_user: User = Depends(get_current_user)
) -> User:
    """Get current user information.

    Args:
        current_user: Current authenticated user.

    Returns:
        User object.
    """
    return current_user


@router.post("/change-password", status_code=status.HTTP_200_OK)
async def change_password(
    current_password: str,
    new_password: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> dict:
    """Change user password.

    Args:
        current_password: Current password for verification.
        new_password: New password to set.
        current_user: Current authenticated user.
        db: Database session.

    Returns:
        Success message.

    Raises:
        HTTPException: If current password is incorrect or new password is weak.
    """
    # Verify current password
    if not verify_password(current_password, current_user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect"
        )

    # Validate new password strength
    is_valid, error_msg = validate_password_strength(new_password)
    if not is_valid:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=error_msg
        )

    # Update password
    current_user.password_hash = hash_password(new_password)
    current_user.password_changed_at = datetime.utcnow()

    await db.commit()

    return {"message": "Password changed successfully"}
