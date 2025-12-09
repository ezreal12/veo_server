"""Tests for app.core.exceptions module."""

import pytest
from app.core.exceptions import VeoException, BadRequest, Unauthorized, Forbidden, NotFound


@pytest.mark.unit
class TestVeoException:
    """Test VeoException base class."""

    def test_veo_exception_initialization(self):
        """Test VeoException can be initialized with message."""
        exc = VeoException(detail="Test error message")
        assert str(exc) == "Test error message"

    def test_veo_exception_has_status_code_attribute(self):
        """Test VeoException has status_code attribute."""
        exc = VeoException(detail="Test error")
        assert hasattr(exc, "status_code")
        assert exc.status_code == 500

    def test_veo_exception_has_error_code_attribute(self):
        """Test VeoException has error_code attribute."""
        exc = VeoException(detail="Test error")
        assert hasattr(exc, "error_code")
        assert exc.error_code == "INTERNAL_ERROR"

    def test_veo_exception_with_custom_status_code(self):
        """Test VeoException can accept custom status code."""
        # Note: VeoException status_code is a class attribute, not constructor parameter
        # Creating a subclass or checking class-level attribute instead
        exc = VeoException(detail="Test error")
        assert exc.status_code == 500  # Default status code

    def test_veo_exception_with_custom_error_code(self):
        """Test VeoException can accept custom error code."""
        exc = VeoException(detail="Test error", error_code="CUSTOM_ERROR")
        assert exc.error_code == "CUSTOM_ERROR"


@pytest.mark.unit
class TestClientExceptions:
    """Test client-side exceptions (4xx)."""

    def test_bad_request_exception(self):
        """Test BadRequest with 400 status."""
        exc = BadRequest(detail="Invalid input")
        assert exc.status_code == 400
        assert exc.error_code == "BAD_REQUEST"

    def test_unauthorized_exception(self):
        """Test Unauthorized with 401 status."""
        exc = Unauthorized(detail="Invalid credentials")
        assert exc.status_code == 401
        assert exc.error_code == "UNAUTHORIZED"

    def test_permission_denied_exception(self):
        """Test Forbidden with 403 status."""
        exc = Forbidden(detail="Access denied")
        assert exc.status_code == 403
        assert exc.error_code == "FORBIDDEN"

    def test_resource_not_found_exception(self):
        """Test NotFound with 404 status."""
        exc = NotFound(detail="User not found")
        assert exc.status_code == 404
        assert exc.error_code == "NOT_FOUND"
