# Rate Limiting Middleware

## Overview

The Rate Limiting Middleware protects API endpoints from abuse by limiting the number of requests per user within a time window.

## Configuration

Rate limits are configured in `.env` or `app/core/config.py`:

```env
RATE_LIMIT_GENERAL=100/minute        # General API endpoints
RATE_LIMIT_LOGIN=10/minute           # Login/register endpoints
RATE_LIMIT_VIDEO_GENERATION=5/minute # Video generation endpoint
RATE_LIMIT_ADMIN=50/minute           # Admin endpoints
ENABLE_RATE_LIMITING=true            # Enable/disable globally
```

## Endpoint-Specific Limits

| Endpoint Pattern | Rate Limit | Reason |
|-----------------|------------|--------|
| `/api/v1/videos/generate` | 5/minute | High resource usage |
| `/api/v1/auth/login` | 10/minute | Prevent brute force |
| `/api/v1/auth/register` | 10/minute | Prevent spam |
| `/admin/*` | 50/minute | Admin operations |
| All others | 100/minute | General protection |
| `/health` | Unlimited | Health checks |

## Response Headers

Every response includes rate limit information:

- `X-RateLimit-Limit`: Maximum requests allowed
- `X-RateLimit-Remaining`: Requests remaining in window
- `X-RateLimit-Reset`: Window duration in seconds

## 429 Response Format

When rate limit is exceeded:

```json
{
  "detail": "Rate limit exceeded. Maximum 100 requests per 60 seconds.",
  "error_code": "RATE_LIMIT_EXCEEDED"
}
```

## Storage Backend

- **Production**: Redis (distributed, shared across instances)
- **Development**: In-memory (single instance only)

## Testing

```bash
# Run all rate limiting tests
pytest tests/unit/middleware/test_rate_limit.py -v

# Run integration tests
pytest tests/integration/test_rate_limiting.py -v
```

## Disabling Rate Limiting

Set `ENABLE_RATE_LIMITING=false` in `.env` to disable globally.

## Architecture

### Components

1. **RateLimitStorage**: Backend storage (Redis or in-memory)
2. **parse_rate_limit()**: Parses rate limit strings (e.g., "100/minute")
3. **get_rate_limit_for_endpoint()**: Returns config for specific endpoints
4. **RateLimitMiddleware**: FastAPI middleware class

### Flow

```
Request → Middleware → Check user ID → Get rate config → Increment counter
         ↓
         Check limit → 429 if exceeded → Return response
         ↓
         Process request → Add headers → Return response
```

## Implementation Details

- Token bucket algorithm (counter + expiry)
- User identification: authenticated (user ID) > unauthenticated (IP)
- Async/await throughout
- Thread-safe in-memory storage with asyncio.Lock
- Redis pipeline for atomic increment + expiry
