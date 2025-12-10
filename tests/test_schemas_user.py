"""
Tests for User-related Pydantic schemas

TDD 원칙에 따라 스키마 검증 테스트
"""

import pytest
from uuid import UUID
from pydantic import ValidationError
from app.schemas.user import (
    UserCreate, UserRead, UserUpdate,
    UserProfileCreate, UserProfileRead, UserProfileUpdate,
    RoleRead, UserRoleCreate
)


def test_user_create_valid():
    """Test valid UserCreate schema"""
    data = {
        "email": "john@example.com",
        "password": "SecurePassword123!",
        "username": "john_doe"
    }
    user = UserCreate(**data)
    assert user.email == "john@example.com"
    assert user.password == "SecurePassword123!"
    assert user.username == "john_doe"


def test_user_create_invalid_email():
    """Test invalid email validation"""
    data = {
        "email": "invalid-email",
        "password": "SecurePassword123!",
        "username": "john_doe"
    }
    with pytest.raises(ValidationError) as exc_info:
        UserCreate(**data)

    # Pydantic v2에서는 email validation 에러 확인
    assert "email" in str(exc_info.value).lower()


def test_user_create_weak_password():
    """Test weak password validation (min_length)"""
    data = {
        "email": "john@example.com",
        "password": "weak",
        "username": "john_doe"
    }
    with pytest.raises(ValidationError) as exc_info:
        UserCreate(**data)

    # min_length 검증 실패 확인
    assert "password" in str(exc_info.value).lower()


def test_user_read_includes_timestamps():
    """Test UserRead includes timestamps"""
    data = {
        "id": "550e8400-e29b-41d4-a716-446655440000",
        "email": "john@example.com",
        "username": "john_doe",
        "is_active": True,
        "created_at": "2025-12-10T10:00:00",
        "updated_at": "2025-12-10T10:00:00"
    }
    user = UserRead(**data)
    assert user.email == "john@example.com"
    assert user.created_at is not None
    assert user.updated_at is not None
    assert isinstance(user.id, UUID)


def test_user_update_partial():
    """Test UserUpdate allows partial updates"""
    data = {
        "email": "newemail@example.com"
    }
    user = UserUpdate(**data)
    assert user.email == "newemail@example.com"
    assert user.password is None
    assert user.username is None


def test_user_profile_create():
    """Test UserProfileCreate schema"""
    data = {
        "first_name": "John",
        "last_name": "Doe",
        "phone_number": "+1-555-1234",
        "company": "ACME Corp"
    }
    profile = UserProfileCreate(**data)
    assert profile.first_name == "John"
    assert profile.last_name == "Doe"
    assert profile.phone_number == "+1-555-1234"
    assert profile.company == "ACME Corp"


def test_role_read():
    """Test RoleRead schema"""
    data = {
        "id": "550e8400-e29b-41d4-a716-446655440000",
        "name": "admin",
        "permissions": ["create", "read", "update", "delete"],
        "created_at": "2025-12-10T10:00:00",
        "updated_at": "2025-12-10T10:00:00"
    }
    role = RoleRead(**data)
    assert role.name == "admin"
    assert len(role.permissions) == 4
    assert "create" in role.permissions
