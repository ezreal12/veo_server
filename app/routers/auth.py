from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from uuid import UUID

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.schemas.user import UserCreate, UserRead, UserUpdate
from app.services.auth import AuthService

router = APIRouter(
    prefix="/auth",
    tags=["authentication"],
    responses={
        401: {"description": "Unauthorized - invalid or missing token"},
        409: {"description": "Conflict - user already exists"}
    }
)


@router.post(
    "/register",
    response_model=dict,
    status_code=201,
    responses={409: {"description": "User already exists"}}
)
async def register(
    user_data: UserCreate,
    db: AsyncSession = Depends(get_db)
):
    """
    Register a new user

    - **email**: User email (must be unique)
    - **password**: Password (min 8 characters)
    - **username**: Username (min 3 characters)

    Returns:
    - **id**: User ID (UUID)
    - **email**: User email
    - **username**: Username
    - **created_at**: Registration timestamp
    """
    user = await AuthService.register_user(db, user_data)
    return {"data": user.model_dump()}


@router.post(
    "/login",
    response_model=dict,
    responses={401: {"description": "Invalid credentials"}}
)
async def login(
    credentials: dict,
    db: AsyncSession = Depends(get_db)
):
    """
    Login user and get tokens

    Request body:
    - **email**: User email
    - **password**: User password

    Returns:
    - **access_token**: JWT access token (15 min expiry)
    - **refresh_token**: JWT refresh token (7 day expiry)
    - **token_type**: Always "bearer"
    - **user**: User information
    """
    email = credentials.get("email")
    password = credentials.get("password")

    if not email or not password:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email and password are required"
        )

    result = await AuthService.login_user(db, email, password)
    return {"data": result}


@router.get(
    "/me",
    response_model=dict,
    dependencies=[Depends(get_current_user)]
)
async def get_me(
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get current authenticated user info

    Requires: Valid JWT access token

    Returns:
    - **id**: User ID
    - **email**: User email
    - **username**: Username
    - **is_active**: Account active status
    """
    user_id = UUID(current_user["user_id"])
    user = await AuthService.get_current_user(db, current_user["token"])

    return {
        "data": UserRead(
            id=user.id,
            email=user.email,
            username=user.email.split('@')[0],
            is_active=user.is_active,
            created_at=user.created_at,
            updated_at=user.updated_at
        ).model_dump()
    }


@router.post(
    "/refresh",
    response_model=dict,
    responses={401: {"description": "Invalid refresh token"}}
)
async def refresh_token(
    token_data: dict,
    db: AsyncSession = Depends(get_db)
):
    """
    Refresh access token using refresh token

    Request body:
    - **refresh_token**: JWT refresh token

    Returns:
    - **access_token**: New JWT access token
    - **token_type**: Always "bearer"
    """
    refresh_token = token_data.get("refresh_token")

    if not refresh_token:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Refresh token is required"
        )

    result = await AuthService.refresh_token(db, refresh_token)
    return {"data": result}


@router.post(
    "/logout",
    status_code=204
)
async def logout(
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Logout user (invalidate tokens)

    Requires: Valid JWT access token

    Note: Token invalidation is handled client-side in current implementation.
    In production, tokens should be added to a blacklist in Redis.
    """
    user_id = UUID(current_user["user_id"])
    await AuthService.logout_user(user_id)
    return None


@router.get(
    "/admin/verify",
    response_model=dict,
    dependencies=[Depends(get_current_user)],
    responses={403: {"description": "Admin access required"}}
)
async def verify_admin(
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Verify user is admin

    Requires: Valid JWT access token with admin role

    Returns:
    - **user_id**: User ID
    - **role**: User role (must be "admin")
    """
    # Check if user has admin role from token
    if current_user.get("role") != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required"
        )

    user_id = UUID(current_user["user_id"])
    await AuthService.verify_admin(db, user_id)

    return {
        "data": {
            "user_id": current_user["user_id"],
            "role": "admin"
        }
    }
