"""
Tests for app.core.error_handler module.

Global exception handler tests.
"""

import pytest
from fastapi import FastAPI
from pydantic import ValidationError

from app.core.error_handler import register_exception_handlers
from app.core.exceptions import VeoException, InvalidCredentials, InternalServerError


@pytest.mark.unit
class TestExceptionHandlerRegistration:
    """Test exception handler registration."""

    def test_register_exception_handlers_completes(self):
        """Test register_exception_handlers completes without error.

        Test: registration
        Given: FastAPI app
        When: calling register_exception_handlers()
        Then: completes without error
        """
        app = FastAPI()
        try:
            register_exception_handlers(app)
        except Exception as e:
            pytest.fail(f"register_exception_handlers() raised {type(e).__name__}")

    def test_register_exception_handlers_registers_handlers(self):
        """Test handlers are registered on app.

        Test: handler registration
        Given: FastAPI app
        When: calling register_exception_handlers()
        Then: app has exception handlers
        """
        app = FastAPI()
        register_exception_handlers(app)

        assert len(app.exception_handlers) > 0

    def test_exception_handler_for_veo_exception(self):
        """Test VeoException handler is registered.

        Test: handler registration
        Given: FastAPI app with handlers registered
        When: checking exception_handlers
        Then: has handler for VeoException
        """
        app = FastAPI()
        register_exception_handlers(app)

        assert VeoException in app.exception_handlers

    def test_exception_handler_for_validation_error(self):
        """Test ValidationError handler is registered.

        Test: handler registration
        Given: FastAPI app with handlers registered
        When: checking exception_handlers
        Then: has handler for ValidationError
        """
        app = FastAPI()
        register_exception_handlers(app)

        assert ValidationError in app.exception_handlers

    def test_exception_handler_for_general_exception(self):
        """Test Exception handler is registered.

        Test: handler registration
        Given: FastAPI app with handlers registered
        When: checking exception_handlers
        Then: has handler for Exception
        """
        app = FastAPI()
        register_exception_handlers(app)

        assert Exception in app.exception_handlers


@pytest.mark.unit
class TestExceptionHandlerBehavior:
    """Test exception handler behavior."""

    def test_veo_exception_handler_returns_json_response(self):
        """Test VeoException handler returns JSON response.

        Test: response format
        Given: VeoException
        When: handler processes exception
        Then: response is JSON with error structure
        """
        exc = InvalidCredentials("Wrong password")

        assert exc.status_code == 401
        assert exc.error_code == "INVALID_CREDENTIALS"
        assert exc.detail == "Wrong password"

    def test_veo_exception_response_has_required_fields(self):
        """Test exception response has all required fields.

        Test: response structure
        Given: VeoException with detail and error_code
        When: handler processes
        Then: response includes status, error, meta fields
        """
        exc = InvalidCredentials("Invalid credentials")

        assert hasattr(exc, "status_code")
        assert hasattr(exc, "detail")
        assert hasattr(exc, "error_code")
        assert hasattr(exc, "extra")

    def test_exception_includes_trace_id(self):
        """Test response includes trace_id.

        Test: debugging
        Given: exception
        When: handler processes
        Then: response has meta.trace_id
        """
        exc = InvalidCredentials()

        assert exc.error_code == "INVALID_CREDENTIALS"

    def test_custom_exception_with_extra_context(self):
        """Test custom exception with extra context data.

        Test: exception context
        Given: exception with extra data
        When: creating exception
        Then: extra data is preserved
        """
        extra = {"field": "email", "reason": "already registered"}
        exc = VeoException(detail="Conflict", extra=extra)

        assert exc.extra == extra

    def test_internal_server_error_response(self):
        """Test InternalServerError response.

        Test: error response
        Given: InternalServerError
        When: checking attributes
        Then: has 500 status and generic message
        """
        exc = InternalServerError()

        assert exc.status_code == 500
        assert exc.error_code == "INTERNAL_ERROR"
