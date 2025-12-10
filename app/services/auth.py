"""
Authentication Service

사용자 인증 관련 비즈니스 로직:
- 회원가입 (이메일/username 중복 검사)
- 로그인 (비밀번호 검증, JWT 토큰 생성)
- 토큰 검증
"""

from uuid import UUID
from datetime import datetime, timedelta
from typing import Dict, Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from jose import JWTError, jwt

from app.models import User, UserCredentials, Credit
from app.schemas.auth import UserSignupRequest, UserLoginRequest, TokenResponse
from app.schemas.user import UserResponse
from app.core.exceptions import DuplicateEmail, DuplicateUsername, InvalidCredentials
from app.core.security import hash_password, verify_password
from app.core.config import settings


class AuthService:
    """사용자 인증 관련 비즈니스 로직"""

    def __init__(self, db: AsyncSession):
        """
        Args:
            db: 비동기 데이터베이스 세션
        """
        self.db = db

    async def register(self, req: UserSignupRequest) -> UserResponse:
        """
        사용자 회원가입

        Args:
            req: 회원가입 요청

        Returns:
            생성된 사용자 정보

        Raises:
            DuplicateEmail: 이메일이 이미 존재
            DuplicateUsername: username이 이미 존재
        """
        # 1. 이메일 중복 검사
        result = await self.db.execute(
            select(User).where(User.email == req.email)
        )
        if result.scalar_one_or_none() is not None:
            raise DuplicateEmail(f"Email {req.email} already registered")

        # 2. username 중복 검사
        result = await self.db.execute(
            select(User).where(User.username == req.username)
        )
        if result.scalar_one_or_none() is not None:
            raise DuplicateUsername(f"Username {req.username} already taken")

        # 3. 비밀번호 해싱
        hashed_pw = hash_password(req.password)

        # 4. 사용자 생성 (트랜잭션 시작)
        async with self.db.begin_nested():
            user = User(
                email=req.email,
                username=req.username,
                password_hash=hashed_pw,  # User 테이블에 password_hash 포함
                first_name=req.first_name,
                last_name=req.last_name,
                role="user",
                is_email_verified=False,
                current_credits=0  # 초기 크레딧 0
            )
            self.db.add(user)
            await self.db.flush()

            # 5. UserCredentials 초기화 (2FA 및 로그인 추적용)
            user_creds = UserCredentials(
                user_id=user.id,
                failed_login_attempts=0
            )
            self.db.add(user_creds)

            # 6. 크레딧 초기화
            credit = Credit(
                user_id=user.id,
                current_balance=0,
                total_purchased=0,
                total_spent=0,
                total_refunded=0,
                reserved_credits=0
            )
            self.db.add(credit)
            await self.db.flush()

        await self.db.commit()
        await self.db.refresh(user)

        return UserResponse.model_validate(user)

    async def login(self, req: UserLoginRequest) -> TokenResponse:
        """
        사용자 로그인

        Args:
            req: 로그인 요청

        Returns:
            JWT 토큰 응답

        Raises:
            InvalidCredentials: 이메일이 없거나 비밀번호가 틀림
        """
        # 1. 사용자 조회
        result = await self.db.execute(
            select(User).where(User.email == req.email)
        )
        user = result.scalar_one_or_none()
        if user is None:
            raise InvalidCredentials("Invalid email or password")

        # 2. 비밀번호 검증 (User 테이블의 password_hash 사용)
        if not verify_password(req.password, user.password_hash):
            raise InvalidCredentials("Invalid email or password")

        # 3. JWT 토큰 생성
        access_token = self._create_jwt_token(user.id, user.role)
        expires_in = settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60  # 초 단위

        return TokenResponse(
            access_token=access_token,
            token_type="bearer",
            expires_in=expires_in,
            user_id=user.id
        )

    async def refresh_token(self, user_id: UUID) -> TokenResponse:
        """
        JWT 토큰 갱신

        Args:
            user_id: 사용자 ID

        Returns:
            새로운 JWT 토큰

        Raises:
            InvalidCredentials: 사용자가 존재하지 않음
        """
        # 1. 사용자 조회
        result = await self.db.execute(
            select(User).where(User.id == user_id)
        )
        user = result.scalar_one_or_none()
        if user is None:
            raise InvalidCredentials("User not found")

        # 2. 새 JWT 토큰 생성
        access_token = self._create_jwt_token(user.id, user.role)
        expires_in = settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60  # 초 단위

        return TokenResponse(
            access_token=access_token,
            token_type="bearer",
            expires_in=expires_in,
            user_id=user.id
        )

    async def verify_token(self, token: str) -> Dict[str, Any]:
        """
        JWT 토큰 검증

        Args:
            token: JWT 토큰

        Returns:
            토큰 페이로드

        Raises:
            InvalidCredentials: 토큰이 유효하지 않음
        """
        try:
            payload = jwt.decode(
                token,
                settings.JWT_SECRET_KEY,
                algorithms=[settings.JWT_ALGORITHM]
            )
            return payload
        except JWTError as e:
            # JWTError는 ExpiredSignatureError, InvalidTokenError 등을 포함
            error_msg = str(e).lower()
            if "expired" in error_msg or "signature has expired" in error_msg:
                raise InvalidCredentials("Token has expired")
            else:
                raise InvalidCredentials("Invalid token")

    def _create_jwt_token(self, user_id: UUID, role: str = "user") -> str:
        """
        JWT 토큰 생성 (내부 메서드)

        Args:
            user_id: 사용자 ID
            role: 사용자 역할

        Returns:
            인코딩된 JWT 토큰
        """
        now = datetime.utcnow()
        expires = now + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)

        payload = {
            "user_id": str(user_id),
            "role": role,
            "exp": expires,
            "iat": now,
            "iss": "veo-server",
            "type": "access"
        }

        return jwt.encode(
            payload,
            settings.JWT_SECRET_KEY,
            algorithm=settings.JWT_ALGORITHM
        )
