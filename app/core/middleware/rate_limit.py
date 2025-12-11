"""
Rate limiting middleware for FastAPI.
Implements per-user, per-endpoint rate limits using Redis or in-memory storage.
"""
import asyncio
import time
from typing import Optional, Dict, Tuple
from dataclasses import dataclass

import redis.asyncio as redis
from starlette.middleware.base import BaseHTTPMiddleware
from fastapi import Request
from fastapi.responses import JSONResponse

from app.core.config import settings


@dataclass
class RateLimitConfig:
    """Configuration for rate limit rules."""

    requests: int  # Number of requests allowed
    window: int  # Time window in seconds


class RateLimitStorage:
    """
    Storage backend for rate limiting.
    Supports Redis (distributed) and in-memory (development) backends.
    """

    def __init__(self, redis_client: Optional[redis.Redis] = None):
        """
        Initialize storage backend.

        Args:
            redis_client: Optional Redis client. If None, uses in-memory storage.
        """
        self.redis_client = redis_client
        self._memory_store: Dict[str, Tuple[int, float]] = {}
        self._lock = asyncio.Lock()

    async def increment(self, key: str, window: int) -> int:
        """
        Increment counter for key and return current count.

        Args:
            key: Unique key for rate limit (e.g., "user123:videos")
            window: Time window in seconds

        Returns:
            Current count within the window
        """
        if self.redis_client:
            return await self._increment_redis(key, window)
        else:
            return await self._increment_memory(key, window)

    async def _increment_redis(self, key: str, window: int) -> int:
        """Increment using Redis backend."""
        pipe = self.redis_client.pipeline()
        pipe.incr(key)
        pipe.expire(key, window)
        results = await pipe.execute()
        return results[0]

    async def _increment_memory(self, key: str, window: int) -> int:
        """Increment using in-memory backend."""
        async with self._lock:
            now = time.time()

            if key in self._memory_store:
                count, expiry = self._memory_store[key]

                # Check if expired
                if now > expiry:
                    # Reset counter
                    self._memory_store[key] = (1, now + window)
                    return 1
                else:
                    # Increment counter
                    self._memory_store[key] = (count + 1, expiry)
                    return count + 1
            else:
                # New key
                self._memory_store[key] = (1, now + window)
                return 1

    async def reset(self, key: str) -> None:
        """Reset counter for key (used in testing)."""
        if self.redis_client:
            await self.redis_client.delete(key)
        else:
            async with self._lock:
                if key in self._memory_store:
                    del self._memory_store[key]


def parse_rate_limit(rate_string: str) -> RateLimitConfig:
    """
    Parse rate limit string (e.g., "100/minute") into config.

    Args:
        rate_string: String in format "<requests>/<unit>"
                    where unit is "second", "minute", or "hour"

    Returns:
        RateLimitConfig with requests and window in seconds

    Raises:
        ValueError: If format is invalid
    """
    try:
        requests_str, unit = rate_string.split("/")
        requests = int(requests_str)

        unit_to_seconds = {
            "second": 1,
            "minute": 60,
            "hour": 3600,
        }

        if unit not in unit_to_seconds:
            raise ValueError(f"Invalid unit: {unit}")

        window = unit_to_seconds[unit]
        return RateLimitConfig(requests=requests, window=window)

    except (ValueError, AttributeError) as e:
        raise ValueError(f"Invalid rate limit format: {rate_string}") from e


def get_rate_limit_for_endpoint(path: str) -> RateLimitConfig:
    """
    Get rate limit configuration for specific endpoint.

    Args:
        path: Request path (e.g., "/api/v1/videos/generate")

    Returns:
        RateLimitConfig for the endpoint
    """
    # Video generation endpoints - most restrictive
    if "/videos/generate" in path:
        return parse_rate_limit(settings.RATE_LIMIT_VIDEO_GENERATION)

    # Authentication endpoints
    if "/auth/login" in path or "/auth/register" in path:
        return parse_rate_limit(settings.RATE_LIMIT_LOGIN)

    # Admin endpoints
    if "/admin/" in path:
        return parse_rate_limit(settings.RATE_LIMIT_ADMIN)

    # General endpoints (default)
    return parse_rate_limit(settings.RATE_LIMIT_GENERAL)


class RateLimitMiddleware(BaseHTTPMiddleware):
    """
    Middleware for rate limiting requests.

    Limits requests per user per endpoint based on configuration.
    Returns 429 Too Many Requests when limit is exceeded.
    """

    def __init__(self, app, redis_client: Optional[redis.Redis] = None):
        """
        Initialize rate limit middleware.

        Args:
            app: FastAPI application
            redis_client: Optional Redis client for distributed rate limiting
        """
        super().__init__(app)
        self.storage = RateLimitStorage(redis_client)
        self.enabled = settings.ENABLE_RATE_LIMITING

    async def dispatch(self, request: Request, call_next):
        """
        Process request and apply rate limiting.

        Args:
            request: Incoming request
            call_next: Next middleware/endpoint handler

        Returns:
            Response (429 if rate limited, otherwise normal response)
        """
        # Skip rate limiting if disabled
        if not self.enabled:
            return await call_next(request)

        # Skip rate limiting for health check
        if request.url.path == "/health":
            return await call_next(request)

        # Get user identifier (IP address or user ID from auth)
        user_id = self._get_user_identifier(request)

        # Get rate limit config for this endpoint
        rate_config = get_rate_limit_for_endpoint(request.url.path)

        # Create rate limit key
        rate_key = f"rate_limit:{user_id}:{request.url.path}"

        # Check and increment rate limit
        current_count = await self.storage.increment(rate_key, rate_config.window)

        # Add rate limit headers
        headers = {
            "X-RateLimit-Limit": str(rate_config.requests),
            "X-RateLimit-Remaining": str(max(0, rate_config.requests - current_count)),
            "X-RateLimit-Reset": str(rate_config.window),
        }

        # Check if limit exceeded
        if current_count > rate_config.requests:
            limit_msg = (
                f"Rate limit exceeded. Maximum {rate_config.requests} requests "
                f"per {rate_config.window} seconds."
            )
            return JSONResponse(
                status_code=429,
                content={"detail": limit_msg, "error_code": "RATE_LIMIT_EXCEEDED"},
                headers=headers,
            )

        # Process request
        response = await call_next(request)

        # Add rate limit headers to response
        for key, value in headers.items():
            response.headers[key] = value

        return response

    def _get_user_identifier(self, request: Request) -> str:
        """
        Get unique identifier for user (for rate limiting).

        Args:
            request: Incoming request

        Returns:
            User identifier (user ID if authenticated, IP otherwise)
        """
        # Try to get authenticated user ID
        if hasattr(request.state, "user") and request.state.user:
            return f"user_{request.state.user.id}"

        # Fallback to IP address
        client_ip = request.client.host if request.client else "unknown"
        return f"ip_{client_ip}"
