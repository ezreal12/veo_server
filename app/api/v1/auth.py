"""
Authentication API endpoints.
Routes:
  POST /api/v1/auth/register
  POST /api/v1/auth/login
  POST /api/v1/auth/refresh-token
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from uuid import UUID

from app.schemas.auth import (
    UserSignupRequest,
    UserLoginRequest,
    TokenResponse,
)
from app.services.auth import AuthService
from app.core.dependencies import get_db, get_current_user
from app.core.exceptions import (
    DuplicateEmail,
    DuplicateUsername,
    InvalidCredentials
)

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])


@router.post("/register", status_code=201)
async def register(
    req: UserSignupRequest,
    db: AsyncSession = Depends(get_db)
):
    """Register a new user"""
    try:
        service = AuthService(db)
        return await service.register(req)
    except (DuplicateEmail, DuplicateUsername) as e:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(e.detail)
        )


@router.post("/login", response_model=TokenResponse)
async def login(
    req: UserLoginRequest,
    db: AsyncSession = Depends(get_db)
):
    """Login user and return JWT token"""
    try:
        service = AuthService(db)
        return await service.login(req)
    except InvalidCredentials as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(e.detail)
        )


@router.post("/refresh-token", response_model=TokenResponse)
async def refresh_token(
    user_id: UUID = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Refresh JWT token"""
    service = AuthService(db)
    return await service.refresh_token(user_id)
