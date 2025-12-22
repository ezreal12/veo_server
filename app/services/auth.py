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
from app.models.base import UserRole, UserStatus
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
        result = await self.db.execute(select(User).where(User.email == req.email))
        if result.scalar_one_or_none() is not None:
            raise DuplicateEmail(f"Email {req.email} already registered")

        # 2. username 중복 검사
        result = await self.db.execute(select(User).where(User.username == req.username))
        if result.scalar_one_or_none() is not None:
            raise DuplicateUsername(f"Username {req.username} already taken")

        # 3. 비밀번호 해싱
        hashed_pw = hash_password(req.password)

        # 4. 사용자 생성 (트랜잭션 시작)
        async with self.db.begin_nested():
            user = User(
                email=req.email,
                username=req.username,
                role=UserRole.USER,
                status=UserStatus.ACTIVE,
            )
            self.db.add(user)
            await self.db.flush()

            # 5. UserCredentials에 비밀번호 저장
            user_creds = UserCredentials(
                user_id=user.id,
                hashed_password=hashed_pw,
                failed_login_attempts=0
            )
            self.db.add(user_creds)

            # 6. 크레딧 초기화
            credit = Credit(
                user_id=user.id,
                balance=0,
                lifetime_earned=0,
                lifetime_spent=0,
            )
            self.db.add(credit)
            await self.db.flush()

        await self.db.commit()

        # 직접 UserResponse 생성 (refresh 호출 없음 - ORM 메타데이터 문제 회피)
        return UserResponse(
            id=user.id,
            email=user.email,
            username=user.username,
            created_at=user.created_at,
            updated_at=user.updated_at
        )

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
            select(User.id, User.email, User.role).where(User.email == req.email)
        )
        user_data = result.first()
        if user_data is None:
            raise InvalidCredentials("Invalid email or password")

        user_id, email, role = user_data

        # 2. 사용자 자격증명 조회 (비밀번호 저장)
        creds_result = await self.db.execute(
            select(UserCredentials.hashed_password).where(UserCredentials.user_id == user_id)
        )
        hashed_password = creds_result.scalar_one_or_none()
        if hashed_password is None:
            raise InvalidCredentials("Invalid email or password")

        # 3. 비밀번호 검증 (UserCredentials 테이블의 hashed_password 사용)
        if not verify_password(req.password, hashed_password):
            raise InvalidCredentials("Invalid email or password")

        # 4. JWT 토큰 생성
        access_token = self._create_jwt_token(user_id, role)
        expires_in = settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60  # 초 단위

        return TokenResponse(
            access_token=access_token, token_type="bearer", expires_in=expires_in, user_id=user_id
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
        result = await self.db.execute(select(User).where(User.id == user_id))
        user = result.scalar_one_or_none()
        if user is None:
            raise InvalidCredentials("User not found")

        # 2. 새 JWT 토큰 생성
        access_token = self._create_jwt_token(user.id, user.role)
        expires_in = settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60  # 초 단위

        return TokenResponse(
            access_token=access_token, token_type="bearer", expires_in=expires_in, user_id=user.id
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
                token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM]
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
            "type": "access",
        }

        return jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)
