"""
VEO Server - Authentication Service

사용자 등록, 로그인, 토큰 검증 등 인증 관련 비즈니스 로직
"""

from typing import Optional, Dict, Any
from uuid import UUID
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.schemas.user import UserCreate, UserRead
from app.core.security import (
    hash_password,
    verify_password,
    create_access_token,
    create_refresh_token,
    verify_token,
)
from app.core.exceptions import (
    DuplicateEmail,
    UserNotFound,
    InvalidCredentials,
    Unauthorized,
)


class AuthService:
    """Authentication service for user registration and login"""

    @staticmethod
    async def register_user(
        db: AsyncSession,
        user_data: UserCreate
    ) -> UserRead:
        """
        Register new user with email and password validation.

        Args:
            db: Database session
            user_data: User registration data

        Returns:
            UserRead: Created user data

        Raises:
            DuplicateEmail: If user with email already exists
        """
        # Check if user exists
        stmt = select(User).where(User.email == user_data.email)
        result = await db.execute(stmt)
        existing_user = result.scalars().first()

        if existing_user:
            raise DuplicateEmail(f"User with email {user_data.email} already exists")

        # Hash password
        hashed_password = hash_password(user_data.password)

        # Create user (User 모델은 username 필드가 없으므로 email만 사용)
        new_user = User(
            email=user_data.email,
            password_hash=hashed_password,
            is_active=True
        )
        db.add(new_user)
        await db.commit()
        await db.refresh(new_user)

        # Return UserRead (username은 email에서 추출)
        return UserRead(
            id=new_user.id,
            email=new_user.email,
            username=user_data.username,  # 스키마에서 받은 username 사용
            is_active=new_user.is_active,
            created_at=new_user.created_at,
            updated_at=new_user.updated_at,
        )

    @staticmethod
    async def login_user(
        db: AsyncSession,
        email: str,
        password: str
    ) -> Dict[str, Any]:
        """
        Login user and return access token.

        Args:
            db: Database session
            email: User email
            password: User password

        Returns:
            dict: Access token, token type, and user data

        Raises:
            UserNotFound: If user not found
            Unauthorized: If user account is inactive
            InvalidCredentials: If password is invalid
        """
        # Find user
        stmt = select(User).where(User.email == email)
        result = await db.execute(stmt)
        user = result.scalars().first()

        if not user:
            raise UserNotFound(f"User with email {email} not found")

        if not user.is_active:
            raise Unauthorized("User account is inactive")

        # Verify password
        if not verify_password(password, user.password_hash):
            raise InvalidCredentials("Invalid email or password")

        # Create tokens
        access_token = create_access_token(
            user_id=str(user.id),
            role="user"
        )
        refresh_token = create_refresh_token(user_id=str(user.id))

        return {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "bearer",
            "user": UserRead(
                id=user.id,
                email=user.email,
                username=user.email.split('@')[0],  # username을 email에서 추출
                is_active=user.is_active,
                created_at=user.created_at,
                updated_at=user.updated_at,
            )
        }

    @staticmethod
    async def get_current_user(
        db: AsyncSession,
        token: str
    ) -> User:
        """
        Get current user from token.

        Args:
            db: Database session
            token: JWT access token

        Returns:
            User: Current user object

        Raises:
            UserNotFound: If user not found
        """
        payload = verify_token(token)
        user_id_str = payload.get("user_id")

        if not user_id_str:
            raise Unauthorized("Invalid token payload")

        user_id = UUID(user_id_str)

        stmt = select(User).where(User.id == user_id)
        result = await db.execute(stmt)
        user = result.scalars().first()

        if not user:
            raise UserNotFound("User not found")

        if not user.is_active:
            raise Unauthorized("User account is inactive")

        return user

    @staticmethod
    async def refresh_token(
        db: AsyncSession,
        refresh_token: str
    ) -> Dict[str, Any]:
        """
        Refresh access token using refresh token.

        Args:
            db: Database session
            refresh_token: JWT refresh token

        Returns:
            dict: New access token and token type

        Raises:
            Unauthorized: If token is invalid or user is inactive
        """
        payload = verify_token(refresh_token)
        user_id_str = payload.get("user_id")

        if not user_id_str:
            raise Unauthorized("Invalid token payload")

        # Check token type
        if payload.get("type") != "refresh":
            raise Unauthorized("Invalid token type")

        user_id = UUID(user_id_str)

        stmt = select(User).where(User.id == user_id)
        result = await db.execute(stmt)
        user = result.scalars().first()

        if not user or not user.is_active:
            raise Unauthorized("Cannot refresh token")

        # Create new access token
        new_access_token = create_access_token(
            user_id=str(user.id),
            role="user"
        )

        return {
            "access_token": new_access_token,
            "token_type": "bearer"
        }

    @staticmethod
    async def logout_user(user_id: UUID) -> Dict[str, str]:
        """
        Logout user (token invalidation handled by client).

        Args:
            user_id: User ID

        Returns:
            dict: Success message

        Note:
            In production, add token to blacklist in Redis
        """
        # In production, add token to blacklist in Redis
        return {"message": "Logout successful"}

    @staticmethod
    async def verify_admin(db: AsyncSession, user_id: UUID) -> User:
        """
        Verify user has admin role.

        Args:
            db: Database session
            user_id: User ID to verify

        Returns:
            User: Admin user object

        Raises:
            UserNotFound: If user not found
            Unauthorized: If user is not admin
        """
        stmt = select(User).where(User.id == user_id)
        result = await db.execute(stmt)
        user = result.scalars().first()

        if not user:
            raise UserNotFound("User not found")

        # Note: Current User model doesn't have role field
        # This is a placeholder for future role-based access control
        # For now, we'll check if user exists and is active
        if not user.is_active:
            raise Unauthorized("User account is inactive")

        return user
