import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from app.core.error_handler import setup_error_handlers
from app.core.exceptions import UserNotFound

def test_error_handler_structure():
    """Test error response has correct structure"""
    app = FastAPI()
    setup_error_handlers(app)
    client = TestClient(app)

    @app.get("/test")
    async def test_endpoint():
        raise UserNotFound("Test user not found")

    response = client.get("/test")
    assert response.status_code == 404
    data = response.json()

    # Verify structure
    assert "error" in data
    assert "code" in data["error"]
    assert "message" in data["error"]
    assert data["error"]["code"] == "USER_NOT_FOUND"
    assert "timestamp" in data
    assert "request_id" in data

def test_error_handler_includes_timestamp():
    """Test error response includes timestamp"""
    app = FastAPI()
    setup_error_handlers(app)
    client = TestClient(app)

    @app.get("/test")
    async def test_endpoint():
        raise UserNotFound("Test")

    response = client.get("/test")
    data = response.json()
    assert "timestamp" in data
    assert "T" in data["timestamp"]  # ISO 8601 format

def test_error_handler_includes_request_id():
    """Test error response includes unique request_id"""
    app = FastAPI()
    setup_error_handlers(app)
    client = TestClient(app)

    @app.get("/test")
    async def test_endpoint():
        raise UserNotFound("Test")

    response = client.get("/test")
    data = response.json()
    assert "request_id" in data
    assert len(data["request_id"]) > 0
