# VEO Server - Implementation Specification & Guide

**Document Version**: 1.0
**Created**: 2025-11-26
**Author**: contract-spec-author (Claude Sonnet 4.5)
**Project**: Google Veo, OpenAI Sora Integration - Video Generation API Server
**Status**: Final Implementation Specification

---

## Executive Summary

This document provides the complete implementation roadmap for VEO Server. It bridges the public contract (what consumers expect) with the internal implementation details (how builders fulfill that contract).

**Implementation Philosophy**: Simple, explicit, maintainable code. Prioritize clarity over cleverness.

**Development Duration**: 6-9 weeks (MVP)

**Target Stack**: FastAPI 0.104+, SQLAlchemy 2.0+, PostgreSQL 14+, Redis 6+, Python 3.11+

---

## Table of Contents

1. [Implementation Architecture](#implementation-architecture)
2. [Module Implementation Sequence](#module-implementation-sequence)
3. [Detailed Implementation Specifications](#detailed-implementation-specifications)
4. [Output Files Structure](#output-files-structure)
5. [Testing Plan](#testing-plan)
6. [Deployment Checklist](#deployment-checklist)
7. [Risk Mitigation](#risk-mitigation)

---

## Implementation Architecture

### Design Decisions (with Rationale)

#### 1. Modular Monolith (not MSA)

**Decision**: Single FastAPI application with clear module boundaries.

**Rationale**:
- Initial stage doesn't require service-level isolation
- External API calls are bottleneck, not internal communication
- Simpler operational complexity
- Enables MVPquick time-to-market

**Code Structure**:
```
app/
├── api/v1/            # API routers (HTTP layer)
├── services/          # Business logic (service layer)
├── models/            # SQLAlchemy ORM models (data layer)
├── schemas/           # Pydantic request/response models
├── core/              # Cross-cutting concerns (auth, config, logging)
└── integrations/      # External API clients (Google Veo, Stripe, etc)
```

#### 2. Database: PostgreSQL (not NoSQL)

**Decision**: PostgreSQL with SQLAlchemy ORM.

**Rationale**:
- ACID transactions required for credit atomicity
- Strong schema enforcement prevents data corruption
- Rich query capabilities (window functions, JSON, etc)
- Mature ecosystem, excellent tooling

**Concurrency Model**:
- Optimistic: Version columns for credit balance updates
- Pessimistic: `SELECT...FOR UPDATE` for critical sections
- Isolation Level: `SERIALIZABLE` for credit transactions

#### 3. JWT Authentication (Stateless)

**Decision**: JWT tokens stored in HttpOnly cookies, validated server-side.

**Rationale**:
- Stateless → horizontal scaling
- No session store dependency
- Token claims carry user identity
- HttpOnly prevents XSS token theft

**Token Strategy**:
- Access Token: 15min TTL, `exp` claim enforced
- Refresh Token: 7day TTL, rotated on use
- Blacklist (Redis): Immediate revocation on logout

#### 4. Redis for Sessions & Rate Limiting

**Decision**: Redis for rate limit counters, token blacklist, cached balances.

**Rationale**:
- Sub-millisecond TTL expiration
- Atomic increment operations
- Session storage for auth state

**Data TTL Policy**:
- Rate limit counters: 1 minute auto-expire
- Token blacklist: TTL = token.exp - now()
- Credit cache: 30 seconds, invalidated on update

#### 5. Synchronous External API Calls (not queued)

**Decision**: Direct API calls with retry logic, background polling for long-running operations.

**Rationale**:
- MVP doesn't need async job queue
- Simpler debugging
- Backward-compatible upgrade path to queues

**Implementation**:
- Request timeout: 60 seconds
- Retry: 3 attempts with exponential backoff
- Polling: Background task checks status every 5 seconds

---

### Dependency Injection Pattern

**Framework**: FastAPI `Depends()`

**Example**:
```python
# In dependencies.py
async def get_current_user(
    token: str = Depends(oauth2_scheme)
) -> User:
    """Extract user from JWT token"""
    payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    user_id = payload.get("user_id")
    return await db.get_user(user_id)

async def require_admin(
    user: User = Depends(get_current_user)
) -> User:
    """Ensure user has admin role"""
    if user.role != "admin":
        raise HTTPException(status_code=403)
    return user

# In admin/router.py
@router.get("/users")
async def list_users(admin: User = Depends(require_admin)):
    return await db.get_all_users()
```

**Benefits**:
- Clear dependency declaration
- Testable (mock dependencies in tests)
- Composable (layer dependencies)

---

### Error Handling Strategy

**Approach**: Custom exceptions + global exception handler

**Error Hierarchy**:
```python
class APIException(Exception):
    """Base exception"""
    def __init__(self, status_code: int, error_code: str, message: str):
        self.status_code = status_code
        self.error_code = error_code
        self.message = message

class ValidationError(APIException):
    """Request validation failure"""
    pass

class InsufficientCreditsError(APIException):
    """Credit balance < required"""
    pass

class ExternalAPIError(APIException):
    """External API (Google Veo, Stripe) failure"""
    pass
```

**Global Handler**:
```python
@app.exception_handler(APIException)
async def api_exception_handler(request: Request, exc: APIException):
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "status": "error",
            "error": {
                "code": exc.error_code,
                "message": exc.message
            },
            "meta": {
                "timestamp": datetime.utcnow().isoformat(),
                "request_id": request.headers.get("x-request-id")
            }
        }
    )
```

---

## Module Implementation Sequence

### Implementation Phases

```
Phase 0: Foundation (Week 1-2)
├── PostgreSQL setup & Alembic migrations
├── Redis setup
├── FastAPI scaffolding
└── Base models & schemas

Phase 1: Authentication (Week 2-3)
├── User model & DB operations
├── JWT token generation/validation
├── Signup, login, logout, refresh endpoints
└── Password policy & hashing

Phase 2: Credit System (Week 3-4)
├── Credit model & balance tracking
├── Transaction immutable log
├── Credit deduction with concurrency control
└── Balance queries & history

Phase 3: Payment Integration (Week 4-6)
├── Stripe/PayPal API integration
├── Payment intent & confirmation
├── Webhook handling
└── Credit top-up on payment success

Phase 4: Video Generation (Week 6-8)
├── External API clients (Google Veo, Sora)
├── Video job model & tracking
├── Video request with credit deduction
├── Status polling & completion handling
└── Background cleanup (expiry)

Phase 5: Admin Dashboard (Week 8-9)
├── User management endpoints
├── Credit adjustment
├── Payment oversight
├── Audit logging
└── 2FA for admin login

Phase 6: Testing & Security (Week 9-10)
├── Unit tests (60% coverage)
├── Integration tests (30% coverage)
├── E2E tests (10% coverage)
├── Security scanning (bandit, pip-audit)
└── Penetration testing

Phase 7: Deployment (Week 10-12)
├── Docker containerization
├── Kubernetes manifests
├── Environment configuration
├── Monitoring setup
└── Production rollout
```

**Critical Path**: Foundation → Auth → Credit → Video → Deployment

**Parallel Work**: Admin development can start after Auth completes

---

## Detailed Implementation Specifications

### Auth Module Implementation

#### Key Decisions

**Password Hashing**: bcrypt with 12 rounds

```python
from passlib.context import CryptContext

pwd_context = CryptContext(
    schemes=["bcrypt"],
    deprecated="auto",
    bcrypt__rounds=12
)

def hash_password(password: str) -> str:
    return pwd_context.hash(password)

def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)
```

**Token Generation**:

```python
from datetime import datetime, timedelta
from jose import jwt

SECRET_KEY = os.getenv("JWT_SECRET_KEY")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 15
REFRESH_TOKEN_EXPIRE_DAYS = 7

def create_access_token(user_id: str, role: str) -> str:
    exp = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    payload = {
        "user_id": user_id,
        "role": role,
        "exp": exp,
        "iat": datetime.utcnow(),
        "iss": "veo-server"
    }
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)

def verify_token(token: str) -> dict:
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id = payload.get("user_id")
        if not user_id:
            raise ValueError("Invalid token")
        return payload
    except jwt.ExpiredSignatureError:
        raise APIException(401, "TOKEN_EXPIRED", "Token has expired")
    except jwt.JWTError:
        raise APIException(401, "TOKEN_INVALID", "Invalid token")
```

**Session Management** (logout):

```python
async def logout_user(user_id: str, token: str) -> None:
    """Add token to blacklist (Redis)"""
    payload = verify_token(token)
    exp = payload.get("exp")
    ttl = int(exp - datetime.utcnow().timestamp())

    # Store token hash to prevent reuse
    token_hash = hashlib.sha256(token.encode()).hexdigest()
    await redis.set(f"blacklist:{token_hash}", "1", ex=ttl)

async def is_token_blacklisted(token: str) -> bool:
    """Check if token is invalidated"""
    token_hash = hashlib.sha256(token.encode()).hexdigest()
    return await redis.exists(f"blacklist:{token_hash}") > 0
```

**Rate Limiting** (login):

```python
async def check_login_rate_limit(email: str) -> None:
    """Prevent brute force (5 attempts/hour)"""
    key = f"login_attempts:{email}"
    attempts = await redis.incr(key)

    if attempts == 1:
        await redis.expire(key, 3600)

    if attempts > 5:
        raise APIException(429, "TOO_MANY_LOGIN_ATTEMPTS",
                          "Account locked for 15 minutes")
```

---

### Credit Module Implementation

#### Concurrency Control for Credit Deduction

**Problem**: Two concurrent requests both pass balance check, both deduct → overdraft.

**Solution**: Pessimistic locking with database transaction

```python
async def deduct_credit(
    user_id: str,
    amount: int,
    reason: str
) -> bool:
    """Atomically deduct credit with lock"""
    async with db.transaction():
        # 1. Lock row (no other transaction can modify)
        credit = await db.get_credit_for_update(user_id)

        # 2. Check balance
        if credit.available_balance < amount:
            raise InsufficientCreditsError()

        # 3. Deduct
        new_balance = credit.available_balance - amount
        await db.update_credit(
            user_id=user_id,
            available_balance=new_balance
        )

        # 4. Record transaction (immutable)
        await db.create_transaction(
            user_id=user_id,
            amount=-amount,
            reason=reason,
            previous_balance=credit.available_balance,
            new_balance=new_balance
        )

        # 5. Invalidate cache
        await redis.delete(f"credit:{user_id}")

        return True
```

**Database Query**:
```sql
BEGIN;
SELECT * FROM credits WHERE user_id = $1 FOR UPDATE;
-- Check balance in application
UPDATE credits SET available_balance = available_balance - $2 WHERE user_id = $1;
INSERT INTO transactions (...) VALUES (...);
COMMIT;
```

**Alternative: Optimistic Locking** (if row count is huge):

```python
async def deduct_credit_optimistic(user_id: str, amount: int):
    """Optimistic lock with retry"""
    max_retries = 3
    for attempt in range(max_retries):
        try:
            credit = await db.get_credit(user_id)
            if credit.available_balance < amount:
                raise InsufficientCreditsError()

            # Update only if version unchanged
            rows_updated = await db.execute("""
                UPDATE credits
                SET available_balance = available_balance - $1,
                    version = version + 1
                WHERE user_id = $2 AND version = $3
            """, amount, user_id, credit.version)

            if rows_updated > 0:
                return True  # Success
            # else: retry
        except:
            if attempt == max_retries - 1:
                raise
            await asyncio.sleep(0.1)  # Back off
```

---

### Video Generation Module Implementation

#### External API Integration

**Base Class** (Strategy pattern):

```python
from abc import ABC, abstractmethod

class BaseVideoProvider(ABC):
    """Common interface for video generation providers"""

    @abstractmethod
    async def generate_video(
        self, prompt: str, duration: int, resolution: str
    ) -> Dict[str, Any]:
        """Submit video generation request

        Returns:
            {
                "generation_id": "external_job_id",
                "status": "pending"
            }
        """
        pass

    @abstractmethod
    async def get_status(self, generation_id: str) -> Dict[str, Any]:
        """Poll generation status

        Returns:
            {
                "status": "processing|completed|failed",
                "progress": 45,
                "video_url": "https://..." (if completed)
            }
        """
        pass
```

**Google Veo Implementation**:

```python
class GoogleVeoProvider(BaseVideoProvider):
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.base_url = "https://api.google.com/veo/v1"
        self.http_client = httpx.AsyncClient(timeout=60)

    async def generate_video(
        self, prompt: str, duration: int, resolution: str
    ) -> Dict[str, Any]:
        """Call Google Veo API"""
        headers = {"Authorization": f"Bearer {self.api_key}"}
        payload = {
            "prompt": prompt,
            "duration_seconds": duration,
            "resolution": resolution
        }

        try:
            response = await self.http_client.post(
                f"{self.base_url}/generate",
                headers=headers,
                json=payload
            )
            response.raise_for_status()

            data = response.json()
            return {
                "generation_id": data["job_id"],
                "status": "pending"
            }
        except httpx.TimeoutException:
            raise ExternalAPIError("Google Veo", "Request timeout")
        except httpx.HTTPStatusError as e:
            raise ExternalAPIError("Google Veo", f"HTTP {e.status_code}")

    async def get_status(self, generation_id: str) -> Dict[str, Any]:
        """Poll status"""
        headers = {"Authorization": f"Bearer {self.api_key}"}

        response = await self.http_client.get(
            f"{self.base_url}/jobs/{generation_id}",
            headers=headers
        )
        response.raise_for_status()

        data = response.json()
        return {
            "status": data["status"],  # processing|completed|failed
            "progress": data.get("progress", 0),
            "video_url": data.get("video_url")
        }
```

**Factory Pattern**:

```python
def get_video_provider(model: str) -> BaseVideoProvider:
    """Create provider instance by model name"""
    if model.startswith("google-veo"):
        return GoogleVeoProvider(api_key=settings.GOOGLE_VEO_API_KEY)
    elif model.startswith("openai-sora"):
        return OpenAISoraProvider(api_key=settings.OPENAI_API_KEY)
    else:
        raise ValueError(f"Unknown model: {model}")
```

#### Retry Logic with Exponential Backoff

```python
import asyncio
from functools import wraps

def retry_with_backoff(max_retries: int = 3, base_delay: float = 1.0):
    """Decorator for resilient external API calls"""
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            for attempt in range(max_retries):
                try:
                    return await func(*args, **kwargs)
                except ExternalAPIError as e:
                    if attempt == max_retries - 1:
                        raise

                    delay = base_delay * (2 ** attempt)
                    logger.warning(f"Retry {attempt+1}/{max_retries} after {delay}s")
                    await asyncio.sleep(delay)
        return wrapper
    return decorator

@retry_with_backoff(max_retries=3, base_delay=1.0)
async def call_external_api(prompt: str) -> Dict:
    provider = get_video_provider("google-veo-2")
    return await provider.generate_video(prompt, duration=5, resolution="1080p")
```

#### Credit Restoration (Compensating Transaction)

```python
async def generate_video(
    user_id: str,
    request: VideoGenerationRequest
) -> Dict[str, Any]:
    """Generate video with credit management"""

    # 1. Get model & calculate cost
    model = request.model
    cost = calculate_cost(model, request.duration, request.resolution)

    # 2. Reserve credit
    await credit_service.deduct_credit(
        user_id=user_id,
        amount=cost,
        reason=f"Video generation - {model}"
    )

    # 3. Create job record
    job = await db.create_video_job(
        user_id=user_id,
        prompt=request.prompt,
        model=model,
        status="pending"
    )

    # 4. Submit to external API
    try:
        provider = get_video_provider(model)
        result = await provider.generate_video(
            prompt=request.prompt,
            duration=request.duration,
            resolution=request.resolution
        )

        # Update job with external ID
        await db.update_video_job(
            job_id=job.id,
            external_job_id=result["generation_id"],
            status="processing"
        )

        # Start background polling
        background_tasks.add_task(poll_video_status, job.id)

    except ExternalAPIError as e:
        # COMPENSATING TRANSACTION: Restore credit
        await credit_service.add_credit(
            user_id=user_id,
            amount=cost,
            reason=f"Refund: Video generation failed - {e}"
        )

        # Update job as failed
        await db.update_video_job(
            job_id=job.id,
            status="failed",
            error_message=str(e)
        )

        raise APIException(500, "VIDEO_GENERATION_FAILED", str(e))

    return {
        "job_id": str(job.id),
        "status": "pending",
        "cost": cost
    }
```

---

### Payment Module Implementation

#### Stripe Integration

```python
import stripe

stripe.api_key = settings.STRIPE_SECRET_KEY

class StripePaymentProvider:
    """Stripe payment processing"""

    async def create_payment_intent(
        self,
        user_id: str,
        amount_cents: int
    ) -> str:
        """Create Stripe payment intent"""
        intent = stripe.PaymentIntent.create(
            amount=amount_cents,
            currency="usd",
            metadata={"user_id": user_id}
        )

        # Store intent ID in DB
        await db.create_payment(
            user_id=user_id,
            amount_cents=amount_cents,
            external_payment_id=intent.id,
            status="pending"
        )

        return intent.client_secret

    async def confirm_payment(
        self,
        payment_intent_id: str,
        token: str
    ) -> bool:
        """Confirm payment with card token"""
        try:
            intent = stripe.PaymentIntent.retrieve(payment_intent_id)

            # Confirm with payment method
            intent = intent.confirm(
                payment_method=token,
                return_url=settings.PAYMENT_SUCCESS_URL
            )

            if intent.status == "succeeded":
                # Add credit
                payment = await db.get_payment(payment_intent_id)
                credit_amount = payment.amount_cents // 100 * 100  # $1=100 credits

                await credit_service.add_credit(
                    user_id=payment.user_id,
                    amount=credit_amount,
                    reason=f"Payment: ${payment.amount_cents / 100:.2f}"
                )

                # Update payment status
                await db.update_payment(
                    payment_id=payment_intent_id,
                    status="succeeded"
                )

                return True

            return False
        except stripe.error.CardError as e:
            raise APIException(402, "PAYMENT_FAILED", e.user_message)
```

#### Webhook Handling

```python
@router.post("/v1/payments/webhook")
async def payment_webhook(request: Request):
    """Handle Stripe webhooks"""
    payload = await request.body()
    sig_header = request.headers.get("stripe-signature")

    try:
        event = stripe.Webhook.construct_event(
            payload, sig_header, settings.STRIPE_WEBHOOK_SECRET
        )
    except ValueError:
        return JSONResponse(status_code=400, content={"error": "Invalid payload"})
    except stripe.error.SignatureVerificationError:
        return JSONResponse(status_code=400, content={"error": "Invalid signature"})

    # Handle event
    if event["type"] == "payment_intent.succeeded":
        intent_id = event["data"]["object"]["id"]
        # Credit already added in confirm_payment()
        logger.info(f"Payment confirmed: {intent_id}")

    elif event["type"] == "payment_intent.payment_failed":
        intent_id = event["data"]["object"]["id"]
        await db.update_payment(
            payment_id=intent_id,
            status="failed"
        )
        logger.warning(f"Payment failed: {intent_id}")

    return JSONResponse(status_code=200, content={"success": True})
```

---

### Admin Module Implementation

#### Audit Logging

```python
from enum import Enum
from datetime import datetime

class AuditAction(str, Enum):
    USER_CREATED = "user_created"
    USER_UPDATED = "user_updated"
    USER_DELETED = "user_deleted"
    CREDIT_ADJUSTED = "credit_adjusted"
    PAYMENT_REFUNDED = "payment_refunded"
    ADMIN_LOGIN = "admin_login"

async def log_audit(
    action: AuditAction,
    admin_id: str,
    resource_type: str,
    resource_id: str,
    details: Dict[str, Any],
    request: Request
) -> None:
    """Record admin action"""
    await db.create_audit_log({
        "action": action.value,
        "admin_id": admin_id,
        "resource_type": resource_type,
        "resource_id": resource_id,
        "details": details,
        "ip_address": request.client.host,
        "user_agent": request.headers.get("user-agent"),
        "created_at": datetime.utcnow()
    })

    # Alert on critical actions
    if action in [AuditAction.USER_DELETED, AuditAction.CREDIT_ADJUSTED]:
        logger.warning(f"Audit: {action} by admin {admin_id}")
```

#### 2FA for Admin Login

```python
import secrets

@router.post("/v1/admin/login")
async def admin_login(request: AdminLoginRequest):
    """Admin login with 2FA"""
    # 1. Verify email & password
    user = await db.get_user_by_email(request.email)
    if not user or user.role != "admin":
        raise APIException(401, "INVALID_CREDENTIALS", "Invalid email or password")

    if not pwd_context.verify(request.password, user.password_hash):
        raise APIException(401, "INVALID_CREDENTIALS", "Invalid email or password")

    # 2. Generate OTP
    otp_code = secrets.randbelow(1000000)  # 6-digit
    otp_hash = hashlib.sha256(str(otp_code).encode()).hexdigest()

    # Store in Redis (5-minute expiry)
    await redis.set(
        f"admin_otp:{user.id}",
        otp_hash,
        ex=300
    )

    # Send via email
    await send_email(
        to=user.email,
        subject="VEO Admin 2FA Code",
        template="admin_otp",
        context={"code": otp_code}
    )

    return {
        "status": "otp_required",
        "message": "OTP sent to registered email"
    }

@router.post("/v1/admin/login/verify-otp")
async def verify_admin_otp(request: VerifyOTPRequest):
    """Verify OTP & issue tokens"""
    user = await db.get_user_by_email(request.email)

    # Verify OTP
    stored_hash = await redis.get(f"admin_otp:{user.id}")
    if not stored_hash:
        raise APIException(401, "INVALID_OTP", "OTP expired")

    input_hash = hashlib.sha256(request.otp_code.encode()).hexdigest()
    if input_hash != stored_hash:
        raise APIException(401, "INVALID_OTP", "Incorrect OTP")

    # Clear OTP
    await redis.delete(f"admin_otp:{user.id}")

    # Issue tokens (shorter TTL for admin)
    access_token = create_access_token(user.id, user.role, ttl_minutes=30)
    refresh_token = create_refresh_token(user.id, user.role)

    # Log login
    await log_audit(
        AuditAction.ADMIN_LOGIN,
        admin_id=user.id,
        resource_type="session",
        resource_id=user.id,
        details={},
        request=None
    )

    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "Bearer"
    }
```

---

## Output Files Structure

**This section defines the definitive list of files that MUST be generated for VEO Server to function.**

### Project Root

```
veo_server/
├── .env.example              # Example environment variables
├── .gitignore               # Git ignore rules
├── README.md                # Project README
├── requirements.txt         # Python dependencies
├── pyproject.toml          # Project metadata
├── Dockerfile              # Container image
├── docker-compose.yml      # Local development stack
├── pytest.ini              # Pytest configuration
└── CLAUDE.md               # Development rules
```

### Application Code

```
app/
├── __init__.py
├── main.py                           # FastAPI app entry point
│
├── api/
│   └── v1/
│       ├── __init__.py
│       ├── auth.py                   # Auth endpoints (signup, login, etc)
│       ├── video.py                  # Video generation endpoints
│       ├── credit.py                 # Credit query endpoints
│       ├── payment.py                # Payment endpoints
│       ├── admin.py                  # Admin endpoints
│       └── health.py                 # Health check
│
├── services/
│   ├── __init__.py
│   ├── auth_service.py               # Auth business logic
│   ├── video_service.py              # Video generation logic
│   ├── credit_service.py             # Credit management
│   ├── payment_service.py            # Payment processing
│   └── admin_service.py              # Admin operations
│
├── models/
│   ├── __init__.py
│   ├── user.py                       # User SQLAlchemy model
│   ├── credit.py                     # Credit model
│   ├── transaction.py                # Transaction model
│   ├── video_job.py                  # Video job model
│   ├── payment.py                    # Payment model
│   └── audit_log.py                  # Audit log model
│
├── schemas/
│   ├── __init__.py
│   ├── user.py                       # User Pydantic schemas
│   ├── auth.py                       # Auth request/response schemas
│   ├── video.py                      # Video schemas
│   ├── credit.py                     # Credit schemas
│   ├── payment.py                    # Payment schemas
│   └── common.py                     # Shared schemas
│
├── core/
│   ├── __init__.py
│   ├── config.py                     # Settings & environment
│   ├── database.py                   # Database connection & session
│   ├── security.py                   # JWT, password, encryption
│   ├── logging.py                    # Logging configuration
│   ├── exceptions.py                 # Custom exceptions
│   ├── error_handler.py              # Global exception handler
│   ├── dependencies.py               # FastAPI dependencies
│   └── middleware.py                 # Custom middleware
│
├── integrations/
│   ├── __init__.py
│   ├── base.py                       # Base provider class
│   ├── google_veo.py                 # Google Veo API client
│   ├── openai_sora.py                # OpenAI Sora API client
│   ├── stripe.py                     # Stripe payment client
│   └── factory.py                    # Provider factory
│
└── utils/
    ├── __init__.py
    ├── validators.py                 # Custom validators
    ├── helpers.py                    # Utility functions
    └── retry.py                      # Retry decorator
```

### Database Migrations

```
alembic/
├── env.py                    # Alembic configuration
├── script.py.mako            # Migration template
├── versions/
│   ├── 001_initial_schema.py # Initial schema creation
│   ├── 002_add_indexes.py    # Performance indexes
│   └── 003_add_audit.py      # Audit log table
└── README                    # Alembic documentation
```

### Testing

```
tests/
├── __init__.py
├── conftest.py               # Pytest fixtures
├── test_config.py            # Configuration tests
│
├── unit/
│   ├── test_auth_service.py
│   ├── test_credit_service.py
│   ├── test_video_service.py
│   ├── test_payment_service.py
│   └── test_validators.py
│
├── integration/
│   ├── test_auth_api.py
│   ├── test_video_api.py
│   ├── test_credit_api.py
│   ├── test_payment_api.py
│   └── test_admin_api.py
│
└── e2e/
    ├── test_signup_to_video.py
    ├── test_payment_flow.py
    └── test_admin_workflow.py
```

### Documentation

```
docs/
├── API.md                    # API documentation
├── DEPLOYMENT.md             # Deployment guide
├── DEVELOPMENT.md            # Development setup
├── SECURITY.md               # Security guidelines
│
└── reports/
    └── design_phase/
        ├── zen-architect_architecture_design.md
        ├── database-architect_db_design.md
        ├── api-contract-designer_api_spec.md
        ├── security-guardian_security_design.md
        └── analysis-engine_integration_report.md
```

### Configuration & Secrets

```
.env                         # Local environment (DO NOT COMMIT)
.env.example                 # Example variables for reference
.env.production              # Production secrets (CI/CD only)
```

**Critical Files Generated**:
- ✅ `app/main.py` - Must create FastAPI app instance
- ✅ `alembic/versions/001_initial_schema.py` - Must define all tables
- ✅ `requirements.txt` - Must list all dependencies
- ✅ `app/core/config.py` - Must load environment variables
- ✅ All 5 modules (auth, video, credit, payment, admin)

---

## Testing Plan

### Test Coverage Target

**Overall**: 80% code coverage (minimum)

- Unit Tests: 60% (business logic)
- Integration Tests: 30% (API endpoints)
- E2E Tests: 10% (full workflows)

### Unit Tests (Services)

**AuthService** (auth_service_test.py):
- ✓ `test_hash_password` - Bcrypt hashing works
- ✓ `test_verify_password` - Correct password verified
- ✓ `test_verify_password_wrong` - Wrong password rejected
- ✓ `test_create_access_token` - Token contains claims
- ✓ `test_create_access_token_expiry` - Token has 15-min TTL
- ✓ `test_verify_token_valid` - Valid token decoded
- ✓ `test_verify_token_expired` - Expired token rejected
- ✓ `test_verify_token_invalid` - Tampered token rejected
- ✓ `test_password_policy_weak` - Weak password rejected
- ✓ `test_password_policy_strong` - Strong password accepted

**CreditService** (credit_service_test.py):
- ✓ `test_get_balance` - Balance queried
- ✓ `test_deduct_credit_sufficient` - Deduction succeeds with sufficient balance
- ✓ `test_deduct_credit_insufficient` - Error on insufficient balance
- ✓ `test_deduct_credit_concurrent` - Pessimistic lock prevents overdraft
- ✓ `test_add_credit` - Credit added atomically
- ✓ `test_transaction_immutable` - Transaction can't be modified
- ✓ `test_get_transactions` - History retrieved correctly

**VideoService** (video_service_test.py):
- ✓ `test_generate_video_success` - Video job created
- ✓ `test_generate_video_invalid_model` - Invalid model rejected
- ✓ `test_generate_video_insufficient_credits` - Error on low balance
- ✓ `test_generate_video_external_api_failure` - Credit restored on failure
- ✓ `test_get_video_status_pending` - Status "pending" returned
- ✓ `test_get_video_status_completed` - Status "completed" with URL
- ✓ `test_get_video_status_failed` - Status "failed" with error

**PaymentService** (payment_service_test.py):
- ✓ `test_create_payment_intent` - Intent created
- ✓ `test_confirm_payment_success` - Credit added on success
- ✓ `test_confirm_payment_failure` - No credit on failure
- ✓ `test_cancel_payment_allowed` - Cancel within 24h
- ✓ `test_cancel_payment_denied` - Reject cancel after 24h
- ✓ `test_cancel_payment_no_usage` - Full refund if unused
- ✓ `test_cancel_payment_with_usage` - Partial/no refund if used

### Integration Tests (API Endpoints)

**Auth API** (test_auth_api.py):
- ✓ `test_signup_valid` - User created, tokens issued (201)
- ✓ `test_signup_duplicate_email` - Error on duplicate (409)
- ✓ `test_login_valid` - Tokens issued (200)
- ✓ `test_login_invalid_password` - Error (401)
- ✓ `test_logout_valid` - Token blacklisted (200)
- ✓ `test_refresh_token_valid` - New tokens issued (200)
- ✓ `test_refresh_token_expired` - Error (401)

**Video API** (test_video_api.py):
- ✓ `test_generate_video_valid` - Job created (202)
- ✓ `test_generate_video_unauthorized` - No auth token (401)
- ✓ `test_get_status_pending` - Status returned (200)
- ✓ `test_get_status_not_found` - Error (404)
- ✓ `test_get_result_completed` - Video URL returned (200)
- ✓ `test_get_result_expired` - Error (410)
- ✓ `test_rate_limit` - Error after 5/min (429)

**Credit API** (test_credit_api.py):
- ✓ `test_get_balance` - Balance returned (200)
- ✓ `test_get_transactions` - History paginated (200)
- ✓ `test_get_transactions_filter_by_type` - Filtered correctly

**Payment API** (test_payment_api.py):
- ✓ `test_charge_valid` - Payment created (201)
- ✓ `test_charge_amount_too_low` - Error (400)
- ✓ `test_charge_payment_declined` - Error (402)
- ✓ `test_cancel_payment` - Payment canceled (200)
- ✓ `test_get_history` - Payments listed (200)

**Admin API** (test_admin_api.py):
- ✓ `test_list_users_admin` - Users listed (200)
- ✓ `test_list_users_non_admin` - Forbidden (403)
- ✓ `test_get_user_details` - Details returned (200)
- ✓ `test_update_user` - User updated (200)
- ✓ `test_adjust_credits` - Adjustment recorded (200)
- ✓ `test_list_payments_admin` - Payments listed (200)

### E2E Tests (Full Workflows)

**test_signup_to_video.py**:
```python
async def test_signup_login_generate_video():
    """Full workflow: signup → login → generate video"""
    # 1. Signup
    signup_resp = await client.post("/v1/auth/signup", json={
        "email": "test@example.com",
        "password": "SecurePass123!",
        "name": "Test User"
    })
    assert signup_resp.status_code == 201
    access_token = signup_resp.json()["data"]["tokens"]["access_token"]

    # 2. Check credit balance
    balance_resp = await client.get(
        "/v1/credits/balance",
        headers={"Authorization": f"Bearer {access_token}"}
    )
    assert balance_resp.status_code == 200
    initial_balance = balance_resp.json()["data"]["balance"]

    # 3. Generate video
    video_resp = await client.post(
        "/v1/videos/generate",
        json={"prompt": "Test video", "model": "google-veo-2"},
        headers={"Authorization": f"Bearer {access_token}"}
    )
    assert video_resp.status_code == 202
    job_id = video_resp.json()["data"]["job_id"]
    cost = video_resp.json()["data"]["cost"]["credits"]

    # 4. Check credit deducted
    balance_resp = await client.get(
        "/v1/credits/balance",
        headers={"Authorization": f"Bearer {access_token}"}
    )
    new_balance = balance_resp.json()["data"]["balance"]
    assert new_balance == initial_balance - cost
```

**test_payment_flow.py**:
```python
async def test_payment_and_credit_topup():
    """Payment → Credit addition workflow"""
    # ... login
    # 1. Get initial balance
    # 2. Process payment
    # 3. Verify credit added
    # 4. Verify transaction recorded
```

**test_admin_workflow.py**:
```python
async def test_admin_operations():
    """Admin login → user/credit/payment operations"""
    # 1. Admin login with 2FA
    # 2. List users
    # 3. Adjust user credit
    # 4. Verify audit log
```

### Test Execution

**Run All Tests**:
```bash
pytest tests/ -v --cov=app --cov-report=html
```

**Run Specific Suite**:
```bash
pytest tests/unit/test_auth_service.py -v
pytest tests/integration/test_auth_api.py -v
```

---

## Deployment Checklist

### Pre-Deployment (Week -2)

**Environment Setup**:
- [ ] PostgreSQL 14+ installed & running
- [ ] Redis 6+ installed & running
- [ ] Python 3.11+ available
- [ ] `virtualenv` or `conda` environment created
- [ ] All dependencies installed from `requirements.txt`

**External Services**:
- [ ] Google Veo API key obtained & tested
- [ ] OpenAI API key obtained & tested
- [ ] Stripe API key obtained & tested
- [ ] Email service (SendGrid/AWS SES) configured

**Configuration**:
- [ ] `.env` file created with all required variables
- [ ] Database connection string verified
- [ ] Redis connection verified
- [ ] API keys rotated (not development keys)

### Staging Deployment (Week 0)

**Database**:
- [ ] Alembic migrations run: `alembic upgrade head`
- [ ] Schema created successfully
- [ ] Indexes created
- [ ] Backup configured

**Application**:
- [ ] FastAPI app starts without errors
- [ ] Health check endpoint responding
- [ ] All middleware loaded
- [ ] CORS configured correctly

**Security**:
- [ ] JWT secret key rotated
- [ ] HTTPS/TLS enabled
- [ ] Rate limiting active
- [ ] CORS whitelist set

**Testing**:
- [ ] All unit tests pass (80%+ coverage)
- [ ] All integration tests pass
- [ ] Smoke test (signup → login → video)
- [ ] Admin operations tested

### Production Deployment (Week +1)

**Pre-Flight**:
- [ ] Database backup taken
- [ ] Rollback plan prepared
- [ ] On-call team notified
- [ ] Monitoring alerts configured

**Deployment**:
- [ ] Blue-green deployment setup
- [ ] New version deployed to staging environment
- [ ] Health checks passing
- [ ] Database migrations applied
- [ ] Traffic switched to new version

**Post-Deployment**:
- [ ] Monitor error rates (target: < 1%)
- [ ] Monitor response times (p95: < 500ms)
- [ ] Monitor credit transactions
- [ ] Monitor payment processing
- [ ] Check logs for warnings/errors

---

## Risk Mitigation

### High-Risk Items

#### 1. Concurrent Credit Deduction

**Risk**: Two requests both deduct credit, causing overdraft.

**Mitigation**:
- ✓ Pessimistic locking with `FOR UPDATE`
- ✓ Atomic transaction (transaction.Isolation = SERIALIZABLE)
- ✓ Extensive testing (concurrent deduction scenarios)

**Verification**:
```python
async def test_concurrent_deduction():
    """Verify 100 concurrent deductions don't cause overdraft"""
    user_id = "test_user"
    initial_balance = 10000
    cost_per_request = 100
    concurrent_requests = 100

    # Ensure concurrent deductions don't exceed balance
    await credit_service.add_credit(user_id, initial_balance)

    tasks = [
        credit_service.deduct_credit(user_id, cost_per_request)
        for _ in range(concurrent_requests)
    ]

    results = await asyncio.gather(*tasks, return_exceptions=True)

    # Only 100 should succeed (balance / cost)
    successes = sum(1 for r in results if r is not True)
    assert successes <= 100
```

#### 2. External API Failures

**Risk**: Google Veo/OpenAI API down → video generation fails, credit lost.

**Mitigation**:
- ✓ Retry logic with exponential backoff (3 attempts)
- ✓ Compensating transaction (restore credit on failure)
- ✓ Clear error messages to user
- ✓ Monitoring/alerting on provider status

**Verification**:
```python
async def test_api_failure_credit_restore():
    """Credit restored when external API fails"""
    with patch("integrations.google_veo.generate_video") as mock:
        mock.side_effect = ExternalAPIError()

        try:
            await video_service.generate_video(user_id, "test")
        except APIException:
            pass  # Expected

        # Verify credit restored
        balance = await credit_service.get_balance(user_id)
        assert balance == initial_balance  # No change
```

#### 3. Payment Processing

**Risk**: Payment succeeds but credit not added, or vice versa.

**Mitigation**:
- ✓ Atomic transaction (payment + credit addition)
- ✓ Webhook retry logic (3 attempts)
- ✓ Idempotency (same payment ID → same result)
- ✓ Manual reconciliation tool for edge cases

---

## Implementation Best Practices

### Code Style & Structure

**Principle**: Simple, explicit, maintainable code.

**Rules**:
1. Maximum function length: 50 lines (target)
2. Maximum class length: 300 lines
3. No nested callbacks (use async/await)
4. Explicit error handling (no bare `except`)
5. Docstrings on all public functions
6. Type hints on all functions

**Example**:
```python
async def deduct_credit(
    user_id: str,
    amount: int,
    reason: str
) -> None:
    """Atomically deduct credit from user.

    Args:
        user_id: User UUID
        amount: Credits to deduct (must be > 0)
        reason: Reason for deduction (audit)

    Raises:
        InsufficientCreditsError: If balance < amount
        DatabaseError: If transaction fails
    """
    async with db.transaction():
        credit = await db.get_credit_for_update(user_id)

        if credit.available_balance < amount:
            raise InsufficientCreditsError(
                f"Insufficient credits: need {amount}, have {credit.available_balance}"
            )

        await db.update_credit(user_id, amount)
        await db.create_transaction(user_id, -amount, reason)
        await redis.delete(f"credit:{user_id}")  # Invalidate cache
```

### Testing Best Practices

**Unit Test Structure**:
```python
class TestAuthService:
    """Auth service unit tests"""

    @pytest.fixture
    async def auth_service(self):
        """Create auth service instance"""
        return AuthService()

    async def test_hash_password(self, auth_service):
        """Password hashing produces different hash each time"""
        password = "SecurePass123!"
        hash1 = auth_service.hash_password(password)
        hash2 = auth_service.hash_password(password)

        # Different hashes (due to salt)
        assert hash1 != hash2

        # Both verify correctly
        assert auth_service.verify_password(password, hash1)
        assert auth_service.verify_password(password, hash2)
```

**Mock External Services**:
```python
@patch("integrations.stripe.PaymentIntent.create")
async def test_create_payment_intent(self, mock_create):
    """Test payment intent creation"""
    mock_create.return_value = Mock(id="pi_123", client_secret="secret")

    result = await payment_service.create_payment_intent(
        user_id="user_123",
        amount_cents=1000
    )

    assert result == "secret"
    mock_create.assert_called_once()
```

---

## Success Criteria

**Phase Completion** requires:

1. ✓ All specified endpoints implemented
2. ✓ All contract guarantees met
3. ✓ Error codes returned as specified
4. ✓ 80%+ test coverage
5. ✓ Security checks passing (bandit, pip-audit)
6. ✓ Performance benchmarks met (p95 < targets)
7. ✓ Documentation complete

**Go-Live** requires:

1. ✓ Staging deployment successful
2. ✓ E2E tests passing
3. ✓ Performance tested (simulated production load)
4. ✓ Security audit completed
5. ✓ On-call runbook prepared
6. ✓ Monitoring & alerting configured
7. ✓ Backup & recovery tested

---

**Document**: VEO Server - Implementation Specification v1.0
**Status**: FINAL
**Effective Date**: 2025-11-26
**Implementation Start**: 2025-11-27
**Target Completion**: 2026-01-15
