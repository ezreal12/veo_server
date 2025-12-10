"""
AuthService Unit Tests

9개 테스트:
- 3개: 회원가입 (유효한 사용자, 중복 이메일, 중복 username)
- 3개: 로그인 (유효한 자격증명, 존재하지 않는 이메일, 잘못된 비밀번호)
- 2개: 토큰 검증 (유효한 토큰, 유효하지 않은 토큰)
- 1개: 선택사항 필드 없이 회원가입
"""

import pytest
from datetime import datetime
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.services.auth import AuthService
from app.models import User, UserCredentials
from app.schemas.auth import UserSignupRequest, UserLoginRequest, TokenResponse
from app.schemas.user import UserResponse
from app.core.exceptions import DuplicateEmail, DuplicateUsername, InvalidCredentials


class TestAuthServiceRegister:
    """회원가입 테스트"""

    @pytest.mark.asyncio
    async def test_register_valid_user(self, db: AsyncSession):
        """유효한 사용자 회원가입"""
        service = AuthService(db)
        req = UserSignupRequest(
            email="test@example.com",
            username="testuser",
            password="SecurePass123!",
            first_name="Test",
            last_name="User"
        )

        result = await service.register(req)

        assert isinstance(result, UserResponse)
        assert result.email == "test@example.com"
        assert result.username == "testuser"
        assert result.is_email_verified == False

        # DB에 저장되었는지 확인
        db_user = await db.execute(
            select(User).where(User.email == "test@example.com")
        )
        db_user = db_user.scalar_one()
        assert db_user is not None

    @pytest.mark.asyncio
    async def test_register_duplicate_email(self, db: AsyncSession):
        """중복 이메일 회원가입 실패"""
        service = AuthService(db)

        # 첫 번째 사용자 생성
        req1 = UserSignupRequest(
            email="test@example.com",
            username="user1",
            password="Pass123!"
        )
        await service.register(req1)

        # 두 번째 사용자 (같은 이메일)
        req2 = UserSignupRequest(
            email="test@example.com",
            username="user2",
            password="Pass123!"
        )

        with pytest.raises(DuplicateEmail):
            await service.register(req2)

    @pytest.mark.asyncio
    async def test_register_duplicate_username(self, db: AsyncSession):
        """중복 username 회원가입 실패"""
        service = AuthService(db)

        req1 = UserSignupRequest(
            email="user1@example.com",
            username="testuser",
            password="Pass123!"
        )
        await service.register(req1)

        req2 = UserSignupRequest(
            email="user2@example.com",
            username="testuser",
            password="Pass123!"
        )

        with pytest.raises(DuplicateUsername):
            await service.register(req2)

    @pytest.mark.asyncio
    async def test_register_optional_fields(self, db: AsyncSession):
        """선택사항 필드 없이 회원가입"""
        service = AuthService(db)
        req = UserSignupRequest(
            email="test@example.com",
            username="testuser",
            password="SecurePass123!"
        )

        result = await service.register(req)

        assert result.email == "test@example.com"


class TestAuthServiceLogin:
    """로그인 테스트"""

    @pytest.mark.asyncio
    async def test_login_valid_credentials(self, db: AsyncSession):
        """유효한 자격증명으로 로그인"""
        service = AuthService(db)

        # 사용자 생성
        req = UserSignupRequest(
            email="test@example.com",
            username="testuser",
            password="SecurePass123!"
        )
        await service.register(req)

        # 로그인
        login_req = UserLoginRequest(
            email="test@example.com",
            password="SecurePass123!"
        )
        result = await service.login(login_req)

        assert isinstance(result, TokenResponse)
        assert result.token_type == "bearer"
        assert result.expires_in > 0
        assert len(result.access_token) > 0

    @pytest.mark.asyncio
    async def test_login_invalid_email(self, db: AsyncSession):
        """존재하지 않는 이메일로 로그인"""
        service = AuthService(db)

        login_req = UserLoginRequest(
            email="nonexistent@example.com",
            password="Pass123!"
        )

        with pytest.raises(InvalidCredentials):
            await service.login(login_req)

    @pytest.mark.asyncio
    async def test_login_wrong_password(self, db: AsyncSession):
        """잘못된 비밀번호로 로그인"""
        service = AuthService(db)

        # 사용자 생성
        req = UserSignupRequest(
            email="test@example.com",
            username="testuser",
            password="SecurePass123!"
        )
        await service.register(req)

        # 잘못된 비밀번호
        login_req = UserLoginRequest(
            email="test@example.com",
            password="WrongPassword123!"
        )

        with pytest.raises(InvalidCredentials):
            await service.login(login_req)


class TestAuthServiceTokenValidation:
    """토큰 검증 테스트"""

    @pytest.mark.asyncio
    async def test_verify_token_valid(self, db: AsyncSession):
        """유효한 토큰 검증"""
        service = AuthService(db)

        # 사용자 생성 및 토큰 획득
        req = UserSignupRequest(
            email="test@example.com",
            username="testuser",
            password="SecurePass123!"
        )
        user = await service.register(req)

        login_req = UserLoginRequest(
            email="test@example.com",
            password="SecurePass123!"
        )
        token_resp = await service.login(login_req)

        # 토큰 검증
        payload = await service.verify_token(token_resp.access_token)

        assert payload["user_id"] == str(user.id)

    @pytest.mark.asyncio
    async def test_verify_token_invalid(self, db: AsyncSession):
        """유효하지 않은 토큰 검증"""
        service = AuthService(db)

        with pytest.raises(InvalidCredentials):
            await service.verify_token("invalid.token.here")
