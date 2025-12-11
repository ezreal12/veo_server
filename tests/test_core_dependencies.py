"""
Tests for app.core.dependencies module.

FastAPI dependency injection and authentication tests.
"""

import pytest
from fastapi import HTTPException, status

from app.core.dependencies import (
    get_current_user,
    get_current_admin,
    get_optional_user,
    verify_user_owns_resource,
)
from app.core.security import create_access_token


@pytest.mark.unit
class TestGetCurrentUser:
    """Test get_current_user dependency."""

    async def test_get_current_user_valid_token(self, test_user, test_db):
        """Test getting current user with valid token.

        Test: user authentication
        Given: valid JWT token for user
        When: calling get_current_user()
        Then: returns user data with user_id and role
        """
        token = create_access_token(
            user_id=str(test_user.id),
            role=test_user.role,
        )
        credentials = {"scheme": "Bearer", "credentials": token}

        user = await get_current_user(credentials, test_db)

        assert user["user_id"] == str(test_user.id)
        assert user["role"] == test_user.role
        assert "token" in user

    async def test_get_current_user_admin_role(self, test_admin, test_db):
        """Test getting current admin user.

        Test: user authentication
        Given: valid JWT token with admin role
        When: calling get_current_user()
        Then: returns user data with admin role
        """
        token = create_access_token(
            user_id=str(test_admin.id),
            role=test_admin.role,
        )
        credentials = {"scheme": "Bearer", "credentials": token}

        user = await get_current_user(credentials, test_db)

        assert user["user_id"] == str(test_admin.id)
        assert user["role"] == "admin"

    async def test_get_current_user_missing_credentials(self, test_db):
        """Test getting user without credentials raises error.

        Test: authentication validation
        Given: no credentials
        When: calling get_current_user()
        Then: raises HTTPException 401
        """
        with pytest.raises(HTTPException) as exc_info:
            await get_current_user(None, test_db)

        assert exc_info.value.status_code == status.HTTP_401_UNAUTHORIZED

    async def test_get_current_user_empty_token(self, test_db):
        """Test getting user with empty token raises error.

        Test: authentication validation
        Given: empty token
        When: calling get_current_user()
        Then: raises HTTPException 401
        """
        from fastapi.security import HTTPAuthorizationCredentials

        credentials = HTTPAuthorizationCredentials(scheme="Bearer", credentials="")

        with pytest.raises(HTTPException) as exc_info:
            await get_current_user(credentials, test_db)

        assert exc_info.value.status_code == status.HTTP_401_UNAUTHORIZED

    async def test_get_current_user_invalid_token(self, test_db):
        """Test getting user with invalid token raises error.

        Test: authentication validation
        Given: invalid/malformed token
        When: calling get_current_user()
        Then: raises HTTPException 401
        """
        from fastapi.security import HTTPAuthorizationCredentials

        credentials = HTTPAuthorizationCredentials(
            scheme="Bearer", credentials="invalid.token.here"
        )

        with pytest.raises(HTTPException) as exc_info:
            await get_current_user(credentials, test_db)

        assert exc_info.value.status_code == status.HTTP_401_UNAUTHORIZED

    async def test_get_current_user_expired_token(self, test_user, test_db, frozen_time):
        """Test getting user with expired token raises error.

        Test: token expiration
        Given: expired JWT token
        When: calling get_current_user()
        Then: raises HTTPException 401 with "expired" message
        """
        with frozen_time("2025-01-01 12:00:00"):
            token = create_access_token(str(test_user.id))

        with frozen_time("2025-01-01 12:30:00"):  # 30 minutes later
            credentials = {"scheme": "Bearer", "credentials": token}
            with pytest.raises(HTTPException) as exc_info:
                await get_current_user(credentials, test_db)

            assert exc_info.value.status_code == status.HTTP_401_UNAUTHORIZED
            assert "expired" in exc_info.value.detail.lower()


@pytest.mark.unit
class TestGetCurrentAdmin:
    """Test get_current_admin dependency."""

    async def test_get_current_admin_valid_admin(self, test_admin, test_db):
        """Test getting current admin with admin role.

        Test: admin authorization
        Given: current user with admin role
        When: calling get_current_admin()
        Then: returns user data
        """
        token = create_access_token(
            user_id=str(test_admin.id),
            role="admin",
        )
        credentials = {"scheme": "Bearer", "credentials": token}
        current_user = await get_current_user(credentials, test_db)

        admin_user = await get_current_admin(current_user)

        assert admin_user["user_id"] == str(test_admin.id)
        assert admin_user["role"] == "admin"

    async def test_get_current_admin_non_admin_user(self, test_user, test_db):
        """Test getting admin with non-admin user raises error.

        Test: authorization
        Given: current user with user role (not admin)
        When: calling get_current_admin()
        Then: raises HTTPException 403
        """
        token = create_access_token(
            user_id=str(test_user.id),
            role="user",
        )
        credentials = {"scheme": "Bearer", "credentials": token}
        current_user = await get_current_user(credentials, test_db)

        with pytest.raises(HTTPException) as exc_info:
            await get_current_admin(current_user)

        assert exc_info.value.status_code == status.HTTP_403_FORBIDDEN
        assert "admin" in exc_info.value.detail.lower()


@pytest.mark.unit
class TestGetOptionalUser:
    """Test get_optional_user dependency (auth not required)."""

    async def test_get_optional_user_with_valid_token(self, test_user, test_db):
        """Test getting optional user with valid token.

        Test: optional authentication
        Given: valid JWT token
        When: calling get_optional_user()
        Then: returns user data
        """
        token = create_access_token(str(test_user.id))
        credentials = {"scheme": "Bearer", "credentials": token}

        user = await get_optional_user(credentials, test_db)

        assert user is not None
        assert user["user_id"] == str(test_user.id)

    async def test_get_optional_user_without_token(self, test_db):
        """Test getting optional user without token.

        Test: optional authentication
        Given: no credentials
        When: calling get_optional_user()
        Then: returns None (not error)
        """
        user = await get_optional_user(None, test_db)

        assert user is None

    async def test_get_optional_user_with_invalid_token(self, test_db):
        """Test getting optional user with invalid token.

        Test: optional authentication
        Given: invalid token
        When: calling get_optional_user()
        Then: returns None (not error)
        """
        from fastapi.security import HTTPAuthorizationCredentials

        credentials = HTTPAuthorizationCredentials(scheme="Bearer", credentials="invalid")

        user = await get_optional_user(credentials, test_db)

        assert user is None

    async def test_get_optional_user_with_empty_token(self, test_db):
        """Test getting optional user with empty token.

        Test: optional authentication
        Given: empty token
        When: calling get_optional_user()
        Then: returns None (not error)
        """
        from fastapi.security import HTTPAuthorizationCredentials

        credentials = HTTPAuthorizationCredentials(scheme="Bearer", credentials="")

        user = await get_optional_user(credentials, test_db)

        assert user is None


@pytest.mark.unit
class TestVerifyUserOwnsResource:
    """Test verify_user_owns_resource authorization."""

    async def test_verify_user_owns_resource_valid(self):
        """Test user owns resource.

        Test: resource ownership
        Given: user_id matches resource_owner_id
        When: calling verify_user_owns_resource()
        Then: returns True
        """
        user_id = "user123"
        owner_id = "user123"

        result = await verify_user_owns_resource(user_id, owner_id)

        assert result is True

    async def test_verify_user_owns_resource_uuid_strings(self):
        """Test user owns resource with UUID strings.

        Test: resource ownership
        Given: UUID strings (user and owner)
        When: calling verify_user_owns_resource()
        Then: returns True if strings match
        """
        user_id = "550e8400-e29b-41d4-a716-446655440000"
        owner_id = "550e8400-e29b-41d4-a716-446655440000"

        result = await verify_user_owns_resource(user_id, owner_id)

        assert result is True

    async def test_verify_user_owns_resource_different_ids(self):
        """Test user doesn't own resource (different IDs).

        Test: resource ownership
        Given: user_id different from resource_owner_id
        When: calling verify_user_owns_resource()
        Then: raises HTTPException 403
        """
        user_id = "user123"
        owner_id = "user456"

        with pytest.raises(HTTPException) as exc_info:
            await verify_user_owns_resource(user_id, owner_id)

        assert exc_info.value.status_code == status.HTTP_403_FORBIDDEN
        assert "permission" in exc_info.value.detail.lower()

    async def test_verify_user_owns_resource_empty_user_id(self):
        """Test with empty user ID.

        Test: resource ownership validation
        Given: empty user_id
        When: calling verify_user_owns_resource()
        Then: raises HTTPException 403 (doesn't match)
        """
        user_id = ""
        owner_id = "user456"

        with pytest.raises(HTTPException) as exc_info:
            await verify_user_owns_resource(user_id, owner_id)

        assert exc_info.value.status_code == status.HTTP_403_FORBIDDEN

    async def test_verify_user_owns_resource_case_sensitive(self):
        """Test that comparison is case sensitive.

        Test: resource ownership validation
        Given: IDs that differ only in case
        When: calling verify_user_owns_resource()
        Then: raises HTTPException 403 (strings must match exactly)
        """
        user_id = "user123"
        owner_id = "USER123"

        with pytest.raises(HTTPException) as exc_info:
            await verify_user_owns_resource(user_id, owner_id)

        assert exc_info.value.status_code == status.HTTP_403_FORBIDDEN
