"""
Tests for AuthService

사용자 등록, 로그인, 토큰 검증 등 인증 서비스 테스트
"""

import pytest
from uuid import uuid4
from sqlalchemy.ext.asyncio import AsyncSession

from app.services.auth import AuthService
from app.schemas.user import UserCreate
from app.core.exceptions import (
    DuplicateEmail,
    InvalidCredentials,
    UserNotFound,
    Unauthorized,
)


# Helper function to reference db_session consistently
# All tests use db_session fixture from conftest.py


@pytest.mark.asyncio
async def test_register_user_success(db_session: AsyncSession):
    """Test successful user registration"""
    user_data = UserCreate(
        email="newuser@example.com",
        password="SecurePassword123!",
        username="newuser"
    )

    result = await AuthService.register_user(db_session, user_data)

    assert result.email == "newuser@example.com"
    assert result.username == "newuser"
    assert result.id is not None
    assert result.is_active is True


@pytest.mark.asyncio
async def test_register_user_duplicate_email(db_session: AsyncSession):
    """Test duplicate email registration"""
    user_data = UserCreate(
        email="duplicate@example.com",
        password="SecurePassword123!",
        username="user1"
    )

    # Register first user
    await AuthService.register_user(db_session, user_data)

    # Try to register with same email
    with pytest.raises(DuplicateEmail):
        await AuthService.register_user(db_session, user_data)


@pytest.mark.asyncio
async def test_login_user_success(db_session: AsyncSession):
    """Test successful user login"""
    # Register user first
    user_data = UserCreate(
        email="login@example.com",
        password="SecurePassword123!",
        username="loginuser"
    )
    await AuthService.register_user(db_session, user_data)

    # Login
    result = await AuthService.login_user(
        db_session,
        "login@example.com",
        "SecurePassword123!"
    )

    assert "access_token" in result
    assert "refresh_token" in result
    assert result["token_type"] == "bearer"
    assert result["user"].email == "login@example.com"


@pytest.mark.asyncio
async def test_login_user_invalid_password(db_session: AsyncSession):
    """Test login with invalid password"""
    user_data = UserCreate(
        email="test@example.com",
        password="SecurePassword123!",
        username="testuser"
    )
    await AuthService.register_user(db_session, user_data)

    with pytest.raises(InvalidCredentials):
        await AuthService.login_user(db_session, "test@example.com", "WrongPassword123!")


@pytest.mark.asyncio
async def test_login_user_not_found(db_session: AsyncSession):
    """Test login with non-existent user"""
    with pytest.raises(UserNotFound):
        await AuthService.login_user(db_session, "nonexistent@example.com", "password")


@pytest.mark.asyncio
async def test_get_current_user_success(db_session: AsyncSession):
    """Test get current user from token"""
    # Register and login user
    user_data = UserCreate(
        email="currentuser@example.com",
        password="SecurePassword123!",
        username="currentuser"
    )
    await AuthService.register_user(db_session, user_data)

    login_result = await AuthService.login_user(
        db_session,
        "currentuser@example.com",
        "SecurePassword123!"
    )

    # Get current user
    user = await AuthService.get_current_user(db_session, login_result["access_token"])

    assert user.email == "currentuser@example.com"
    assert user.is_active is True


@pytest.mark.asyncio
async def test_refresh_token_success(db_session: AsyncSession):
    """Test token refresh"""
    user_data = UserCreate(
        email="refresh@example.com",
        password="SecurePassword123!",
        username="refreshuser"
    )
    await AuthService.register_user(db_session, user_data)

    login_result = await AuthService.login_user(
        db_session,
        "refresh@example.com",
        "SecurePassword123!"
    )

    # Refresh token
    refresh_result = await AuthService.refresh_token(
        db_session,
        login_result["refresh_token"]
    )

    assert "access_token" in refresh_result
    assert refresh_result["token_type"] == "bearer"


@pytest.mark.asyncio
async def test_refresh_token_with_access_token_fails(db_session: AsyncSession):
    """Test that refresh fails with access token"""
    user_data = UserCreate(
        email="tokentype@example.com",
        password="SecurePassword123!",
        username="tokentypeuser"
    )
    await AuthService.register_user(db_session, user_data)

    login_result = await AuthService.login_user(
        db_session,
        "tokentype@example.com",
        "SecurePassword123!"
    )

    # Try to refresh with access token (should fail)
    with pytest.raises(Unauthorized):
        await AuthService.refresh_token(db_session, login_result["access_token"])


@pytest.mark.asyncio
async def test_logout_user_success(db_session: AsyncSession):
    """Test user logout"""
    result = await AuthService.logout_user(uuid4())

    assert result["message"] == "Logout successful"
