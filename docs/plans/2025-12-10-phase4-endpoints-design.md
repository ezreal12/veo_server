# Phase 4 FastAPI Endpoints Design Document

**Document Date**: 2025-12-10
**Phase**: Phase 4 - FastAPI Endpoints Implementation
**Status**: Design Finalized

---

## Executive Summary

Phase 4 defines the complete FastAPI endpoint structure for the VEO Server API. This document finalizes all 5 key architectural decisions and provides the blueprint for implementing RESTful endpoints that integrate with the 4 services developed in Phase 3.

**Design Scope**: Authentication, Credit Management, Video Management, Payment Processing
**Total Endpoints**: ~20 RESTful endpoints across 4 main resource groups
**Implementation Timeline**: 4 parallel agents, estimated 2-3 hours

---

## 1. Architecture Overview

### API Structure

```
FastAPI Application (main.py)
    ├── /api/v1/
    │   ├── auth/          (AuthService integration)
    │   ├── credits/       (CreditService integration)
    │   ├── videos/        (VideoService integration)
    │   └── payments/      (PaymentService integration)
    │
    ├── Middleware
    │   ├── Error Handler (Global exception handling)
    │   ├── Logging Middleware
    │   └── Rate Limiter (User-based)
    │
    ├── Dependencies
    │   ├── get_current_user (JWT validation)
    │   ├── get_db (AsyncSession injection)
    │   └── get_current_admin (Admin role check)
    │
    └── Core
        ├── Settings (configuration)
        ├── Database (connection pool)
        └── Security (JWT utilities)
```

### Request/Response Flow

```
Client Request
    ↓
Middleware (Logging, Rate Limiting, CORS)
    ↓
Route Handler (Request validation via Pydantic)
    ↓
Dependency Injection (get_current_user, get_db)
    ↓
Service Layer (Business logic)
    ↓
Database (SQLAlchemy ORM)
    ↓
Response (Pydantic schema serialization)
    ↓
Middleware (Error handling, serialization)
    ↓
Client Response
```

---

## 2. Design Decisions

### Decision 1: URL Structure (Selected: Option A)

**Standard RESTful API with versioning:**
```
Base URL: https://api.veo.example.com/api/v1

Authentication:
  POST   /api/v1/auth/register
  POST   /api/v1/auth/login
  POST   /api/v1/auth/refresh-token
  POST   /api/v1/auth/logout

Credits:
  GET    /api/v1/credits/balance
  POST   /api/v1/credits/deduct
  POST   /api/v1/credits/refund
  GET    /api/v1/credits/transactions

Videos:
  POST   /api/v1/videos
  GET    /api/v1/videos/{video_id}
  GET    /api/v1/videos
  DELETE /api/v1/videos/{video_id}

Payments:
  POST   /api/v1/payments
  GET    /api/v1/payments/{payment_id}
  GET    /api/v1/payments
  POST   /api/v1/payments/{payment_id}/refund
```

**Rationale**: Clear hierarchical structure, version management support, standard REST conventions, easy to scale.

---

### Decision 2: Error Response Format (Selected: Option A)

**Unified error response format:**

```python
# All error responses follow this schema
{
  "status_code": <int>,      # HTTP status code (400-599)
  "message": <str>,          # Human-readable error message
  "timestamp": <datetime>,   # ISO 8601 timestamp
  "details": <dict|null>     # Optional additional context
}
```

**Examples:**

```json
// 400 Bad Request - Invalid input
{
  "status_code": 400,
  "message": "Invalid email format",
  "timestamp": "2025-12-10T21:00:00Z",
  "details": {
    "field": "email",
    "received": "invalid-email",
    "expected": "valid@email.com"
  }
}

// 401 Unauthorized - Missing token
{
  "status_code": 401,
  "message": "Missing or invalid authorization token",
  "timestamp": "2025-12-10T21:00:00Z",
  "details": null
}

// 429 Too Many Requests - Rate limit exceeded
{
  "status_code": 429,
  "message": "Rate limit exceeded",
  "timestamp": "2025-12-10T21:00:00Z",
  "details": {
    "limit": 1000,
    "window": "1 hour",
    "retry_after": 3600
  }
}
```

**Rationale**: Predictable format, consistent across all endpoints, easy client-side error handling, built-in timestamp for debugging.

---

### Decision 3: Authentication & Authorization (Selected: Option A)

**Bearer Token authentication with JWT:**

```python
# Request header format
Authorization: Bearer <jwt_token>

# Token payload
{
  "sub": "<user_id>",        # Subject (user UUID)
  "role": "<user_role>",     # Role (user, premium, admin)
  "exp": <timestamp>,        # Expiration time
  "iat": <timestamp>         # Issued at
}
```

**Protected Endpoint Pattern:**

```python
from fastapi import Depends, HTTPException
from app.core.security import get_current_user

@app.get("/api/v1/credits/balance")
async def get_balance(
    user_id: UUID = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    service = CreditService(db)
    return await service.get_balance(user_id)
```

**Token Lifecycle**:
1. User registers → Create account
2. User logs in → Generate JWT token (15-minute expiry)
3. Token expires → Use refresh token to get new token
4. User logs out → Invalidate token (optional)

**Rationale**: REST standard, secure (HTTPS required), stateless, easy to scale, supports microservices.

---

### Decision 4: Video Processing (Selected: Option A)

**Immediate response + Background job pattern:**

```
User Request: POST /api/v1/videos
    ↓
Validation (VideoCreateRequest)
    ↓
Service: VideoService.create_video(user_id, req)
    ↓
DB: Insert Video (status=PENDING)
    ↓
Deduct credits from user
    ↓
Publish background job (Celery task)
    ↓
Return: VideoResponse (status=PENDING) ← IMMEDIATE RESPONSE
    ↓
[BACKGROUND PROCESS]
    ↓
Execute: celery_tasks.process_video(video_id)
    ↓
Call VEO API: stripe.PaymentIntent / VEO Webhook
    ↓
Update DB: VideoJob (progress_percentage, status)
    ↓
Update Video: status=PROCESSING/COMPLETED/FAILED
```

**Status Progression**:
```
PENDING → QUEUED → PROCESSING → COMPLETED
              ↓
            FAILED
              ↓
            CANCELLED
```

**Rationale**: Fast API response (great UX), asynchronous processing (scalable), user can check status via GET endpoint.

---

### Decision 5: Rate Limiting (Selected: Option A)

**User-based rate limiting with tiered limits:**

```python
# Rate limit configuration per user/endpoint
RATE_LIMITS = {
    "general": {
        "requests": 1000,
        "window_seconds": 3600      # 1000 req/hour
    },
    "payments": {
        "requests": 100,
        "window_seconds": 3600      # 100 req/hour
    },
    "videos:create": {
        "requests": 10,
        "window_seconds": 3600      # 10 req/hour
    }
}
```

**Rate Limit Header Response**:
```
HTTP/1.1 200 OK
X-RateLimit-Limit: 1000
X-RateLimit-Remaining: 999
X-RateLimit-Reset: 1702316400
```

**Rate Limit Exceeded Response**:
```json
HTTP/1.1 429 Too Many Requests

{
  "status_code": 429,
  "message": "Rate limit exceeded",
  "details": {
    "limit": 1000,
    "window_seconds": 3600,
    "retry_after": 3600
  }
}
```

**Implementation**: Redis for distributed rate limiting (or in-memory for single-server deployment).

**Rationale**: Fair resource allocation, prevents API abuse, enables premium tier differentiation.

---

## 3. Endpoint Specifications

### Authentication Endpoints

#### 1. Register User
```
POST /api/v1/auth/register
Content-Type: application/json

Request:
{
  "email": "user@example.com",
  "username": "john_doe",
  "password": "SecurePassword123!",
  "first_name": "John",           # Optional
  "last_name": "Doe"              # Optional
}

Response (201 Created):
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "email": "user@example.com",
  "username": "john_doe",
  "first_name": "John",
  "last_name": "Doe",
  "role": "user",
  "is_email_verified": false,
  "created_at": "2025-12-10T21:00:00Z"
}

Error (400):
{
  "status_code": 400,
  "message": "Email already registered",
  "details": {"field": "email"}
}

Error (422):
{
  "status_code": 422,
  "message": "Password must be at least 8 characters",
  "details": {"field": "password"}
}
```

#### 2. Login
```
POST /api/v1/auth/login
Content-Type: application/json

Request:
{
  "email": "user@example.com",
  "password": "SecurePassword123!"
}

Response (200 OK):
{
  "access_token": "eyJhbGciOiJIUzI1NiIs...",
  "token_type": "bearer",
  "expires_in": 900,             # 15 minutes
  "user_id": "550e8400-e29b-41d4-a716-446655440000"
}

Error (401):
{
  "status_code": 401,
  "message": "Invalid email or password",
  "details": null
}
```

#### 3. Refresh Token
```
POST /api/v1/auth/refresh-token
Authorization: Bearer <refresh_token>

Response (200 OK):
{
  "access_token": "eyJhbGciOiJIUzI1NiIs...",
  "token_type": "bearer",
  "expires_in": 900
}

Error (401):
{
  "status_code": 401,
  "message": "Invalid or expired refresh token",
  "details": null
}
```

---

### Credit Management Endpoints

#### 1. Get Balance
```
GET /api/v1/credits/balance
Authorization: Bearer <token>

Response (200 OK):
{
  "user_id": "550e8400-e29b-41d4-a716-446655440000",
  "total_purchased": 10000,
  "total_spent": 2500,
  "total_refunded": 500,
  "current_balance": 7200,       # 10000 - 2500 + 500
  "reserved_credits": 0,
  "updated_at": "2025-12-10T21:00:00Z"
}
```

#### 2. Get Transactions (Paginated)
```
GET /api/v1/credits/transactions?page=1&limit=20
Authorization: Bearer <token>

Response (200 OK):
{
  "transactions": [
    {
      "id": "550e8400-e29b-41d4-a716-446655440000",
      "user_id": "550e8400-e29b-41d4-a716-446655440000",
      "amount": 1000,
      "type": "deduct",
      "reason": "Video creation",
      "reference_id": "video-123",
      "reference_type": "video",
      "created_at": "2025-12-10T20:00:00Z"
    }
  ],
  "total": 45,
  "page": 1,
  "page_size": 20,
  "total_pages": 3
}
```

---

### Video Management Endpoints

#### 1. Create Video
```
POST /api/v1/videos
Authorization: Bearer <token>
Content-Type: application/json

Request:
{
  "title": "Amazing AI Video",
  "prompt": "A futuristic city at sunset with flying cars...",
  "model": "veo-2",
  "resolution": "1080p",
  "credit_cost": 500              # Optional, default from config
}

Response (201 Created):
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "user_id": "550e8400-e29b-41d4-a716-446655440000",
  "title": "Amazing AI Video",
  "prompt": "A futuristic city at sunset with flying cars...",
  "model": "veo-2",
  "resolution": "1080p",
  "status": "pending",            # ← IMMEDIATELY PENDING
  "credit_cost": 500,
  "view_count": 0,
  "download_count": 0,
  "created_at": "2025-12-10T21:00:00Z",
  "s3_key": null                  # Will be populated after processing
}

Error (402 Payment Required):
{
  "status_code": 402,
  "message": "Insufficient credits",
  "details": {
    "required": 500,
    "available": 200
  }
}

Error (429):
{
  "status_code": 429,
  "message": "Rate limit exceeded for video creation",
  "details": {
    "limit": 10,
    "window_seconds": 3600,
    "retry_after": 1800
  }
}
```

#### 2. Get Video
```
GET /api/v1/videos/{video_id}
Authorization: Bearer <token>

Response (200 OK):
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "user_id": "550e8400-e29b-41d4-a716-446655440000",
  "title": "Amazing AI Video",
  "prompt": "A futuristic city at sunset...",
  "model": "veo-2",
  "resolution": "1080p",
  "status": "completed",           # Status may have changed
  "credit_cost": 500,
  "view_count": 5,
  "download_count": 2,
  "created_at": "2025-12-10T21:00:00Z",
  "s3_key": "videos/user-123/video-456.mp4",
  "s3_url": "https://veo-media.s3.amazonaws.com/..."
}

Error (404):
{
  "status_code": 404,
  "message": "Video not found",
  "details": null
}
```

#### 3. List Videos (Paginated)
```
GET /api/v1/videos?page=1&limit=20&status=completed
Authorization: Bearer <token>

Response (200 OK):
{
  "videos": [
    {
      "id": "550e8400-e29b-41d4-a716-446655440000",
      "title": "Amazing AI Video",
      "status": "completed",
      "created_at": "2025-12-10T21:00:00Z",
      ...
    }
  ],
  "total": 150,
  "page": 1,
  "page_size": 20,
  "total_pages": 8
}
```

#### 4. Cancel Video
```
DELETE /api/v1/videos/{video_id}
Authorization: Bearer <token>

Response (200 OK):
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "cancelled",
  "message": "Video cancelled successfully"
}

Error (409):
{
  "status_code": 409,
  "message": "Cannot cancel video in current state",
  "details": {
    "current_status": "completed",
    "allowed_statuses": ["pending", "queued"]
  }
}
```

---

### Payment Endpoints

#### 1. Create Payment
```
POST /api/v1/payments
Authorization: Bearer <token>
Content-Type: application/json

Request:
{
  "amount_usd": 99.99,
  "credit_amount": 50000,
  "payment_method": "card"         # or "paypal", "crypto"
}

Response (201 Created):
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "user_id": "550e8400-e29b-41d4-a716-446655440000",
  "amount_usd": "99.99",
  "credit_amount": 50000,
  "status": "pending",
  "stripe_payment_intent_id": "pi_1234567890",
  "created_at": "2025-12-10T21:00:00Z"
}

Error (400):
{
  "status_code": 400,
  "message": "Invalid payment amount",
  "details": {"field": "amount_usd", "message": "Must be greater than 0"}
}

Error (503):
{
  "status_code": 503,
  "message": "Payment processor temporarily unavailable",
  "details": null
}
```

#### 2. List Payments (Paginated)
```
GET /api/v1/payments?page=1&limit=20&status=completed
Authorization: Bearer <token>

Response (200 OK):
{
  "items": [
    {
      "id": "550e8400-e29b-41d4-a716-446655440000",
      "amount_usd": "99.99",
      "status": "completed",
      "created_at": "2025-12-10T21:00:00Z",
      ...
    }
  ],
  "page": 1,
  "limit": 20,
  "total": 45,
  "total_pages": 3
}
```

#### 3. Request Refund
```
POST /api/v1/payments/{payment_id}/refund
Authorization: Bearer <token>
Content-Type: application/json

Request:
{
  "requested_amount_usd": "99.99",
  "reason": "duplicate_charge",
  "description": "Accidentally charged twice"
}

Response (201 Created):
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "payment_id": "550e8400-e29b-41d4-a716-446655440001",
  "requested_amount_usd": "99.99",
  "reason": "duplicate_charge",
  "status": "pending",
  "created_at": "2025-12-10T21:00:00Z"
}

Error (409):
{
  "status_code": 409,
  "message": "Cannot request refund for payment in current state",
  "details": {
    "current_status": "pending",
    "allowed_statuses": ["completed"]
  }
}
```

---

## 4. Middleware & Utilities

### Global Error Handler

```python
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Convert all exceptions to ErrorResponse format"""

    # Custom exceptions
    if isinstance(exc, ValidationError):
        return JSONResponse(
            status_code=400,
            content={
                "status_code": 400,
                "message": "Validation error",
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "details": exc.details
            }
        )

    # Generic exception
    return JSONResponse(
        status_code=500,
        content={
            "status_code": 500,
            "message": "Internal server error",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "details": None
        }
    )
```

### Rate Limiting Middleware

```python
class RateLimitMiddleware:
    """User-based rate limiting using Redis"""

    RATE_LIMITS = {
        "general": (1000, 3600),           # 1000/hour
        "payments": (100, 3600),            # 100/hour
        "videos:create": (10, 3600)         # 10/hour
    }

    async def __call__(self, request: Request, call_next):
        user_id = request.state.user_id  # From JWT token
        endpoint = request.url.path

        # Check rate limit
        current_count = await redis.incr(f"rate_limit:{user_id}:{endpoint}")

        if current_count > limit:
            return JSONResponse(
                status_code=429,
                content={...}
            )

        return await call_next(request)
```

### Dependency: get_current_user

```python
async def get_current_user(
    authorization: str = Header(...)
) -> UUID:
    """Extract and validate JWT token"""

    try:
        token = authorization.replace("Bearer ", "")
        payload = jwt.decode(token, settings.JWT_SECRET_KEY)
        user_id = UUID(payload["sub"])
        return user_id
    except:
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired token"
        )
```

---

## 5. Implementation Plan Summary

### Task 1: Authentication Endpoints
- Register, Login, Refresh Token
- JWT token generation and validation
- Error handling for duplicate users

### Task 2: Credit Management Endpoints
- Get balance, Get transactions
- Pagination implementation
- Credit deduction integration with VideoService

### Task 3: Video Management Endpoints
- Create, Get, List, Cancel
- Background job publishing for video processing
- Status tracking and polling

### Task 4: Payment Endpoints
- Create payment, List payments, Request refund
- Stripe integration
- Error handling for payment failures

### Task 5: Integration & Testing
- All endpoints integration test
- Rate limiting verification
- Error handling validation
- Full API test suite

---

## 6. Technology Stack

**Framework**: FastAPI 0.104+
**ASGI Server**: Uvicorn (development), Gunicorn (production)
**Authentication**: JWT (PyJWT)
**Async Tasks**: Celery + Redis or APScheduler
**Rate Limiting**: Redis or in-memory cache
**Testing**: pytest + pytest-asyncio
**API Documentation**: FastAPI auto-generated (Swagger UI)

---

## Next Steps

1. ✅ Design finalized (this document)
2. → Detailed implementation plan (writing-plans skill)
3. → Parallel endpoint implementation (dispatching-parallel-agents)
4. → Full integration testing (verification-before-completion)
5. → DevTools MCP testing for frontend integration (devtools-mcp-testing)

---

**Design Status**: ✅ **FINALIZED AND APPROVED**
**Ready for**: Detailed implementation planning
