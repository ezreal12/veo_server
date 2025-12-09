"""
Integration tests for authentication flow.

Tests covering complete authentication workflows.
"""

import pytest

from app.core.security import create_access_token, verify_password
from app.core.exceptions import InvalidCredentials


@pytest.mark.integration
class TestAuthenticationFlow:
    """Test complete authentication workflows."""

    async def test_token_creation_and_verification(self, test_user, test_db):
        """Test creating and verifying access token.

        Test: auth flow
        Given: authenticated user
        When: creating access token and verifying
        Then: token is valid and contains user info
        """
        token = create_access_token(
            user_id=str(test_user.id),
            role=test_user.role,
        )

        from app.core.security import verify_token
        payload = verify_token(token)

        assert payload.get("user_id") == str(test_user.id)
        assert payload.get("role") == test_user.role
        assert "iat" in payload
        assert "exp" in payload

    async def test_password_hashing_flow(self, test_user):
        """Test password hashing verification workflow.

        Test: auth flow
        Given: test user with password
        When: verifying password
        Then: correct password verifies, incorrect fails
        """
        from app.core.security import hash_password, verify_password

        plain_password = "TestPassword123!"
        hashed = hash_password(plain_password)

        assert verify_password(plain_password, hashed) is True
        assert verify_password("WrongPassword", hashed) is False

    async def test_invalid_credentials_exception(self):
        """Test InvalidCredentials exception flow.

        Test: exception handling
        Given: invalid credentials
        When: raising exception
        Then: exception has correct status code and detail
        """
        exc = InvalidCredentials("Invalid email or password")

        assert exc.status_code == 401
        assert exc.error_code == "INVALID_CREDENTIALS"
        assert "password" in exc.detail.lower()


@pytest.mark.integration
class TestTokenRefresh:
    """Test token refresh workflows."""

    async def test_refresh_token_creation(self, test_user):
        """Test creating refresh token.

        Test: auth flow
        Given: user
        When: creating refresh token
        Then: token has longer expiration than access token
        """
        from app.core.security import create_access_token, create_refresh_token

        access_token = create_access_token(str(test_user.id))
        refresh_token = create_refresh_token(str(test_user.id))

        from app.core.security import decode_token
        access_payload = decode_token(access_token)
        refresh_payload = decode_token(refresh_token)

        assert refresh_payload["exp"] > access_payload["exp"]
        assert access_payload["type"] == "access"
        assert refresh_payload["type"] == "refresh"


@pytest.mark.integration
class TestAuthorizationFlow:
    """Test authorization workflows."""

    async def test_user_role_based_access(self, test_user, test_admin, test_db):
        """Test role-based access control.

        Test: authorization
        Given: user and admin users
        When: checking roles
        Then: correct roles are assigned
        """
        assert test_user.role == "user"
        assert test_admin.role == "admin"

        user_token = create_access_token(str(test_user.id), role="user")
        admin_token = create_access_token(str(test_admin.id), role="admin")

        from app.core.security import decode_token
        user_payload = decode_token(user_token)
        admin_payload = decode_token(admin_token)

        assert user_payload["role"] == "user"
        assert admin_payload["role"] == "admin"
