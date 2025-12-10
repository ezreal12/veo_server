"""
VEO Server - FastAPI Dependencies

인증, 권한 검증 등의 FastAPI Depends 함수들
"""

from typing import Optional
from uuid import UUID

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import verify_token
from app.core.exceptions import (
    Unauthorized,
    TokenExpired,
    InsufficientPermissions,
    UserNotFound,
)


security = HTTPBearer()


async def get_current_user(
    credentials: dict = Depends(security),
    db: AsyncSession = Depends(get_db),
) -> UUID:
    """
    Get current authenticated user ID from JWT token.

    Args:
        credentials: HTTP Bearer token credentials
        db: Database session

    Returns:
        User ID (UUID)

    Raises:
        HTTPException 401: If token is invalid or expired
    """
    if not credentials or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing authentication credentials",
        )

    token = credentials.credentials

    try:
        payload = verify_token(token)
        user_id = payload.get("user_id")  # Use user_id instead of sub

        if not user_id:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token: missing user_id"
            )

        return UUID(user_id)

    except TokenExpired:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has expired",
        )
    except Unauthorized as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(e),
        )
    except (ValueError, Exception):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication credentials",
        )


async def get_current_admin(
    user_id: UUID = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> UUID:
    """
    Get current user and verify they are an admin.

    Args:
        user_id: Current authenticated user ID
        db: Database session

    Returns:
        User ID (UUID)

    Raises:
        HTTPException 403: If user is not an admin
    """
    from sqlalchemy import select
    from app.models import User

    result = await db.execute(
        select(User).where(User.id == user_id)
    )
    user = result.scalar_one_or_none()

    if not user or user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required"
        )

    return user_id


async def get_optional_user(
    credentials: Optional[dict] = Depends(security),
    db: AsyncSession = Depends(get_db),
) -> Optional[dict]:
    """
    Get optional current user (auth not required).

    Args:
        credentials: HTTP Bearer token credentials (optional)
        db: Database session

    Returns:
        User data dict if authenticated, None otherwise
    """
    if not credentials or not credentials.credentials:
        return None

    try:
        payload = verify_token(credentials.credentials)
        user_id = payload.get("user_id")
        role = payload.get("role", "user")

        if not user_id:
            return None

        return {
            "user_id": user_id,
            "role": role,
            "token": credentials.credentials,
        }

    except Exception:
        return None


async def verify_user_owns_resource(
    user_id: str,
    resource_owner_id: str,
) -> bool:
    """
    Verify that a user owns a resource.

    Args:
        user_id: Current user ID
        resource_owner_id: Resource owner ID

    Returns:
        True if user owns the resource

    Raises:
        HTTPException 403: If user doesn't own the resource
    """
    if str(user_id) != str(resource_owner_id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You don't have permission to access this resource",
        )

    return True
