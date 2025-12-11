"""Tests for rate limiting middleware."""
import pytest
import asyncio
from app.core.middleware.rate_limit import RateLimitStorage, parse_rate_limit


@pytest.mark.asyncio
async def test_rate_limit_storage_increment():
    """Test storage can increment counter."""
    storage = RateLimitStorage()
    key = "test_user:general"

    # First increment
    count = await storage.increment(key, window=60)
    assert count == 1

    # Second increment
    count = await storage.increment(key, window=60)
    assert count == 2


@pytest.mark.asyncio
async def test_rate_limit_storage_expiry():
    """Test storage counter expires after window."""
    storage = RateLimitStorage()
    key = "test_user:expiry"

    # Increment with 1 second window
    count = await storage.increment(key, window=1)
    assert count == 1

    # Wait for expiry
    await asyncio.sleep(1.1)

    # Should reset
    count = await storage.increment(key, window=1)
    assert count == 1


def test_parse_rate_limit_per_minute():
    """Test parsing rate limit string with /minute."""
    config = parse_rate_limit("100/minute")
    assert config.requests == 100
    assert config.window == 60


def test_parse_rate_limit_per_hour():
    """Test parsing rate limit string with /hour."""
    config = parse_rate_limit("1000/hour")
    assert config.requests == 1000
    assert config.window == 3600


def test_parse_rate_limit_per_second():
    """Test parsing rate limit string with /second."""
    config = parse_rate_limit("10/second")
    assert config.requests == 10
    assert config.window == 1


def test_parse_rate_limit_invalid_format():
    """Test parsing invalid rate limit string."""
    with pytest.raises(ValueError):
        parse_rate_limit("invalid")


def test_get_rate_limit_for_payment_endpoint():
    """Test getting rate limit for payment endpoint."""
    from app.core.middleware.rate_limit import get_rate_limit_for_endpoint

    config = get_rate_limit_for_endpoint("/api/v1/payments")
    # Should use RATE_LIMIT_GENERAL (100/minute by default)
    assert config.requests == 100


def test_get_rate_limit_for_video_endpoint():
    """Test getting rate limit for video generation endpoint."""
    from app.core.middleware.rate_limit import get_rate_limit_for_endpoint

    config = get_rate_limit_for_endpoint("/api/v1/videos/generate")
    # Should use RATE_LIMIT_VIDEO_GENERATION (5/minute by default)
    assert config.requests == 5


def test_get_rate_limit_for_login_endpoint():
    """Test getting rate limit for login endpoint."""
    from app.core.middleware.rate_limit import get_rate_limit_for_endpoint

    config = get_rate_limit_for_endpoint("/api/v1/auth/login")
    # Should use RATE_LIMIT_LOGIN (10/minute by default)
    assert config.requests == 10


def test_get_rate_limit_for_general_endpoint():
    """Test getting rate limit for general endpoint."""
    from app.core.middleware.rate_limit import get_rate_limit_for_endpoint

    config = get_rate_limit_for_endpoint("/api/v1/credits")
    # Should use RATE_LIMIT_GENERAL (100/minute by default)
    assert config.requests == 100


# Middleware integration tests
@pytest.mark.asyncio
async def test_middleware_allows_requests_under_limit():
    """Test middleware allows requests under the limit."""
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from app.core.middleware.rate_limit import RateLimitMiddleware

    app = FastAPI()
    app.add_middleware(RateLimitMiddleware)

    @app.get("/test")
    async def test_endpoint():
        return {"status": "ok"}

    client = TestClient(app)

    # Make 5 requests (under default limit)
    for _ in range(5):
        response = client.get("/test")
        assert response.status_code == 200
        assert response.json() == {"status": "ok"}


@pytest.mark.asyncio
async def test_middleware_blocks_requests_over_limit():
    """Test middleware blocks requests over the limit."""
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from app.core.middleware.rate_limit import RateLimitMiddleware

    app = FastAPI()
    app.add_middleware(RateLimitMiddleware)

    @app.get("/test")
    async def test_endpoint():
        return {"status": "ok"}

    client = TestClient(app)

    # Make requests up to the limit (100/minute by default)
    for i in range(100):
        response = client.get("/test")
        assert response.status_code == 200

    # Next request should be blocked
    response = client.get("/test")
    assert response.status_code == 429
    data = response.json()
    assert "rate limit exceeded" in data["detail"].lower()
    assert data["error_code"] == "RATE_LIMIT_EXCEEDED"


@pytest.mark.asyncio
async def test_middleware_includes_rate_limit_headers():
    """Test middleware includes rate limit headers in response."""
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from app.core.middleware.rate_limit import RateLimitMiddleware

    app = FastAPI()
    app.add_middleware(RateLimitMiddleware)

    @app.get("/test")
    async def test_endpoint():
        return {"status": "ok"}

    client = TestClient(app)
    response = client.get("/test")

    assert "X-RateLimit-Limit" in response.headers
    assert "X-RateLimit-Remaining" in response.headers
    assert "X-RateLimit-Reset" in response.headers


@pytest.mark.asyncio
async def test_middleware_skips_health_check():
    """Test middleware skips rate limiting for /health."""
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from app.core.middleware.rate_limit import RateLimitMiddleware

    app = FastAPI()
    app.add_middleware(RateLimitMiddleware)

    @app.get("/health")
    async def health():
        return {"status": "ok"}

    client = TestClient(app)

    # Make many requests to /health (should all succeed)
    for _ in range(150):
        response = client.get("/health")
        assert response.status_code == 200


@pytest.mark.asyncio
async def test_storage_reset():
    """Test storage reset functionality."""
    storage = RateLimitStorage()
    key = "test_reset"

    # Increment counter
    count = await storage.increment(key, window=60)
    assert count == 1

    # Reset
    await storage.reset(key)

    # Should start from 1 again
    count = await storage.increment(key, window=60)
    assert count == 1


def test_different_endpoints_have_different_limits():
    """Test different endpoints have different rate limit configs."""
    from app.core.middleware.rate_limit import get_rate_limit_for_endpoint

    video_config = get_rate_limit_for_endpoint("/api/v1/videos/generate")
    login_config = get_rate_limit_for_endpoint("/api/v1/auth/login")
    general_config = get_rate_limit_for_endpoint("/api/v1/credits")

    # Video should be most restrictive (5/minute)
    assert video_config.requests == 5

    # Login should be moderate (10/minute)
    assert login_config.requests == 10

    # General should be most permissive (100/minute)
    assert general_config.requests == 100
