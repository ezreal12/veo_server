"""
VEO Server - FastAPI Dependencies

인증, 권한 검증 등의 FastAPI Depends 함수들
"""

from typing import Optional, Union
from uuid import UUID

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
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
    credentials: Union[HTTPAuthorizationCredentials, dict] = Depends(security),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """
    Get current authenticated user from JWT token.

    Args:
        credentials: HTTP Bearer token credentials
        db: Database session

    Returns:
        User data dict with user_id, role, email

    Raises:
        HTTPException 401: If token is invalid or expired
        HTTPException 404: If user not found in database
    """
    if not credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing authentication credentials",
        )

    # Extract token from either HTTPAuthorizationCredentials or dict
    if isinstance(credentials, dict):
        token = credentials.get("credentials", "")
    else:
        token = credentials.credentials

    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing authentication credentials",
        )

    try:
        payload = verify_token(token)
        user_id = payload.get("user_id")
        role = payload.get("role", "user")

        if not user_id:
            raise Unauthorized("Invalid token: missing user_id")

        # TODO: Fetch user from database
        # For now, return the payload as user data
        return {
            "user_id": user_id,
            "role": role,
            "token": token,
        }

    except TokenExpired:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has expired",
        )
    except Unauthorized as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(e.detail),
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication credentials",
        )


async def get_current_admin(
    current_user: dict = Depends(get_current_user),
) -> dict:
    """
    Get current user and verify they are an admin.

    Args:
        current_user: Current authenticated user

    Returns:
        User data dict (same as get_current_user)

    Raises:
        HTTPException 403: If user is not an admin
    """
    if current_user.get("role") != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required",
        )

    return current_user


async def get_optional_user(
    credentials: Optional[Union[HTTPAuthorizationCredentials, dict]] = Depends(security),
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
    if not credentials:
        return None

    # Extract token from either HTTPAuthorizationCredentials or dict
    if isinstance(credentials, dict):
        token = credentials.get("credentials", "")
    else:
        token = credentials.credentials

    if not token:
        return None

    try:
        payload = verify_token(token)
        user_id = payload.get("user_id")
        role = payload.get("role", "user")

        if not user_id:
            return None

        return {
            "user_id": user_id,
            "role": role,
            "token": token,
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


