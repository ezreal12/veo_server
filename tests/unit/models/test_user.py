"""Unit tests for User and UserCredentials models."""

import pytest
from uuid import UUID, uuid4
from datetime import datetime

from app.models.user import User, UserCredentials
from app.models.base import UserRole, UserStatus


class TestUserModel:
    """Tests for User model."""

    def test_user_creation_with_all_fields(self):
        """Test User model creation with all required fields."""
        user = User(
            email="test@example.com",
            username="testuser",
            password_hash="hashed_password_123",
            first_name="Test",
            last_name="User",
            avatar_url="https://example.com/avatar.jpg",
            role=UserRole.USER,
            status=UserStatus.ACTIVE
        )

        assert user.email == "test@example.com"
        assert user.username == "testuser"
        assert user.password_hash == "hashed_password_123"
        assert user.first_name == "Test"
        assert user.last_name == "User"
        assert user.avatar_url == "https://example.com/avatar.jpg"
        assert user.role == UserRole.USER
        assert user.status == UserStatus.ACTIVE

    def test_user_creation_with_minimal_fields(self):
        """Test User model creation with only required fields."""
        user = User(
            email="minimal@example.com",
            username="minimaluser",
            password_hash="hashed_password"
        )

        assert user.email == "minimal@example.com"
        assert user.username == "minimaluser"
        assert user.password_hash == "hashed_password"
        # Check defaults (these are applied at DB level, so may be None until saved)
        # In Python-only test, defaults may not be applied yet
        assert user.role is None or user.role == UserRole.USER
        assert user.status is None or user.status == UserStatus.ACTIVE
        assert user.is_email_verified is None or user.is_email_verified is False
        assert user.current_credits is None or user.current_credits == 0
        assert user.first_name is None
        assert user.last_name is None
        assert user.avatar_url is None
        assert user.last_login_at is None

    def test_user_default_values(self):
        """Test User model default values."""
        user = User(
            email="defaults@example.com",
            username="defaultsuser",
            password_hash="password_hash"
        )

        # Default values are defined in the model, but applied at DB level
        # Role should default to USER (or None until DB save)
        assert user.role is None or user.role == UserRole.USER
        # Status should default to ACTIVE (or None until DB save)
        assert user.status is None or user.status == UserStatus.ACTIVE
        # Email verification should default to False (or None until DB save)
        assert user.is_email_verified is None or user.is_email_verified is False
        # Credits should default to 0 (or None until DB save)
        assert user.current_credits is None or user.current_credits == 0

    def test_user_role_enum(self):
        """Test User role enumeration values."""
        user_regular = User(
            email="user@example.com",
            username="regularuser",
            password_hash="hash",
            role=UserRole.USER
        )
        assert user_regular.role == UserRole.USER

        user_premium = User(
            email="premium@example.com",
            username="premiumuser",
            password_hash="hash",
            role=UserRole.PREMIUM
        )
        assert user_premium.role == UserRole.PREMIUM

        user_admin = User(
            email="admin@example.com",
            username="adminuser",
            password_hash="hash",
            role=UserRole.ADMIN
        )
        assert user_admin.role == UserRole.ADMIN

    def test_user_status_enum(self):
        """Test User status enumeration values."""
        user_active = User(
            email="active@example.com",
            username="activeuser",
            password_hash="hash",
            status=UserStatus.ACTIVE
        )
        assert user_active.status == UserStatus.ACTIVE

        user_inactive = User(
            email="inactive@example.com",
            username="inactiveuser",
            password_hash="hash",
            status=UserStatus.INACTIVE
        )
        assert user_inactive.status == UserStatus.INACTIVE

        user_suspended = User(
            email="suspended@example.com",
            username="suspendeduser",
            password_hash="hash",
            status=UserStatus.SUSPENDED
        )
        assert user_suspended.status == UserStatus.SUSPENDED

        user_deleted = User(
            email="deleted@example.com",
            username="deleteduser",
            password_hash="hash",
            status=UserStatus.DELETED
        )
        assert user_deleted.status == UserStatus.DELETED

    def test_user_email_validation(self):
        """Test User email field properties."""
        user = User(
            email="valid@example.com",
            username="validuser",
            password_hash="hash"
        )
        assert user.email == "valid@example.com"
        assert len(user.email) <= 254  # Max length check

    def test_user_username_validation(self):
        """Test User username field properties."""
        user = User(
            email="user@example.com",
            username="validusername",
            password_hash="hash"
        )
        assert user.username == "validusername"
        assert len(user.username) <= 32  # Max length check

    def test_user_has_id_field(self):
        """Test that User inherits id from BaseModel."""
        user = User(
            email="id@example.com",
            username="iduser",
            password_hash="hash"
        )
        # ID should be None until saved to DB
        # But the field should exist
        assert hasattr(user, "id")

    def test_user_has_timestamps(self):
        """Test that User inherits timestamp fields from BaseModel."""
        user = User(
            email="timestamp@example.com",
            username="timestampuser",
            password_hash="hash"
        )
        assert hasattr(user, "created_at")
        assert hasattr(user, "updated_at")


class TestUserCredentialsModel:
    """Tests for UserCredentials model."""

    def test_user_credentials_creation(self):
        """Test UserCredentials model creation."""
        user_id = uuid4()
        creds = UserCredentials(user_id=user_id)

        assert creds.user_id == user_id
        assert isinstance(creds.user_id, UUID)

    def test_user_credentials_default_values(self):
        """Test UserCredentials model default values."""
        user_id = uuid4()
        creds = UserCredentials(user_id=user_id)

        # Default values are defined in the model, but applied at DB level
        # Failed login attempts should default to 0 (or None until DB save)
        assert creds.failed_login_attempts is None or creds.failed_login_attempts == 0
        # Locked until should be None
        assert creds.locked_until is None
        # 2FA should be disabled by default (or None until DB save)
        assert creds.two_factor_enabled is None or creds.two_factor_enabled is False
        # 2FA secret should be None
        assert creds.two_factor_secret is None

    def test_user_credentials_with_failed_attempts(self):
        """Test UserCredentials with failed login attempts."""
        user_id = uuid4()
        creds = UserCredentials(
            user_id=user_id,
            failed_login_attempts=3
        )

        assert creds.failed_login_attempts == 3

    def test_user_credentials_with_lockout(self):
        """Test UserCredentials with account lockout."""
        user_id = uuid4()
        lockout_time = datetime.utcnow()
        creds = UserCredentials(
            user_id=user_id,
            failed_login_attempts=5,
            locked_until=lockout_time
        )

        assert creds.failed_login_attempts == 5
        assert creds.locked_until == lockout_time

    def test_user_credentials_with_2fa_enabled(self):
        """Test UserCredentials with 2FA enabled."""
        user_id = uuid4()
        secret = "ABCDEFGH12345678"
        creds = UserCredentials(
            user_id=user_id,
            two_factor_enabled=True,
            two_factor_secret=secret
        )

        assert creds.two_factor_enabled is True
        assert creds.two_factor_secret == secret

    def test_user_credentials_has_id_field(self):
        """Test that UserCredentials inherits id from BaseModel."""
        user_id = uuid4()
        creds = UserCredentials(user_id=user_id)

        assert hasattr(creds, "id")

    def test_user_credentials_has_timestamps(self):
        """Test that UserCredentials inherits timestamp fields from BaseModel."""
        user_id = uuid4()
        creds = UserCredentials(user_id=user_id)

        assert hasattr(creds, "created_at")
        assert hasattr(creds, "updated_at")


class TestUserAndCredentialsRelationship:
    """Tests for relationship between User and UserCredentials."""

    def test_user_credentials_user_id_is_uuid(self):
        """Test that UserCredentials.user_id accepts UUID."""
        user_id = uuid4()
        creds = UserCredentials(user_id=user_id)

        assert isinstance(creds.user_id, UUID)
        assert creds.user_id == user_id
