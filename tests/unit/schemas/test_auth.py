import pytest
from pydantic import ValidationError
from app.schemas.auth import UserSignupRequest, UserLoginRequest, TokenResponse


class TestUserSignupRequest:
    def test_valid_signup_request(self):
        """모든 필드가 유효할 때"""
        data = {
            "email": "user@example.com",
            "username": "testuser",
            "password": "SecurePass123!",
            "first_name": "Test",
            "last_name": "User"
        }
        schema = UserSignupRequest(**data)
        assert schema.email == "user@example.com"
        assert schema.username == "testuser"

    def test_invalid_email(self):
        """이메일 형식 검증"""
        data = {
            "email": "invalid-email",
            "username": "testuser",
            "password": "SecurePass123!"
        }
        with pytest.raises(ValidationError):
            UserSignupRequest(**data)

    def test_password_minimum_length(self):
        """비밀번호 최소 길이 검증"""
        data = {
            "email": "user@example.com",
            "username": "testuser",
            "password": "short"
        }
        with pytest.raises(ValidationError):
            UserSignupRequest(**data)

    def test_required_fields(self):
        """필수 필드 검증"""
        with pytest.raises(ValidationError):
            UserSignupRequest(email="user@example.com")


class TestUserLoginRequest:
    def test_valid_login_request(self):
        """유효한 로그인 요청"""
        data = {
            "email": "user@example.com",
            "password": "Password123!"
        }
        schema = UserLoginRequest(**data)
        assert schema.email == "user@example.com"

    def test_invalid_email_format(self):
        """잘못된 이메일 형식"""
        data = {
            "email": "not-an-email",
            "password": "Password123!"
        }
        with pytest.raises(ValidationError):
            UserLoginRequest(**data)


class TestTokenResponse:
    def test_valid_token_response(self):
        """토큰 응답 생성"""
        data = {
            "access_token": "eyJhbGciOiJIUzI1NiIs...",
            "token_type": "bearer",
            "expires_in": 3600,
            "user_id": "550e8400-e29b-41d4-a716-446655440000"
        }
        schema = TokenResponse(**data)
        assert schema.token_type == "bearer"

    def test_token_type_enum(self):
        """token_type는 'bearer' 만 허용"""
        data = {
            "access_token": "token123",
            "token_type": "invalid",
            "expires_in": 3600,
            "user_id": "550e8400-e29b-41d4-a716-446655440000"
        }
        with pytest.raises(ValidationError):
            TokenResponse(**data)
