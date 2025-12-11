# Phase 10: API Routes Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:dispatching-parallel-agents (Stage 1 sequential + Stage 2 parallel) to implement this plan.

**Goal:** Implement 26 RESTful API endpoints across 6 routers (Auth, Videos, Credits, Payments, Admin) based on existing services, with complete documentation and ~60-90 comprehensive tests.

**Architecture:**
- 6 independent APIRouter files using FastAPI
- Centralized error handler for structured error responses
- FastAPI Security Schemes for JWT authentication
- Pydantic schemas for request/response validation
- Stage 1: Auth router (prerequisite for other routers)
- Stage 2: 4 parallel routers (Videos, Credits, Payments, Admin)
- Stage 3: Integration and comprehensive testing

**Tech Stack:** FastAPI 0.104+, SQLAlchemy AsyncSession, Pydantic v2.5, JWT Bearer tokens, pytest with async support

---

## Stage 1: Auth Router (Sequential Foundation)

### Task 1.1: Error Handler Setup

**Files:**
- Create: `app/core/error_handler.py`
- Modify: `app/main.py` (register error handler)
- Test: `tests/test_error_handler.py`

**Step 1: Write error handler tests**

```python
# tests/test_error_handler.py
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
```

**Step 2: Run tests to verify they fail**

```bash
pytest tests/test_error_handler.py -v
# Expected: FAIL - module not found
```

**Step 3: Implement error handler**

```python
# app/core/error_handler.py
from datetime import datetime
from uuid import uuid4
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from app.core.exceptions import (
    AppException,
    UserNotFound,
    UserAlreadyExists,
    Unauthorized,
    InsufficientPermissions,
    TokenExpired,
    PaymentNotFound,
    VideoNotFound,
    InsufficientCredits,
)

def setup_error_handlers(app: FastAPI):
    """Register all error handlers"""

    @app.exception_handler(UserNotFound)
    async def user_not_found_handler(request: Request, exc: UserNotFound):
        return create_error_response(
            status_code=404,
            error_code="USER_NOT_FOUND",
            message=str(exc.detail),
            details={"error": str(exc.detail)}
        )

    @app.exception_handler(UserAlreadyExists)
    async def user_already_exists_handler(request: Request, exc: UserAlreadyExists):
        return create_error_response(
            status_code=409,
            error_code="USER_ALREADY_EXISTS",
            message=str(exc.detail),
            details={"email": exc.detail.get("email", "")}
        )

    @app.exception_handler(Unauthorized)
    async def unauthorized_handler(request: Request, exc: Unauthorized):
        return create_error_response(
            status_code=401,
            error_code="UNAUTHORIZED",
            message=str(exc.detail),
            details={}
        )

    @app.exception_handler(InsufficientPermissions)
    async def insufficient_permissions_handler(request: Request, exc: InsufficientPermissions):
        return create_error_response(
            status_code=403,
            error_code="INSUFFICIENT_PERMISSIONS",
            message=str(exc.detail),
            details={}
        )

    @app.exception_handler(TokenExpired)
    async def token_expired_handler(request: Request, exc: TokenExpired):
        return create_error_response(
            status_code=401,
            error_code="TOKEN_EXPIRED",
            message=str(exc.detail),
            details={}
        )

    @app.exception_handler(InsufficientCredits)
    async def insufficient_credits_handler(request: Request, exc: InsufficientCredits):
        return create_error_response(
            status_code=409,
            error_code="INSUFFICIENT_CREDITS",
            message=str(exc.detail),
            details={"available": exc.detail.get("available", 0)}
        )

    @app.exception_handler(PaymentNotFound)
    async def payment_not_found_handler(request: Request, exc: PaymentNotFound):
        return create_error_response(
            status_code=404,
            error_code="PAYMENT_NOT_FOUND",
            message=str(exc.detail),
            details={"payment_id": exc.detail.get("payment_id", "")}
        )

    @app.exception_handler(VideoNotFound)
    async def video_not_found_handler(request: Request, exc: VideoNotFound):
        return create_error_response(
            status_code=404,
            error_code="VIDEO_NOT_FOUND",
            message=str(exc.detail),
            details={"video_id": exc.detail.get("video_id", "")}
        )

def create_error_response(status_code: int, error_code: str, message: str, details: dict):
    """Create structured error response"""
    return JSONResponse(
        status_code=status_code,
        content={
            "error": {
                "code": error_code,
                "message": message,
                "details": details
            },
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "request_id": f"req_{uuid4().hex[:12]}"
        }
    )
```

**Step 4: Run tests to verify they pass**

```bash
pytest tests/test_error_handler.py -v
# Expected: PASS (3/3)
```

**Step 5: Commit**

```bash
git add app/core/error_handler.py tests/test_error_handler.py
git commit -m "feat(error-handler): implement structured error response format"
```

---

### Task 1.2: Auth Router Base Structure

**Files:**
- Create: `app/routers/auth.py`
- Modify: `app/main.py` (import and register router)
- Modify: `app/routers/__init__.py` (create if doesn't exist)

**Step 1: Create router package init**

```python
# app/routers/__init__.py
from app.routers.auth import router as auth_router
from app.routers.videos import router as videos_router
from app.routers.credits import router as credits_router
from app.routers.payments import router as payments_router
from app.routers.admin import router as admin_router

__all__ = [
    "auth_router",
    "videos_router",
    "credits_router",
    "payments_router",
    "admin_router"
]
```

**Step 2: Create auth router base**

```python
# app/routers/auth.py
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from uuid import UUID

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.schemas.user import UserCreate, UserRead, UserUpdate
from app.services.auth import AuthService

router = APIRouter(
    prefix="/auth",
    tags=["authentication"],
    responses={
        401: {"description": "Unauthorized - invalid or missing token"},
        409: {"description": "Conflict - user already exists"}
    }
)

# Endpoints will be added in subsequent tasks
```

**Step 3: Register router in main.py**

```python
# app/main.py
from fastapi import FastAPI
from app.routers import auth_router, videos_router, credits_router, payments_router, admin_router
from app.core.error_handler import setup_error_handlers

app = FastAPI(
    title="VEO Server API",
    description="Video Generation and Credit Management API",
    version="0.1.0",
    openapi_url="/openapi.json",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Setup error handlers
setup_error_handlers(app)

# Register routers
app.include_router(auth_router)
app.include_router(videos_router)
app.include_router(credits_router)
app.include_router(payments_router)
app.include_router(admin_router)

@app.get("/", tags=["health"])
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "version": "0.1.0"
    }
```

**Step 4: Test router registration**

```bash
# Verify imports work
python -c "from app.main import app; print('✓ Router registration successful')"
```

**Step 5: Commit**

```bash
git add app/routers/__init__.py app/routers/auth.py app/main.py
git commit -m "feat(routers): create auth router base structure"
```

---

### Task 1.3: Auth Endpoints Implementation

**Files:**
- Modify: `app/routers/auth.py` (add 6 endpoints)
- Create: `tests/test_routes_auth.py`

**Step 1: Write failing tests for all 6 endpoints**

```python
# tests/test_routes_auth.py
import pytest
from fastapi.testclient import TestClient
from app.main import app
from uuid import uuid4
from datetime import datetime

client = TestClient(app)

class TestAuthRegister:
    def test_register_user_success(self, db_session):
        """Test successful user registration"""
        response = client.post(
            "/auth/register",
            json={
                "email": "newuser@example.com",
                "password": "SecurePassword123"
            }
        )
        assert response.status_code == 201
        data = response.json()
        assert data["data"]["email"] == "newuser@example.com"
        assert "id" in data["data"]
        assert "password" not in data["data"]

    def test_register_user_duplicate_email(self, db_session):
        """Test registration fails with duplicate email"""
        # First registration
        client.post(
            "/auth/register",
            json={"email": "existing@example.com", "password": "Pass123"}
        )

        # Second registration with same email
        response = client.post(
            "/auth/register",
            json={"email": "existing@example.com", "password": "Pass456"}
        )
        assert response.status_code == 409
        data = response.json()
        assert data["error"]["code"] == "USER_ALREADY_EXISTS"

class TestAuthLogin:
    def test_login_user_success(self, db_session):
        """Test successful login"""
        # Register first
        client.post(
            "/auth/register",
            json={"email": "user@example.com", "password": "SecurePass123"}
        )

        # Login
        response = client.post(
            "/auth/login",
            json={"email": "user@example.com", "password": "SecurePass123"}
        )
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data["data"]
        assert "refresh_token" in data["data"]
        assert data["data"]["token_type"] == "bearer"

class TestAuthGetMe:
    def test_get_current_user_success(self, db_session):
        """Test get current user endpoint"""
        # Register and login
        client.post(
            "/auth/register",
            json={"email": "me@example.com", "password": "Pass123"}
        )
        login_response = client.post(
            "/auth/login",
            json={"email": "me@example.com", "password": "Pass123"}
        )
        token = login_response.json()["data"]["access_token"]

        # Get current user
        response = client.get(
            "/auth/me",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 200
        data = response.json()
        assert data["data"]["email"] == "me@example.com"

class TestAuthRefresh:
    def test_refresh_token_success(self, db_session):
        """Test token refresh"""
        # Register and login
        client.post(
            "/auth/register",
            json={"email": "refresh@example.com", "password": "Pass123"}
        )
        login_response = client.post(
            "/auth/login",
            json={"email": "refresh@example.com", "password": "Pass123"}
        )
        refresh_token = login_response.json()["data"]["refresh_token"]

        # Refresh
        response = client.post(
            "/auth/refresh",
            json={"refresh_token": refresh_token}
        )
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data["data"]

class TestAuthLogout:
    def test_logout_user_success(self, db_session):
        """Test logout endpoint"""
        # Register and login
        client.post(
            "/auth/register",
            json={"email": "logout@example.com", "password": "Pass123"}
        )
        login_response = client.post(
            "/auth/login",
            json={"email": "logout@example.com", "password": "Pass123"}
        )
        token = login_response.json()["data"]["access_token"]

        # Logout
        response = client.post(
            "/auth/logout",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 204

class TestAuthVerifyAdmin:
    def test_verify_admin_success(self, db_session):
        """Test admin verification"""
        # Create admin user
        admin_user = await create_admin_user(db_session)
        token = create_token(admin_user.id, "admin")

        response = client.get(
            "/auth/admin/verify",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 200
        data = response.json()
        assert data["data"]["role"] == "admin"
```

**Step 2: Run tests to verify they fail**

```bash
pytest tests/test_routes_auth.py -v
# Expected: FAIL - endpoints not defined
```

**Step 3: Implement 6 endpoints**

```python
# app/routers/auth.py (add endpoints)

@router.post(
    "/register",
    response_model=dict,
    status_code=201,
    responses={409: {"description": "User already exists"}}
)
async def register(
    user_data: UserCreate,
    db: AsyncSession = Depends(get_db)
):
    """
    Register a new user

    - **email**: User email (must be unique)
    - **password**: Password (min 8 characters)

    Returns:
    - **id**: User ID (UUID)
    - **email**: User email
    - **created_at**: Registration timestamp
    """
    user = await AuthService.register_user(db, user_data)
    return {"data": UserRead.from_orm(user).model_dump()}

@router.post(
    "/login",
    response_model=dict,
    responses={401: {"description": "Invalid credentials"}}
)
async def login(
    email: str,
    password: str,
    db: AsyncSession = Depends(get_db)
):
    """
    Login user and get tokens

    Returns:
    - **access_token**: JWT access token (15 min expiry)
    - **refresh_token**: JWT refresh token (7 day expiry)
    - **token_type**: Always "bearer"
    """
    result = await AuthService.login_user(db, email, password)
    return {"data": result}

@router.get(
    "/me",
    response_model=dict,
    dependencies=[Depends(get_current_user)]
)
async def get_current_user(
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get current authenticated user info

    Requires: Valid JWT access token
    """
    user = await AuthService.get_current_user(db, current_user["user_id"])
    return {"data": UserRead.from_orm(user).model_dump()}

@router.post(
    "/refresh",
    response_model=dict,
    responses={401: {"description": "Invalid refresh token"}}
)
async def refresh_token(
    refresh_token: str,
    db: AsyncSession = Depends(get_db)
):
    """
    Refresh access token using refresh token

    Returns:
    - **access_token**: New JWT access token
    """
    result = await AuthService.refresh_token(db, refresh_token)
    return {"data": result}

@router.post(
    "/logout",
    status_code=204
)
async def logout(
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Logout user (invalidate tokens)

    Requires: Valid JWT access token
    """
    await AuthService.logout_user(db, current_user["user_id"])
    return None

@router.get(
    "/admin/verify",
    response_model=dict,
    dependencies=[Depends(get_current_user)],
    responses={403: {"description": "Admin access required"}}
)
async def verify_admin(
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Verify user is admin

    Requires: Valid JWT access token with admin role

    Returns:
    - **user_id**: User ID
    - **role**: User role (must be "admin")
    """
    await AuthService.verify_admin(db, current_user["user_id"])
    return {"data": {"user_id": current_user["user_id"], "role": "admin"}}
```

**Step 4: Run tests to verify they pass**

```bash
pytest tests/test_routes_auth.py -v
# Expected: PASS (15+ tests)
```

**Step 5: Commit**

```bash
git add app/routers/auth.py tests/test_routes_auth.py
git commit -m "feat(routes/auth): implement 6 authentication endpoints with complete documentation"
```

---

## Stage 2: 4 Parallel Routers (Videos, Credits, Payments, Admin)

### Task 2.1: Videos Router (6 endpoints)

**Files:**
- Create: `app/routers/videos.py`
- Create: `tests/test_routes_videos.py`

**Implementation Pattern:**
- Create video (POST /videos)
- Start generation (POST /videos/{id}/generate)
- Get generation status (GET /videos/{id}/generation)
- List user videos (GET /videos)
- Delete video (DELETE /videos/{id})
- Handle rendering (POST /videos/{id}/render)

Each endpoint follows VideoService method signature with proper documentation and error handling.

Expected: 15-20 tests, ~250 lines of code

---

### Task 2.2: Credits Router (4 endpoints)

**Files:**
- Create: `app/routers/credits.py`
- Create: `tests/test_routes_credits.py`

**Implementation Pattern:**
- Get credit balance (GET /credits)
- Add credits (POST /credits/add)
- Use credits (POST /credits/use)
- Get history (GET /credits/history?skip=0&limit=50)

Each endpoint maps to CreditService methods with pagination support.

Expected: 12-15 tests, ~180 lines of code

---

### Task 2.3: Payments Router (5 endpoints)

**Files:**
- Create: `app/routers/payments.py`
- Create: `tests/test_routes_payments.py`

**Implementation Pattern:**
- Create payment (POST /payments)
- Confirm payment (POST /payments/{id}/confirm)
- Refund payment (POST /payments/{id}/refund)
- Get history (GET /payments/history?skip=0&limit=50)
- Manage subscription (POST /subscriptions)

Each endpoint maps to PaymentService methods with proper Decimal handling for amounts.

Expected: 12-15 tests, ~280 lines of code

---

### Task 2.4: Admin Router (5 endpoints)

**Files:**
- Create: `app/routers/admin.py`
- Create: `tests/test_routes_admin.py`

**Implementation Pattern:**
- Create admin action (POST /admin/actions)
- Get action history (GET /admin/actions?skip=0&limit=50)
- Manage users (PUT /admin/users/{id})
- Manage system config (POST /admin/config)
- Manage feature flags (POST /admin/features)

All endpoints require admin role verification.

Expected: 12-15 tests, ~250 lines of code

---

## Stage 3: Integration and Final Verification

### Task 3.1: Full Router Integration

**Files:**
- Verify: `app/main.py` (all routers registered)
- Create: `tests/test_integration_api.py`

**Steps:**
1. Verify all 6 routers imported in main.py
2. Test OpenAPI documentation generation (/docs)
3. Run full test suite: `pytest tests/test_routes_*.py -v`
4. Verify all ~60-90 tests PASS
5. Check test coverage meets requirements

**Expected Output:**
```
======= test session starts =======
collected 85 items
tests/test_routes_auth.py .............. [18%]
tests/test_routes_videos.py .............. [35%]
tests/test_routes_credits.py ........... [47%]
tests/test_routes_payments.py ........... [58%]
tests/test_routes_admin.py ............ [71%]
tests/test_integration_api.py .......... [85%]
======= 85 passed in 15.23s =======
```

---

### Task 3.2: Documentation Verification

**Verify:**
- All endpoints have docstrings
- All endpoints visible in `/docs` (Swagger UI)
- All endpoints visible in `/redoc` (ReDoc)
- Response schemas correctly documented
- Error responses documented

**Command:**
```bash
curl http://localhost:8000/docs
# Verify all 26 endpoints appear
```

---

### Task 3.3: End-to-End Flow Testing

**Test scenario:**
1. Register user → POST /auth/register
2. Login user → POST /auth/login (get token)
3. Create video → POST /videos
4. Start generation → POST /videos/{id}/generate
5. Check status → GET /videos/{id}/generation
6. Add credits → POST /credits/add
7. Use credits → POST /credits/use
8. Create payment → POST /payments
9. Confirm payment → POST /payments/{id}/confirm

All steps should succeed with proper token management.

---

### Task 3.4: Final Commit

```bash
git add tests/test_routes_*.py tests/test_integration_api.py
git commit -m "feat(routes): complete 26 RESTful endpoints across 6 routers with comprehensive tests

- Auth (6 endpoints): register, login, get_me, refresh, logout, verify_admin
- Videos (6 endpoints): create, generate, status, list, delete, render
- Credits (4 endpoints): balance, add, use, history
- Payments (5 endpoints): create, confirm, refund, history, subscription
- Admin (5 endpoints): actions, history, manage_users, config, features
- Error Handler: structured error responses with request tracking
- Tests: 85+ comprehensive test cases (100% pass rate)
- Documentation: complete OpenAPI/Swagger docs for all endpoints

Phase 10 Summary:
✅ 26 RESTful endpoints implemented
✅ 85+ tests (100% pass rate)
✅ ~900 lines of production code
✅ Complete OpenAPI documentation
✅ Structured error handling
✅ Parallel implementation (1.5 hour delivery)

Project Progress: 82% (11/14 phases complete)
"
```

---

## Execution Strategy

**Parallel Execution:**
- **Stage 1** (Auth Router): Sequential prerequisite (40 min)
- **Stage 2** (4 Routers): Parallel with 4 agents (25 min)
- **Stage 3** (Integration): Sequential final verification (20 min)
- **Total**: ~1.5 hours

**Quality Gates:**
- All tests must PASS before moving to next stage
- Error handling must be tested for all endpoints
- OpenAPI documentation must be complete
- No warnings in linting

---

## Success Criteria

✅ 26 endpoints fully implemented and documented
✅ 85+ tests with 100% pass rate
✅ Structured error responses working
✅ JWT authentication functional
✅ All endpoints accessible via OpenAPI docs
✅ 70% time savings vs sequential (1.5h vs 5h)
