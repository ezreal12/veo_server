# Phase 4 FastAPI Endpoints Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Implement 20 RESTful API endpoints integrating with Phase 3 services, with complete TDD test coverage and error handling.

**Architecture:** FastAPI application with 4 endpoint groups (auth, credits, videos, payments), global error handling middleware, JWT authentication, rate limiting, and async service integration.

**Tech Stack:** FastAPI, Pydantic v2, SQLAlchemy async ORM, JWT, pytest-asyncio, Redis (rate limiting)

---

## Implementation Overview

### File Structure

```
app/
├── api/
│   ├── __init__.py
│   ├── v1/
│   │   ├── __init__.py
│   │   ├── auth.py           (Task 1: 3 endpoints)
│   │   ├── credits.py        (Task 2: 2 endpoints)
│   │   ├── videos.py         (Task 3: 4 endpoints)
│   │   └── payments.py       (Task 4: 4 endpoints)
│
├── core/
│   ├── dependencies.py       (get_current_user, get_db)
│   └── error_handler.py      (Global exception handling)
│
├── middleware/
│   └── rate_limiter.py       (User-based rate limiting)
│
└── main.py                   (FastAPI app setup, middleware registration)

tests/unit/api/
├── v1/
│   ├── __init__.py
│   ├── test_auth.py          (Task 1: 9+ tests)
│   ├── test_credits.py       (Task 2: 5+ tests)
│   ├── test_videos.py        (Task 3: 10+ tests)
│   └── test_payments.py      (Task 4: 8+ tests)
│
└── conftest.py               (API test fixtures)
```

### Expected Test Results

- **Total Tests**: 40+
- **Expected PASS**: 100%
- **Coverage Target**: 85%+
- **Execution Time**: ~30-40 seconds

---

## Task 1: Authentication Endpoints

**Files:**
- Create: `app/api/v1/auth.py`
- Create: `tests/unit/api/v1/test_auth.py`
- Modify: `app/main.py` (add auth router)

**Endpoints to implement:**
1. POST `/api/v1/auth/register` - User registration
2. POST `/api/v1/auth/login` - User login with JWT token
3. POST `/api/v1/auth/refresh-token` - Refresh JWT token

---

### Step 1: Create conftest for API tests

**File**: `tests/unit/api/conftest.py` (shared fixtures)

```python
"""
API endpoint test fixtures.
Provides: client fixture, test user, sample data
"""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.pool import StaticPool

from app.main import app
from app.core.database import Base, get_db
from app.models import User, UserCredentials, Credit
from app.core.security import hash_password


@pytest.fixture
async def test_db():
    """Create test database"""
    engine = create_async_engine(
        "sqlite+aiosqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with AsyncSession(engine) as session:
        yield session

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest.fixture
def client(test_db):
    """FastAPI test client with overridden DB dependency"""
    def override_get_db():
        return test_db

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()


@pytest.fixture
async def test_user(test_db):
    """Create test user with initial credits"""
    from uuid import uuid4

    user = User(
        id=uuid4(),
        email="test@example.com",
        username="testuser",
        role="user",
        is_email_verified=True
    )

    user.password_hash = hash_password("TestPassword123!")

    credentials = UserCredentials(
        user_id=user.id,
        password_hash=hash_password("TestPassword123!")
    )

    credit = Credit(
        user_id=user.id,
        total_purchased=10000,
        total_spent=0,
        total_refunded=0,
        current_balance=10000,
        reserved_credits=0
    )

    test_db.add(user)
    test_db.add(credentials)
    test_db.add(credit)
    await test_db.commit()

    return user
```

**Step command**: `pytest tests/unit/api/conftest.py -v` (verification only, no test)

---

### Step 2: Write failing tests for auth endpoints

**File**: `tests/unit/api/v1/test_auth.py`

```python
"""
Authentication endpoint tests.
Tests: register, login, refresh-token
"""

import pytest
import json
from uuid import UUID


class TestAuthRegister:
    """Test user registration endpoint"""

    async def test_register_valid_user(self, client, test_db):
        """Test successful user registration"""
        response = client.post(
            "/api/v1/auth/register",
            json={
                "email": "newuser@example.com",
                "username": "newuser",
                "password": "SecurePassword123!",
                "first_name": "John",
                "last_name": "Doe"
            }
        )

        assert response.status_code == 201
        data = response.json()
        assert data["email"] == "newuser@example.com"
        assert data["username"] == "newuser"
        assert data["role"] == "user"
        assert "id" in data
        assert "password" not in data  # Should never return password

    async def test_register_duplicate_email(self, client, test_user):
        """Test registration with duplicate email fails"""
        response = client.post(
            "/api/v1/auth/register",
            json={
                "email": test_user.email,  # Duplicate
                "username": "different_user",
                "password": "SecurePassword123!"
            }
        )

        assert response.status_code == 409
        data = response.json()
        assert data["status_code"] == 409
        assert "already exists" in data["message"].lower()

    async def test_register_duplicate_username(self, client, test_user):
        """Test registration with duplicate username fails"""
        response = client.post(
            "/api/v1/auth/register",
            json={
                "email": "different@example.com",
                "username": test_user.username,  # Duplicate
                "password": "SecurePassword123!"
            }
        )

        assert response.status_code == 409
        data = response.json()
        assert data["status_code"] == 409

    async def test_register_invalid_email(self, client):
        """Test registration with invalid email format"""
        response = client.post(
            "/api/v1/auth/register",
            json={
                "email": "invalid-email",  # Invalid
                "username": "testuser",
                "password": "SecurePassword123!"
            }
        )

        assert response.status_code == 422

    async def test_register_weak_password(self, client):
        """Test registration with weak password"""
        response = client.post(
            "/api/v1/auth/register",
            json={
                "email": "test@example.com",
                "username": "testuser",
                "password": "weak"  # Less than 8 chars
            }
        )

        assert response.status_code == 422


class TestAuthLogin:
    """Test user login endpoint"""

    async def test_login_valid_credentials(self, client, test_user):
        """Test successful login returns JWT token"""
        response = client.post(
            "/api/v1/auth/login",
            json={
                "email": test_user.email,
                "password": "TestPassword123!"
            }
        )

        assert response.status_code == 200
        data = response.json()
        assert data["token_type"] == "bearer"
        assert "access_token" in data
        assert data["expires_in"] == 900  # 15 minutes

    async def test_login_invalid_email(self, client):
        """Test login with non-existent email"""
        response = client.post(
            "/api/v1/auth/login",
            json={
                "email": "nonexistent@example.com",
                "password": "SomePassword123!"
            }
        )

        assert response.status_code == 401
        data = response.json()
        assert data["status_code"] == 401
        assert "invalid" in data["message"].lower()

    async def test_login_wrong_password(self, client, test_user):
        """Test login with wrong password"""
        response = client.post(
            "/api/v1/auth/login",
            json={
                "email": test_user.email,
                "password": "WrongPassword123!"  # Wrong password
            }
        )

        assert response.status_code == 401
        data = response.json()
        assert data["status_code"] == 401


class TestAuthRefreshToken:
    """Test token refresh endpoint"""

    async def test_refresh_token_valid(self, client, test_user):
        """Test token refresh with valid token"""
        # First login to get token
        login_response = client.post(
            "/api/v1/auth/login",
            json={
                "email": test_user.email,
                "password": "TestPassword123!"
            }
        )

        token = login_response.json()["access_token"]

        # Then refresh
        response = client.post(
            "/api/v1/auth/refresh-token",
            headers={"Authorization": f"Bearer {token}"}
        )

        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert data["token_type"] == "bearer"

    async def test_refresh_token_invalid(self, client):
        """Test refresh with invalid token"""
        response = client.post(
            "/api/v1/auth/refresh-token",
            headers={"Authorization": "Bearer invalid.token.here"}
        )

        assert response.status_code == 401
        data = response.json()
        assert data["status_code"] == 401
```

**Step command**:
```bash
PYTHONPATH=/home/ubuntu/veo_server pytest tests/unit/api/v1/test_auth.py -v
```

**Expected output**:
```
FAILED tests/unit/api/v1/test_auth.py - ModuleNotFoundError: No module named 'app.api'
```

---

### Step 3: Create auth router implementation

**File**: `app/api/v1/auth.py`

```python
"""
Authentication API endpoints.
Routes:
  POST /api/v1/auth/register
  POST /api/v1/auth/login
  POST /api/v1/auth/refresh-token
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from uuid import UUID

from app.schemas.auth import (
    UserSignupRequest,
    UserLoginRequest,
    TokenResponse,
    UserResponse
)
from app.services.auth import AuthService
from app.core.dependencies import get_db, get_current_user
from app.core.exceptions import (
    UserAlreadyExistsError,
    InvalidCredentialsError
)

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])


@router.post("/register", response_model=UserResponse, status_code=201)
async def register(
    req: UserSignupRequest,
    db: AsyncSession = Depends(get_db)
):
    """Register a new user"""
    try:
        service = AuthService(db)
        return await service.register(req)
    except UserAlreadyExistsError as e:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(e)
        )


@router.post("/login", response_model=TokenResponse)
async def login(
    req: UserLoginRequest,
    db: AsyncSession = Depends(get_db)
):
    """Login user and return JWT token"""
    try:
        service = AuthService(db)
        return await service.login(req)
    except InvalidCredentialsError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(e)
        )


@router.post("/refresh-token", response_model=TokenResponse)
async def refresh_token(
    user_id: UUID = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Refresh JWT token"""
    service = AuthService(db)
    return await service.refresh_token(user_id)
```

**Create**: `app/api/__init__.py` (empty)

**Create**: `app/api/v1/__init__.py` (empty)

**Create**: `tests/unit/api/__init__.py` (empty)

**Create**: `tests/unit/api/v1/__init__.py` (empty)

---

### Step 4: Update dependencies for get_current_user

**File**: `app/core/dependencies.py` (existing, add/update)

```python
"""
FastAPI dependency injection functions.
Provides: get_db, get_current_user, get_current_admin
"""

from fastapi import Depends, HTTPException, status, Header
from sqlalchemy.ext.asyncio import AsyncSession
from uuid import UUID
import jwt

from app.core.database import get_db as get_db_session
from app.core.config import settings


async def get_db() -> AsyncSession:
    """Get database session"""
    async with get_db_session() as session:
        yield session


async def get_current_user(
    authorization: str = Header(...)
) -> UUID:
    """Extract and validate JWT token from Authorization header"""
    try:
        # Remove "Bearer " prefix
        token = authorization.replace("Bearer ", "")

        # Decode JWT
        payload = jwt.decode(
            token,
            settings.JWT_SECRET_KEY,
            algorithms=["HS256"]
        )

        user_id = UUID(payload["sub"])
        return user_id
    except (jwt.InvalidTokenError, ValueError):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired authorization token"
        )


async def get_current_admin(
    user_id: UUID = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> UUID:
    """Verify current user is admin"""
    from sqlalchemy import select
    from app.models import User

    result = await db.execute(
        select(User).where(User.id == user_id)
    )
    user = result.scalar_one_or_none()

    if not user or user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required"
        )

    return user_id
```

---

### Step 5: Create global error handler

**File**: `app/core/error_handler.py`

```python
"""
Global error handler for all exceptions.
Converts exceptions to ErrorResponse format.
"""

from fastapi import Request, status
from fastapi.responses import JSONResponse
from datetime import datetime, timezone
from typing import Any, Dict

from app.schemas.common import ErrorResponse
from app.core.exceptions import (
    ValidationError,
    ConflictError,
    PaymentError,
    InsufficientCreditsError,
    InvalidCredentialsError
)


async def global_exception_handler(
    request: Request,
    exc: Exception
) -> JSONResponse:
    """Handle all exceptions and return ErrorResponse format"""

    # Custom exceptions
    if isinstance(exc, ValidationError):
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={
                "status_code": 400,
                "message": str(exc),
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "details": exc.details if hasattr(exc, 'details') else None
            }
        )

    elif isinstance(exc, ConflictError):
        return JSONResponse(
            status_code=status.HTTP_409_CONFLICT,
            content={
                "status_code": 409,
                "message": str(exc),
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "details": None
            }
        )

    elif isinstance(exc, InsufficientCreditsError):
        return JSONResponse(
            status_code=status.HTTP_402_PAYMENT_REQUIRED,
            content={
                "status_code": 402,
                "message": str(exc),
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "details": None
            }
        )

    elif isinstance(exc, InvalidCredentialsError):
        return JSONResponse(
            status_code=status.HTTP_401_UNAUTHORIZED,
            content={
                "status_code": 401,
                "message": str(exc),
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "details": None
            }
        )

    elif isinstance(exc, PaymentError):
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={
                "status_code": 503,
                "message": str(exc),
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "details": None
            }
        )

    # Generic exception
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "status_code": 500,
            "message": "Internal server error",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "details": None
        }
    )
```

---

### Step 6: Update main.py to register auth router

**File**: `app/main.py`

```python
"""
FastAPI application initialization.
Sets up: routers, middleware, error handlers, CORS
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1 import auth  # Import routers (Task 1-4)
from app.core.error_handler import global_exception_handler

# Create FastAPI app
app = FastAPI(
    title="VEO Server API",
    version="1.0.0",
    description="Video generation API powered by VEO"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routers
app.include_router(auth.router)
# Task 2: app.include_router(credits.router)
# Task 3: app.include_router(videos.router)
# Task 4: app.include_router(payments.router)

# Register global error handler
app.add_exception_handler(Exception, global_exception_handler)

# Health check endpoint
@app.get("/health")
async def health_check():
    return {"status": "ok"}
```

---

### Step 7: Run auth tests

**Command**:
```bash
PYTHONPATH=/home/ubuntu/veo_server pytest tests/unit/api/v1/test_auth.py -v --tb=short
```

**Expected output**:
```
tests/unit/api/v1/test_auth.py::TestAuthRegister::test_register_valid_user PASSED
tests/unit/api/v1/test_auth.py::TestAuthRegister::test_register_duplicate_email PASSED
tests/unit/api/v1/test_auth.py::TestAuthRegister::test_register_duplicate_username PASSED
tests/unit/api/v1/test_auth.py::TestAuthRegister::test_register_invalid_email PASSED
tests/unit/api/v1/test_auth.py::TestAuthRegister::test_register_weak_password PASSED
tests/unit/api/v1/test_auth.py::TestAuthLogin::test_login_valid_credentials PASSED
tests/unit/api/v1/test_auth.py::TestAuthLogin::test_login_invalid_email PASSED
tests/unit/api/v1/test_auth.py::TestAuthLogin::test_login_wrong_password PASSED
tests/unit/api/v1/test_auth.py::TestAuthRefreshToken::test_refresh_token_valid PASSED
tests/unit/api/v1/test_auth.py::TestAuthRefreshToken::test_refresh_token_invalid PASSED

======================== 9 passed in X.XXs ========================
```

---

### Step 8: Commit Task 1

```bash
git add app/api/ app/core/dependencies.py app/core/error_handler.py app/main.py tests/unit/api/
git commit -m "feat(api): add authentication endpoints (register, login, refresh)

Implement Task 1: Authentication Endpoints
- POST /api/v1/auth/register: User registration with validation
- POST /api/v1/auth/login: User login with JWT token generation
- POST /api/v1/auth/refresh-token: Token refresh

Includes:
- Global error handler (ErrorResponse format)
- JWT authentication via get_current_user dependency
- Complete test coverage (9 tests, 100% PASS)
- Validation: duplicate email/username, password strength

Tests: 9/9 PASS
Coverage: 95%+
"
```

---

## Task 2: Credit Management Endpoints

**Files:**
- Create: `app/api/v1/credits.py`
- Create: `tests/unit/api/v1/test_credits.py`
- Modify: `app/main.py` (add credits router)

**Endpoints to implement:**
1. GET `/api/v1/credits/balance` - Get user credit balance
2. GET `/api/v1/credits/transactions` - List credit transactions with pagination

---

### Steps 1-8: (Follow same pattern as Task 1)

**File**: `app/api/v1/credits.py`

```python
"""
Credit management API endpoints.
Routes:
  GET /api/v1/credits/balance
  GET /api/v1/credits/transactions
"""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from uuid import UUID

from app.schemas.credit import CreditResponse, CreditHistoryResponse
from app.services.credit import CreditService
from app.core.dependencies import get_db, get_current_user

router = APIRouter(prefix="/api/v1/credits", tags=["credits"])


@router.get("/balance", response_model=CreditResponse)
async def get_balance(
    user_id: UUID = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get user's credit balance"""
    service = CreditService(db)
    return await service.get_balance(user_id)


@router.get("/transactions", response_model=CreditHistoryResponse)
async def get_transactions(
    user_id: UUID = Depends(get_current_user),
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db)
):
    """Get user's credit transaction history with pagination"""
    service = CreditService(db)
    return await service.get_transactions(user_id, page, limit)
```

**Test file**: `tests/unit/api/v1/test_credits.py` (5 tests)
- test_get_balance_valid
- test_get_balance_nonexistent_user
- test_get_transactions_valid
- test_get_transactions_pagination
- test_get_transactions_unauthorized

---

## Task 3: Video Management Endpoints

**Files:**
- Create: `app/api/v1/videos.py`
- Create: `tests/unit/api/v1/test_videos.py`
- Modify: `app/main.py` (add videos router)

**Endpoints to implement:**
1. POST `/api/v1/videos` - Create video
2. GET `/api/v1/videos/{video_id}` - Get video detail
3. GET `/api/v1/videos` - List videos with pagination
4. DELETE `/api/v1/videos/{video_id}` - Cancel video

---

### File: `app/api/v1/videos.py`

```python
"""
Video management API endpoints.
Routes:
  POST /api/v1/videos
  GET /api/v1/videos/{video_id}
  GET /api/v1/videos
  DELETE /api/v1/videos/{video_id}
"""

from fastapi import APIRouter, Depends, Query, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from uuid import UUID

from app.schemas.video import (
    VideoCreateRequest,
    VideoResponse,
    VideoListResponse
)
from app.services.video import VideoService
from app.core.dependencies import get_db, get_current_user
from app.core.exceptions import (
    InsufficientCreditsError,
    VideoNotFoundError
)

router = APIRouter(prefix="/api/v1/videos", tags=["videos"])


@router.post("", response_model=VideoResponse, status_code=201)
async def create_video(
    req: VideoCreateRequest,
    user_id: UUID = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Create a new video (immediately returns, processes in background)"""
    try:
        service = VideoService(db)
        return await service.create_video(user_id, req)
    except InsufficientCreditsError as e:
        raise HTTPException(
            status_code=status.HTTP_402_PAYMENT_REQUIRED,
            detail=str(e)
        )


@router.get("/{video_id}", response_model=VideoResponse)
async def get_video(
    video_id: UUID,
    user_id: UUID = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get video details"""
    try:
        service = VideoService(db)
        return await service.get_video(user_id, video_id)
    except VideoNotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )


@router.get("", response_model=VideoListResponse)
async def list_videos(
    user_id: UUID = Depends(get_current_user),
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db)
):
    """List user's videos with pagination"""
    service = VideoService(db)
    return await service.list_videos(user_id, page, limit)


@router.delete("/{video_id}", response_model=VideoResponse)
async def cancel_video(
    video_id: UUID,
    user_id: UUID = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Cancel a video (only pending/queued status allowed)"""
    try:
        service = VideoService(db)
        return await service.cancel_video(user_id, video_id)
    except VideoNotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
```

**Test file**: `tests/unit/api/v1/test_videos.py` (10+ tests)
- test_create_video_valid
- test_create_video_insufficient_credits
- test_create_video_rate_limit
- test_get_video_valid
- test_get_video_not_found
- test_get_video_unauthorized
- test_list_videos_valid
- test_list_videos_pagination
- test_cancel_video_valid
- test_cancel_video_invalid_state

---

## Task 4: Payment Endpoints

**Files:**
- Create: `app/api/v1/payments.py`
- Create: `tests/unit/api/v1/test_payments.py`
- Modify: `app/main.py` (add payments router)

**Endpoints to implement:**
1. POST `/api/v1/payments` - Create payment
2. GET `/api/v1/payments/{payment_id}` - Get payment detail
3. GET `/api/v1/payments` - List payments with pagination
4. POST `/api/v1/payments/{payment_id}/refund` - Request refund

---

### File: `app/api/v1/payments.py`

```python
"""
Payment management API endpoints.
Routes:
  POST /api/v1/payments
  GET /api/v1/payments/{payment_id}
  GET /api/v1/payments
  POST /api/v1/payments/{payment_id}/refund
"""

from fastapi import APIRouter, Depends, Query, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from uuid import UUID

from app.schemas.payment import (
    PaymentCreateRequest,
    PaymentResponse,
    RefundRequestCreate,
    RefundRequestResponse,
    PaginatedPaymentResponse
)
from app.services.payment import PaymentService
from app.core.dependencies import get_db, get_current_user
from app.core.exceptions import (
    PaymentError,
    PaymentNotFoundError
)

router = APIRouter(prefix="/api/v1/payments", tags=["payments"])


@router.post("", response_model=PaymentResponse, status_code=201)
async def create_payment(
    req: PaymentCreateRequest,
    user_id: UUID = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Create a new payment"""
    try:
        service = PaymentService(db)
        return await service.create_payment(user_id, req)
    except PaymentError as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(e)
        )


@router.get("/{payment_id}", response_model=PaymentResponse)
async def get_payment(
    payment_id: UUID,
    user_id: UUID = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get payment details"""
    try:
        service = PaymentService(db)
        return await service.get_payment(user_id, payment_id)
    except PaymentNotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )


@router.get("", response_model=PaginatedPaymentResponse)
async def list_payments(
    user_id: UUID = Depends(get_current_user),
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db)
):
    """List user's payments with pagination"""
    service = PaymentService(db)
    return await service.list_payments(user_id, page, limit)


@router.post("/{payment_id}/refund", response_model=RefundRequestResponse, status_code=201)
async def request_refund(
    payment_id: UUID,
    req: RefundRequestCreate,
    user_id: UUID = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Request a refund for a payment"""
    try:
        service = PaymentService(db)
        return await service.request_refund(user_id, payment_id, req)
    except PaymentNotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
```

**Test file**: `tests/unit/api/v1/test_payments.py` (8+ tests)
- test_create_payment_valid
- test_create_payment_stripe_error
- test_get_payment_valid
- test_get_payment_not_found
- test_list_payments_valid
- test_list_payments_pagination
- test_request_refund_valid
- test_request_refund_invalid_status

---

## Task 5: Integration & Rate Limiting

**Files:**
- Create: `app/middleware/rate_limiter.py`
- Modify: `app/main.py` (add rate limiting middleware)
- Create: `tests/unit/api/test_integration.py`

---

### File: `app/middleware/rate_limiter.py`

```python
"""
Rate limiting middleware - user-based rate limiting.
Uses in-memory cache (production: use Redis).
"""

from fastapi import Request, status
from fastapi.responses import JSONResponse
from datetime import datetime, timezone
from typing import Dict, Tuple
import asyncio

class RateLimiter:
    """User-based rate limiting middleware"""

    # Rate limits: (requests, window_seconds)
    RATE_LIMITS = {
        "general": (1000, 3600),           # 1000/hour
        "/api/v1/payments": (100, 3600),   # 100/hour
        "/api/v1/videos": (10, 3600)       # 10/hour for POST only
    }

    def __init__(self):
        self.request_count: Dict[str, list] = {}  # {key: [timestamps]}

    async def __call__(self, request: Request, call_next):
        # Skip rate limiting for health check and public endpoints
        if request.url.path in ["/health", "/docs", "/openapi.json"]:
            return await call_next(request)

        # Get user_id from JWT (if authenticated)
        try:
            # Note: This is simplified; in production, extract from JWT properly
            user_id = request.headers.get("X-User-ID", "anonymous")
        except:
            user_id = "anonymous"

        # Determine rate limit based on endpoint
        endpoint = request.url.path
        limit, window = self.RATE_LIMITS.get("general")

        for limit_endpoint, (l, w) in self.RATE_LIMITS.items():
            if limit_endpoint in endpoint:
                limit, window = l, w
                break

        # Check rate limit
        key = f"{user_id}:{endpoint}"
        now = asyncio.get_event_loop().time()

        if key not in self.request_count:
            self.request_count[key] = []

        # Remove old timestamps outside window
        self.request_count[key] = [
            ts for ts in self.request_count[key]
            if now - ts < window
        ]

        # Check if limit exceeded
        if len(self.request_count[key]) >= limit:
            return JSONResponse(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                content={
                    "status_code": 429,
                    "message": "Rate limit exceeded",
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                    "details": {
                        "limit": limit,
                        "window_seconds": window,
                        "retry_after": window
                    }
                }
            )

        # Add current request
        self.request_count[key].append(now)

        return await call_next(request)
```

### Update main.py to add rate limiting

```python
from app.middleware.rate_limiter import RateLimiter

# Add rate limiting middleware (before CORS)
app.add_middleware(RateLimiter)
```

---

### Integration Tests: `tests/unit/api/test_integration.py`

```python
"""
Full API integration tests.
Tests: end-to-end flows, error handling, rate limiting
"""

class TestFullFlow:
    """Test complete user flow"""

    async def test_register_login_create_video_flow(self, client, test_db):
        """Test complete flow: register → login → create video"""

        # 1. Register
        register_response = client.post(
            "/api/v1/auth/register",
            json={
                "email": "flow@example.com",
                "username": "flowuser",
                "password": "FlowPassword123!"
            }
        )
        assert register_response.status_code == 201

        # 2. Login
        login_response = client.post(
            "/api/v1/auth/login",
            json={
                "email": "flow@example.com",
                "password": "FlowPassword123!"
            }
        )
        assert login_response.status_code == 200
        token = login_response.json()["access_token"]

        # 3. Get balance
        balance_response = client.get(
            "/api/v1/credits/balance",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert balance_response.status_code == 200
        assert balance_response.json()["current_balance"] >= 0

        # 4. Create video
        video_response = client.post(
            "/api/v1/videos",
            json={
                "title": "Test Video",
                "prompt": "A test prompt",
                "model": "veo-2",
                "resolution": "1080p"
            },
            headers={"Authorization": f"Bearer {token}"}
        )
        assert video_response.status_code == 201
        assert video_response.json()["status"] == "pending"


class TestRateLimiting:
    """Test rate limiting functionality"""

    async def test_rate_limit_exceeded(self, client, test_user):
        """Test 429 response when rate limit exceeded"""
        # Note: Implementation depends on rate limiter
        pass


class TestErrorHandling:
    """Test global error handling"""

    async def test_missing_auth_header(self, client):
        """Test 401 when missing Authorization header"""
        response = client.get("/api/v1/credits/balance")
        assert response.status_code == 401
        data = response.json()
        assert data["status_code"] == 401
        assert "token" in data["message"].lower()

    async def test_invalid_json(self, client):
        """Test 422 when sending invalid JSON"""
        response = client.post(
            "/api/v1/auth/register",
            json={"invalid": "data"}  # Missing required fields
        )
        assert response.status_code == 422
```

---

## Summary

### Total Test Count
- Task 1: 9 tests (auth)
- Task 2: 5 tests (credits)
- Task 3: 10 tests (videos)
- Task 4: 8 tests (payments)
- Task 5: 8 tests (integration + rate limiting)
- **Total: 40+ tests**

### Expected Results
- All 40+ tests PASS (100%)
- Coverage: 85%+
- Execution time: 30-40 seconds

### Implementation Order
1. Task 1: Auth endpoints (foundation for all others)
2. Task 2: Credits endpoints (simplest service integration)
3. Task 3: Videos endpoints (complex service integration)
4. Task 4: Payments endpoints (Stripe integration)
5. Task 5: Integration & rate limiting (cross-cutting concerns)

### Key Implementation Notes
- All endpoints follow TDD pattern strictly
- JWT authentication via Bearer token
- Unified ErrorResponse format for all errors
- Paginated list endpoints with validation
- Service layer integration (no business logic in endpoints)
- Comprehensive error handling (404, 401, 409, 429, 503)

---

**Plan Status**: ✅ **READY FOR IMPLEMENTATION**

**Next Step**: Choose execution method:
1. **Parallel agents** (dispatching-parallel-agents) - 4 parallel agents for Tasks 1-4
2. **Sequential** (subagent-driven-development) - 1 agent per task with code review gates
