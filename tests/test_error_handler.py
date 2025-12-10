import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from app.core.error_handler import setup_error_handlers
from app.core.exceptions import (
    UserNotFound,
    UserAlreadyExists,
    Unauthorized,
    InsufficientPermissions,
    TokenExpired,
    InsufficientCredits,
    PaymentNotFound,
    VideoNotFound,
)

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
    assert "details" in data["error"]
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

def test_request_id_uniqueness():
    """Test each error generates unique request_id"""
    app = FastAPI()
    setup_error_handlers(app)
    client = TestClient(app)

    @app.get("/test1")
    async def test_endpoint1():
        raise UserNotFound("Test user 1")

    @app.get("/test2")
    async def test_endpoint2():
        raise UserNotFound("Test user 2")

    response1 = client.get("/test1")
    response2 = client.get("/test2")

    assert response1.json()["request_id"] != response2.json()["request_id"]

def test_user_not_found_handler():
    """Test UserNotFound exception handler"""
    app = FastAPI()
    setup_error_handlers(app)
    client = TestClient(app)

    @app.get("/test")
    async def test_endpoint():
        raise UserNotFound("User with ID 123 not found")

    response = client.get("/test")
    assert response.status_code == 404
    data = response.json()
    assert data["error"]["code"] == "USER_NOT_FOUND"
    assert "details" in data["error"]
    assert isinstance(data["error"]["details"], dict)

def test_user_already_exists_handler():
    """Test UserAlreadyExists exception handler with extra data"""
    app = FastAPI()
    setup_error_handlers(app)
    client = TestClient(app)

    @app.get("/test")
    async def test_endpoint():
        raise UserAlreadyExists(
            detail="Email already registered",
            extra={"email": "test@example.com"}
        )

    response = client.get("/test")
    assert response.status_code == 409
    data = response.json()
    assert data["error"]["code"] == "USER_ALREADY_EXISTS"
    assert "details" in data["error"]
    assert isinstance(data["error"]["details"], dict)
    assert data["error"]["details"]["email"] == "test@example.com"

def test_unauthorized_handler():
    """Test Unauthorized exception handler"""
    app = FastAPI()
    setup_error_handlers(app)
    client = TestClient(app)

    @app.get("/test")
    async def test_endpoint():
        raise Unauthorized("Invalid token")

    response = client.get("/test")
    assert response.status_code == 401
    data = response.json()
    assert data["error"]["code"] == "UNAUTHORIZED"
    assert "details" in data["error"]
    assert isinstance(data["error"]["details"], dict)

def test_insufficient_permissions_handler():
    """Test InsufficientPermissions exception handler"""
    app = FastAPI()
    setup_error_handlers(app)
    client = TestClient(app)

    @app.get("/test")
    async def test_endpoint():
        raise InsufficientPermissions("Admin access required")

    response = client.get("/test")
    assert response.status_code == 403
    data = response.json()
    assert data["error"]["code"] == "INSUFFICIENT_PERMISSIONS"
    assert "details" in data["error"]
    assert isinstance(data["error"]["details"], dict)

def test_token_expired_handler():
    """Test TokenExpired exception handler"""
    app = FastAPI()
    setup_error_handlers(app)
    client = TestClient(app)

    @app.get("/test")
    async def test_endpoint():
        raise TokenExpired("Token has expired")

    response = client.get("/test")
    assert response.status_code == 401
    data = response.json()
    assert data["error"]["code"] == "TOKEN_EXPIRED"
    assert "details" in data["error"]
    assert isinstance(data["error"]["details"], dict)

def test_insufficient_credits_handler():
    """Test InsufficientCredits exception handler with extra data"""
    app = FastAPI()
    setup_error_handlers(app)
    client = TestClient(app)

    @app.get("/test")
    async def test_endpoint():
        raise InsufficientCredits(
            detail="Not enough credits",
            extra={"available": 50}
        )

    response = client.get("/test")
    assert response.status_code == 409
    data = response.json()
    assert data["error"]["code"] == "INSUFFICIENT_CREDITS"
    assert "details" in data["error"]
    assert isinstance(data["error"]["details"], dict)
    assert data["error"]["details"]["available"] == 50

def test_payment_not_found_handler():
    """Test PaymentNotFound exception handler with extra data"""
    app = FastAPI()
    setup_error_handlers(app)
    client = TestClient(app)

    @app.get("/test")
    async def test_endpoint():
        raise PaymentNotFound(
            detail="Payment not found",
            extra={"payment_id": "pay_123"}
        )

    response = client.get("/test")
    assert response.status_code == 404
    data = response.json()
    assert data["error"]["code"] == "PAYMENT_NOT_FOUND"
    assert "details" in data["error"]
    assert isinstance(data["error"]["details"], dict)
    assert data["error"]["details"]["payment_id"] == "pay_123"

def test_video_not_found_handler():
    """Test VideoNotFound exception handler with extra data"""
    app = FastAPI()
    setup_error_handlers(app)
    client = TestClient(app)

    @app.get("/test")
    async def test_endpoint():
        raise VideoNotFound(
            detail="Video not found",
            extra={"video_id": "vid_456"}
        )

    response = client.get("/test")
    assert response.status_code == 404
    data = response.json()
    assert data["error"]["code"] == "VIDEO_NOT_FOUND"
    assert "details" in data["error"]
    assert isinstance(data["error"]["details"], dict)
    assert data["error"]["details"]["video_id"] == "vid_456"

def test_error_details_validation():
    """Test error.details exists and is a dict for all exceptions"""
    app = FastAPI()
    setup_error_handlers(app)
    client = TestClient(app)

    test_cases = [
        ("/user_not_found", UserNotFound("User not found")),
        ("/unauthorized", Unauthorized("Invalid token")),
        ("/insufficient_perms", InsufficientPermissions("No permission")),
        ("/token_expired", TokenExpired("Token expired")),
    ]

    for path, exception in test_cases:
        @app.get(path)
        async def test_endpoint():
            raise exception

        response = client.get(path)
        data = response.json()

        # Verify details exists
        assert "details" in data["error"], f"Missing 'details' for {path}"
        # Verify details is a dict
        assert isinstance(data["error"]["details"], dict), f"'details' not a dict for {path}"
