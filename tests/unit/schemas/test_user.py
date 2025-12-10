"""
User Schemas 테스트
"""

import pytest
from datetime import datetime
from uuid import UUID
from pydantic import ValidationError
from app.schemas.user import (
    UserResponse,
    UserUpdateRequest,
    UserProfileResponse,
    UserListResponse
)


class TestUserResponse:
    """UserResponse 스키마 테스트"""

    def test_valid_user_response(self):
        """유효한 사용자 응답"""
        data = {
            "id": "550e8400-e29b-41d4-a716-446655440000",
            "email": "user@example.com",
            "username": "testuser",
            "role": "user",
            "is_email_verified": True,
            "created_at": datetime.now().isoformat()
        }
        schema = UserResponse(**data)
        assert schema.username == "testuser"
        assert schema.email == "user@example.com"
        assert schema.role == "user"
        assert schema.is_email_verified is True

    def test_required_fields(self):
        """필수 필드 검증"""
        with pytest.raises(ValidationError):
            UserResponse(email="user@example.com")

    def test_uuid_validation(self):
        """UUID 필드 검증"""
        data = {
            "id": "invalid-uuid",
            "email": "user@example.com",
            "username": "testuser",
            "role": "user",
            "is_email_verified": False,
            "created_at": datetime.now().isoformat()
        }
        with pytest.raises(ValidationError):
            UserResponse(**data)


class TestUserUpdateRequest:
    """UserUpdateRequest 스키마 테스트"""

    def test_valid_update(self):
        """유효한 사용자 업데이트"""
        data = {
            "first_name": "Updated",
            "last_name": "Name"
        }
        schema = UserUpdateRequest(**data)
        assert schema.first_name == "Updated"
        assert schema.last_name == "Name"

    def test_partial_update(self):
        """부분 업데이트 (모든 필드 선택사항)"""
        schema = UserUpdateRequest()
        assert schema.first_name is None
        assert schema.last_name is None
        assert schema.avatar_url is None

    def test_only_first_name(self):
        """first_name만 업데이트"""
        schema = UserUpdateRequest(first_name="John")
        assert schema.first_name == "John"
        assert schema.last_name is None

    def test_only_avatar_url(self):
        """avatar_url만 업데이트"""
        schema = UserUpdateRequest(avatar_url="https://example.com/avatar.jpg")
        assert schema.avatar_url == "https://example.com/avatar.jpg"
        assert schema.first_name is None


class TestUserProfileResponse:
    """UserProfileResponse 스키마 테스트"""

    def test_valid_profile(self):
        """유효한 프로필 응답"""
        data = {
            "id": "550e8400-e29b-41d4-a716-446655440000",
            "email": "user@example.com",
            "username": "testuser",
            "first_name": "Test",
            "last_name": "User",
            "avatar_url": "https://example.com/avatar.jpg",
            "current_credits": 1000,
            "role": "user",
            "created_at": datetime.now().isoformat()
        }
        schema = UserProfileResponse(**data)
        assert schema.current_credits == 1000
        assert schema.first_name == "Test"
        assert schema.last_name == "User"
        assert schema.avatar_url == "https://example.com/avatar.jpg"

    def test_optional_fields(self):
        """선택 필드 (first_name, last_name, avatar_url)"""
        data = {
            "id": "550e8400-e29b-41d4-a716-446655440000",
            "email": "user@example.com",
            "username": "testuser",
            "current_credits": 500,
            "role": "user",
            "created_at": datetime.now().isoformat()
        }
        schema = UserProfileResponse(**data)
        assert schema.first_name is None
        assert schema.last_name is None
        assert schema.avatar_url is None


class TestUserListResponse:
    """UserListResponse 스키마 테스트"""

    def test_valid_list(self):
        """유효한 사용자 목록"""
        data = {
            "id": "550e8400-e29b-41d4-a716-446655440000",
            "email": "user@example.com",
            "username": "testuser",
            "role": "user",
            "created_at": datetime.now().isoformat()
        }
        schema = UserListResponse(**data)
        assert schema.username == "testuser"
        assert schema.email == "user@example.com"
        assert schema.role == "user"

    def test_required_fields_only(self):
        """필수 필드만 포함 (간단한 목록용)"""
        data = {
            "id": "550e8400-e29b-41d4-a716-446655440000",
            "email": "admin@example.com",
            "username": "admin",
            "role": "admin",
            "created_at": datetime.now().isoformat()
        }
        schema = UserListResponse(**data)
        assert schema.username == "admin"
        assert schema.role == "admin"
