"""
Integration tests for error handling and exceptions.

Tests covering error handling workflows across modules.
"""

import pytest

from app.core.exceptions import (
    VeoException,
    InvalidCredentials,
    TokenExpired,
    Forbidden,
    NotFound,
    InsufficientCredit,
)


@pytest.mark.integration
class TestExceptionIntegration:
    """Test exception handling across modules."""

    def test_invalid_credentials_exception_flow(self):
        """Test InvalidCredentials exception in context.

        Test: exception flow
        Given: invalid credentials
        When: raising exception
        Then: exception contains correct info
        """
        exc = InvalidCredentials("Email or password incorrect")

        assert exc.status_code == 401
        assert exc.error_code == "INVALID_CREDENTIALS"
        assert isinstance(exc, VeoException)

    def test_token_expired_exception_flow(self):
        """Test TokenExpired exception.

        Test: exception flow
        Given: expired token
        When: raising exception
        Then: exception is properly formed
        """
        exc = TokenExpired("Your session has expired")

        assert exc.status_code == 401
        assert exc.error_code == "TOKEN_EXPIRED"
        assert "expired" in exc.detail.lower()

    def test_authorization_exception_flow(self):
        """Test Forbidden exception for authorization.

        Test: exception flow
        Given: insufficient permissions
        When: raising exception
        Then: exception is properly formed
        """
        exc = Forbidden("You don't have permission")

        assert exc.status_code == 403
        assert isinstance(exc, VeoException)

    def test_resource_not_found_exception(self):
        """Test NotFound exception.

        Test: exception flow
        Given: missing resource
        When: raising exception
        Then: exception is properly formed
        """
        exc = NotFound("User not found")

        assert exc.status_code == 404
        assert exc.error_code == "NOT_FOUND"

    def test_insufficient_credit_exception(self):
        """Test InsufficientCredit exception.

        Test: exception flow
        Given: insufficient balance
        When: raising exception
        Then: exception is properly formed
        """
        exc = InsufficientCredit("Not enough credits")

        assert exc.status_code == 409
        assert exc.error_code == "INSUFFICIENT_CREDIT"
        assert "credit" in exc.detail.lower()


@pytest.mark.integration
class TestExceptionWithContext:
    """Test exceptions with additional context."""

    def test_exception_with_extra_data(self):
        """Test exception with extra context data.

        Test: context attachment
        Given: exception with extra data
        When: creating exception
        Then: extra data is preserved
        """
        extra = {"field": "email", "value": "user@example.com"}
        exc = VeoException(
            detail="Validation failed",
            error_code="VALIDATION_ERROR",
            extra=extra,
        )

        assert exc.extra == extra
        assert "email" in exc.extra["field"]

    def test_exception_conversion_to_dict(self):
        """Test exception can be converted to response format.

        Test: serialization
        Given: exception
        When: extracting response data
        Then: contains required fields
        """
        exc = InvalidCredentials("Wrong password")

        response_data = {
            "status_code": exc.status_code,
            "error_code": exc.error_code,
            "detail": exc.detail,
            "extra": exc.extra,
        }

        assert response_data["status_code"] == 401
        assert response_data["error_code"] == "INVALID_CREDENTIALS"
        assert isinstance(response_data["extra"], dict)
