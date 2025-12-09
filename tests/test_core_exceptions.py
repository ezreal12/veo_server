"""
Tests for app.core.exceptions module.

Custom exception classes and HTTP status mapping tests.
"""

import pytest

from app.core.exceptions import (
    VeoException,
    BadRequest,
    Unauthorized,
    InvalidCredentials,
    TokenExpired,
    Forbidden,
    NotFound,
    UserNotFound,
    InsufficientCredit,
    Conflict,
    DuplicateEmail,
    InternalServerError,
    ExternalAPIError,
)


@pytest.mark.unit
class TestVeoExceptionBase:
    """Test base VeoException class."""

    def test_veo_exception_default_values(self):
        """Test VeoException with default values.

        Test: exception structure
        Given: VeoException instantiated with no args
        When: checking attributes
        Then: has default status_code (500) and detail
        """
        exc = VeoException()

        assert exc.status_code == 500
        assert exc.detail == "Internal Server Error"
        assert exc.error_code == "INTERNAL_ERROR"
        assert exc.extra == {}

    def test_veo_exception_custom_message(self):
        """Test VeoException with custom message.

        Test: exception customization
        Given: custom detail and error_code
        When: creating exception
        Then: stores custom values
        """
        exc = VeoException(
            detail="Custom error message",
            error_code="CUSTOM_ERROR",
        )

        assert exc.detail == "Custom error message"
        assert exc.error_code == "CUSTOM_ERROR"

    def test_veo_exception_with_extra_data(self):
        """Test VeoException with extra metadata.

        Test: exception context
        Given: extra dict with context
        When: creating exception
        Then: stores extra data
        """
        extra_data = {"field": "email", "reason": "invalid"}
        exc = VeoException(extra=extra_data)

        assert exc.extra == extra_data

    def test_veo_exception_inherits_from_exception(self):
        """Test VeoException inherits from Exception.

        Test: exception inheritance
        Given: VeoException instance
        When: checking isinstance
        Then: is instance of Exception
        """
        exc = VeoException()

        assert isinstance(exc, Exception)

    def test_veo_exception_string_representation(self):
        """Test VeoException string representation.

        Test: exception stringification
        Given: VeoException with custom detail
        When: converting to string
        Then: shows detail message
        """
        exc = VeoException(detail="Something went wrong")

        assert str(exc) == "Something went wrong"


@pytest.mark.unit
class TestHTTPClientErrorExceptions:
    """Test HTTP 4xx client error exceptions."""

    def test_bad_request_status_code(self):
        """Test BadRequest has 400 status code.

        Test: HTTP status mapping
        Given: BadRequest exception
        When: checking status_code
        Then: equals 400
        """
        exc = BadRequest()
        assert exc.status_code == 400

    def test_unauthorized_status_code(self):
        """Test Unauthorized has 401 status code.

        Test: HTTP status mapping
        Given: Unauthorized exception
        When: checking status_code
        Then: equals 401
        """
        exc = Unauthorized()
        assert exc.status_code == 401

    def test_invalid_credentials_status_code(self):
        """Test InvalidCredentials has 401 status code.

        Test: HTTP status mapping
        Given: InvalidCredentials exception
        When: checking status_code
        Then: equals 401
        """
        exc = InvalidCredentials()
        assert exc.status_code == 401
        assert exc.error_code == "INVALID_CREDENTIALS"

    def test_token_expired_status_code(self):
        """Test TokenExpired has 401 status code.

        Test: HTTP status mapping
        Given: TokenExpired exception
        When: checking status_code
        Then: equals 401
        """
        exc = TokenExpired()
        assert exc.status_code == 401
        assert "expired" in exc.detail.lower()

    def test_forbidden_status_code(self):
        """Test Forbidden has 403 status code.

        Test: HTTP status mapping
        Given: Forbidden exception
        When: checking status_code
        Then: equals 403
        """
        exc = Forbidden()
        assert exc.status_code == 403

    def test_not_found_status_code(self):
        """Test NotFound has 404 status code.

        Test: HTTP status mapping
        Given: NotFound exception
        When: checking status_code
        Then: equals 404
        """
        exc = NotFound()
        assert exc.status_code == 404

    def test_user_not_found_status_code(self):
        """Test UserNotFound has 404 status code.

        Test: HTTP status mapping
        Given: UserNotFound exception
        When: checking status_code
        Then: equals 404 and has specific error_code
        """
        exc = UserNotFound()
        assert exc.status_code == 404
        assert exc.error_code == "USER_NOT_FOUND"

    def test_conflict_status_code(self):
        """Test Conflict has 409 status code.

        Test: HTTP status mapping
        Given: Conflict exception
        When: checking status_code
        Then: equals 409
        """
        exc = Conflict()
        assert exc.status_code == 409

    def test_duplicate_email_status_code(self):
        """Test DuplicateEmail has 409 status code.

        Test: HTTP status mapping
        Given: DuplicateEmail exception
        When: checking status_code
        Then: equals 409 and has specific error_code
        """
        exc = DuplicateEmail()
        assert exc.status_code == 409
        assert exc.error_code == "DUPLICATE_EMAIL"
        assert "email" in exc.detail.lower()

    def test_insufficient_credit_status_code(self):
        """Test InsufficientCredit has 409 status code.

        Test: HTTP status mapping
        Given: InsufficientCredit exception
        When: checking status_code
        Then: equals 409 and mentions credit
        """
        exc = InsufficientCredit()
        assert exc.status_code == 409
        assert "credit" in exc.detail.lower()


@pytest.mark.unit
class TestHTTPServerErrorExceptions:
    """Test HTTP 5xx server error exceptions."""

    def test_internal_server_error_status_code(self):
        """Test InternalServerError has 500 status code.

        Test: HTTP status mapping
        Given: InternalServerError exception
        When: checking status_code
        Then: equals 500
        """
        exc = InternalServerError()
        assert exc.status_code == 500

    def test_external_api_error_status_code(self):
        """Test ExternalAPIError has 502 status code.

        Test: HTTP status mapping
        Given: ExternalAPIError exception
        When: checking status_code
        Then: equals 502
        """
        exc = ExternalAPIError()
        assert exc.status_code == 502


@pytest.mark.unit
class TestExceptionCodes:
    """Test error code consistency across exceptions."""

    def test_all_exceptions_have_error_code(self):
        """Test all exception types have unique error codes.

        Test: exception structure
        Given: various exception types
        When: checking error_code attribute
        Then: all have non-empty error_code
        """
        exceptions = [
            BadRequest(),
            Unauthorized(),
            InvalidCredentials(),
            TokenExpired(),
            Forbidden(),
            NotFound(),
            UserNotFound(),
            DuplicateEmail(),
            InsufficientCredit(),
        ]

        for exc in exceptions:
            assert exc.error_code
            assert isinstance(exc.error_code, str)
            assert len(exc.error_code) > 0

    def test_exception_error_codes_are_unique(self):
        """Test error codes are unique per exception type.

        Test: exception uniqueness
        Given: various exception types
        When: collecting error codes
        Then: no duplicates
        """
        exceptions = [
            InvalidCredentials(),
            TokenExpired(),
            UserNotFound(),
            DuplicateEmail(),
            InsufficientCredit(),
        ]

        error_codes = [exc.error_code for exc in exceptions]
        assert len(error_codes) == len(set(error_codes))
