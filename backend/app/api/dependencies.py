"""API dependency injection utilities."""

from functools import wraps
from typing import Optional
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from ..core.database import get_db
from ..core.security import get_user_id_from_token
from ..models.models import User, UserRole

# HTTP Bearer token security
security = HTTPBearer()


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: AsyncSession = Depends(get_db)
) -> User:
    """Get current authenticated user from JWT token.

    Args:
        credentials: HTTP Bearer credentials with JWT token.
        db: Database session.

    Returns:
        User object if authenticated.

    Raises:
        HTTPException: If token is invalid or user not found.
    """
    token = credentials.credentials
    user_id = get_user_id_from_token(token)

    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Get user from database
    result = await db.execute(
        select(User).where(User.id == user_id)
    )
    user = result.scalar_one_or_none()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Inactive user"
        )

    return user


async def get_current_active_user(
    current_user: User = Depends(get_current_user)
) -> User:
    """Get current active user (convenience wrapper).

    Args:
        current_user: Current user from token.

    Returns:
        User object.
    """
    return current_user


async def require_superadmin(
    current_user: User = Depends(get_current_user)
) -> User:
    """
    Dependency that requires superadmin role.

    Args:
        current_user: Current authenticated user.

    Returns:
        User object if superadmin.

    Raises:
        HTTPException: If user is not superadmin.
    """
    if not current_user.is_superadmin():
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Superadmin access required"
        )
    return current_user


async def require_team_admin(
    current_user: User = Depends(get_current_user)
) -> User:
    """
    Dependency that requires admin or superadmin role.

    Args:
        current_user: Current authenticated user.

    Returns:
        User object if admin or superadmin.

    Raises:
        HTTPException: If user is not admin or superadmin.
    """
    if not current_user.is_team_admin():
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required"
        )
    return current_user
