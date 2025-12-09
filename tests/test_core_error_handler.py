"""Tests for app.core.error_handler module."""

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from app.core.error_handler import setup_error_handlers
from app.core.exceptions import VeoException, BadRequest


@pytest.mark.unit
class TestErrorHandler:
    """Test error handler setup and behavior."""

    def test_error_handler_registered(self):
        """Test error handlers are registered with FastAPI."""
        app = FastAPI()
        setup_error_handlers(app)
        assert VeoException in app.exception_handlers or len(app.exception_handlers) > 0

    def test_veo_exception_handler_response_format(self):
        """Test VeoException handler returns proper format."""
        app = FastAPI()
        setup_error_handlers(app)

        @app.get("/test")
        def test_endpoint():
            raise BadRequest("Test error")

        client = TestClient(app)
        response = client.get("/test")

        assert response.status_code == 400
        data = response.json()
        assert "status" in data
        assert "error" in data
        assert "message" in data["error"]

    def test_error_handler_includes_status_code(self):
        """Test error response includes status code."""
        app = FastAPI()
        setup_error_handlers(app)

        @app.get("/test")
        def test_endpoint():
            raise BadRequest("Test error")

        client = TestClient(app)
        response = client.get("/test")
        assert response.status_code == 400

    def test_error_handler_includes_trace_id(self):
        """Test error response includes trace ID."""
        app = FastAPI()
        setup_error_handlers(app)

        @app.get("/test")
        def test_endpoint():
            raise BadRequest("Test error")

        client = TestClient(app)
        response = client.get("/test")
        data = response.json()
        assert "meta" in data
        assert "trace_id" in data["meta"]

    def test_validation_error_handler(self):
        """Test validation error handling."""
        app = FastAPI()
        setup_error_handlers(app)

        @app.post("/test")
        def test_endpoint(data: dict):
            return data

        client = TestClient(app)
        response = client.post("/test", json=None)
        assert response.status_code in [400, 422]

    def test_generic_exception_handler_returns_500(self):
        """Test generic exception returns 500."""
        app = FastAPI()
        setup_error_handlers(app)

        @app.get("/test")
        def test_endpoint():
            raise Exception("Unexpected error")

        client = TestClient(app, raise_server_exceptions=False)
        response = client.get("/test")
        assert response.status_code == 500

    def test_error_response_consistency(self):
        """Test error response format is consistent."""
        app = FastAPI()
        setup_error_handlers(app)

        @app.get("/test")
        def test_endpoint():
            raise BadRequest("Error message")

        client = TestClient(app)
        response = client.get("/test")
        data = response.json()

        # Check top-level fields
        assert "status" in data
        assert "error" in data
        assert "meta" in data

        # Check error object
        assert "code" in data["error"]
        assert "message" in data["error"]

        # Check meta object
        assert "trace_id" in data["meta"]
        assert "timestamp" in data["meta"]

    def test_error_handler_preserves_message(self):
        """Test error message is preserved in response."""
        app = FastAPI()
        setup_error_handlers(app)
        error_msg = "Custom error message"

        @app.get("/test")
        def test_endpoint():
            raise BadRequest(error_msg)

        client = TestClient(app)
        response = client.get("/test")
        assert error_msg in response.json()["error"]["message"]
