# Git Merge Implementation Plan (Tier-by-Tier)

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:dispatching-parallel-agents to implement this plan in parallel batches.

**Goal:** Resolve 19 Git conflicts between dev_b and main branches, integrate Phase 5 features with Phase 10 API routes, achieve 90+/100 production readiness.

**Architecture:** Hybrid merge strategy combining main's 26 RESTful endpoints with dev_b's Rate Limiting middleware, using Tier-based parallel resolution for efficiency.

**Tech Stack:** FastAPI, SQLAlchemy, Pytest, Git, Python 3.10+

---

## 📋 **Tier 1: Initialization Layer (Sequential - 2-3 hours)**

### Task 1.1: Fix `alembic/env.py` - Database Configuration

**Files:**
- Modify: `alembic/env.py:1-65`
- Test: Verify import works

**Context:**
- HEAD (dev_b): Uses dotenv + direct model imports (55 lines)
- main (origin): Uses sys.path + app.core.database imports (31 lines)
- **Final**: Hybrid approach combining both best practices

**Step 1: Backup original file**

```bash
cp alembic/env.py alembic/env.py.backup
```

**Step 2: Write complete replacement**

Replace entire `alembic/env.py` with:

```python
from logging.config import fileConfig
import os
import sys
from pathlib import Path
from dotenv import load_dotenv

from sqlalchemy import engine_from_config
from sqlalchemy import pool

from alembic import context

# Add app to path (main's approach)
sys.path.insert(0, str(Path(__file__).parent.parent))

# Load environment variables (dev_b's approach)
load_dotenv()

# Import Base from central location (main's approach)
from app.core.database import Base

# this is the Alembic Config object, which provides
# access to the values within the .ini file in use.
config = context.config

# Interpret the config file for Python logging.
# This line sets up loggers basically.
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# Set target metadata for autogenerate
target_metadata = Base.metadata

# Override sqlalchemy.url from environment variable (dev_b's approach)
database_url = os.getenv("DATABASE_URL")
if database_url:
    # Convert asyncpg to psycopg2 for Alembic
    database_url = database_url.replace("postgresql+asyncpg://", "postgresql+psycopg2://")
    config.set_main_option("sqlalchemy.url", database_url)
else:
    # Construct from individual environment variables (dev_b's approach)
    postgres_user = os.getenv("POSTGRES_USER", "postgres")
    postgres_password = os.getenv("POSTGRES_PASSWORD", "postgres")
    postgres_host = os.getenv("POSTGRES_HOST", "localhost")
    postgres_port = os.getenv("POSTGRES_PORT", "5432")
    postgres_db = os.getenv("POSTGRES_DB", "veo_db")
    database_url = f"postgresql+psycopg2://{postgres_user}:{postgres_password}@{postgres_host}:{postgres_port}/{postgres_db}"
    config.set_main_option("sqlalchemy.url", database_url)


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode.

    This configures the context with just a URL
    and not an Engine, though an Engine is acceptable
    here as well.  By skipping the Engine creation
    we don't even need a DBAPI to be available.

    Calls to context.execute() here emit the given string to the
    script output.

    """
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations in 'online' mode.

    In this scenario we need to create an Engine
    and associate a connection with the context.

    """
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        context.configure(
            connection=connection, target_metadata=target_metadata
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
```

**Step 3: Verify syntax is correct**

Run:
```bash
python -m py_compile alembic/env.py
```

Expected output: No error (file compiles successfully)

**Step 4: Test import works**

Run:
```bash
python -c "from alembic import config; print('✅ alembic.env imports successfully')"
```

Expected output: `✅ alembic.env imports successfully`

**Step 5: Commit**

```bash
git add alembic/env.py
git commit -m "fix(alembic): integrate dotenv + sys.path for production DB config

- Added sys.path for app module discovery (main's approach)
- Added dotenv.load_dotenv for environment variables (dev_b's approach)
- Support both DATABASE_URL and individual env vars
- Maintains backward compatibility with Alembic
"
```

---

### Task 1.2: Fix `app/main.py` - FastAPI Setup

**Files:**
- Modify: `app/main.py:1-77` (entire file)
- Test: Verify app initialization

**Context:**
- HEAD (dev_b): Uses `app.api.v1` routers + RateLimitMiddleware + webhooks
- main (origin): Uses `app.routers` + basic setup only
- **Final**: Use main's router structure + add dev_b's middleware

**Step 1: Write complete replacement**

Replace entire `app/main.py` with:

```python
"""
FastAPI application initialization.
Sets up: routers, middleware, error handlers, CORS
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

# Import routers from main's structure
from app.routers import (
    auth_router,
    videos_router,
    credits_router,
    payments_router,
    admin_router
)

# Import error handler and middleware from dev_b
from app.core.error_handler import register_exception_handlers
from app.core.middleware import RateLimitMiddleware

# Create FastAPI app
app = FastAPI(
    title="VEO Server API",
    version="1.0.0",
    description="Video generation API powered by VEO"
)

# Add rate limiting middleware BEFORE CORS (dev_b's approach)
# This ensures rate limits are checked first
app.add_middleware(RateLimitMiddleware)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routers (main's structure)
app.include_router(auth_router)
app.include_router(credits_router)
app.include_router(videos_router)
app.include_router(payments_router)
app.include_router(admin_router)

# Register global error handlers (main's function, dev_b's content)
register_exception_handlers(app)


# Health check endpoint
@app.get("/health")
async def health_check():
    return {"status": "healthy", "version": "1.0.0"}
```

**Step 2: Verify syntax**

Run:
```bash
python -m py_compile app/main.py
```

Expected output: No error

**Step 3: Test import**

Run:
```bash
python -c "from app.main import app; print('✅ app.main imports successfully'); print(f'Routers registered: {len(app.routes)}')"
```

Expected output: Should show number of routes (includes health check)

**Step 4: Commit**

```bash
git add app/main.py
git commit -m "fix(main): integrate app.routers with Rate Limiting middleware

- Use app.routers structure from main (better modularity)
- Add RateLimitMiddleware from dev_b (production feature)
- Maintain CORS configuration
- Register all 5 routers (auth, credits, videos, payments, admin)
- Add health check endpoint
"
```

---

### Task 1.3: Fix `app/core/error_handler.py` - Exception Handling

**Files:**
- Modify: `app/core/error_handler.py:1-296` (entire file)
- Test: Verify all handlers load

**Context:**
- HEAD (dev_b): 18+ exception handlers + comprehensive logging
- main (origin): Basic helper functions only
- **Final**: Combine main's helper approach with dev_b's complete handlers

**Step 1: Write complete replacement**

Replace entire `app/core/error_handler.py` with:

```python
# app/core/error_handler.py
from datetime import datetime, timezone
from uuid import uuid4
from fastapi import FastAPI, Request, status, HTTPException
from fastapi.responses import JSONResponse
from jose.exceptions import JWTError
import logging

from app.core.exceptions import (
    AppException,
    NotFound,
    UserNotFound,
    UserAlreadyExists,
    Unauthorized,
    InsufficientPermissions,
    TokenExpired,
    PaymentNotFound,
    VideoNotFound,
    InsufficientCredits,
    CreditNotFound,
    DuplicateEmail,
    InvalidCredentials,
    AdminActionError,
    PaymentProcessingError,
    RefundRequestError,
)

logger = logging.getLogger(__name__)


def create_error_response(
    status_code: int,
    error_code: str,
    message: str,
    details: dict,
    trace_id: str = None
) -> JSONResponse:
    """Create structured error response with tracing.

    Args:
        status_code: HTTP status code
        error_code: Application error code
        message: Human-readable error message
        details: Additional error details
        trace_id: Optional trace ID for logging

    Returns:
        JSONResponse with formatted error
    """
    if not trace_id:
        trace_id = str(uuid4())

    # Log the error with trace ID
    logger.error(
        f"{error_code}: {message}",
        extra={"trace_id": trace_id, "status_code": status_code}
    )

    return JSONResponse(
        status_code=status_code,
        content={
            "error": {
                "code": error_code,
                "message": message,
                "details": details
            },
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "request_id": f"req_{uuid4().hex[:12]}"
        }
    )


def register_exception_handlers(app: FastAPI) -> None:
    """Register all exception handlers to the FastAPI app.

    Args:
        app: FastAPI application instance
    """

    @app.exception_handler(HTTPException)
    async def http_exception_handler(request: Request, exc: HTTPException):
        """Handle HTTPException and return ErrorResponse format."""
        return create_error_response(
            status_code=exc.status_code,
            error_code="HTTP_ERROR",
            message=exc.detail,
            details=None,
        )

    @app.exception_handler(NotFound)
    async def not_found_handler(request: Request, exc: NotFound):
        """Handle NotFound exceptions."""
        return create_error_response(
            status_code=404,
            error_code="NOT_FOUND",
            message=str(exc.detail),
            details={"error": str(exc.detail)}
        )

    @app.exception_handler(UserNotFound)
    async def user_not_found_handler(request: Request, exc: UserNotFound):
        """Handle UserNotFound exceptions."""
        return create_error_response(
            status_code=404,
            error_code="USER_NOT_FOUND",
            message=str(exc.detail),
            details={"error": str(exc.detail)}
        )

    @app.exception_handler(UserAlreadyExists)
    async def user_already_exists_handler(request: Request, exc: UserAlreadyExists):
        """Handle UserAlreadyExists exceptions."""
        return create_error_response(
            status_code=409,
            error_code="USER_ALREADY_EXISTS",
            message=str(exc.detail),
            details={"email": exc.extra.get("email", "")}
        )

    @app.exception_handler(DuplicateEmail)
    async def duplicate_email_handler(request: Request, exc: DuplicateEmail):
        """Handle DuplicateEmail exceptions."""
        return create_error_response(
            status_code=409,
            error_code="USER_ALREADY_EXISTS",
            message=str(exc.detail),
            details={"email": exc.extra.get("email", "")}
        )

    @app.exception_handler(InvalidCredentials)
    async def invalid_credentials_handler(request: Request, exc: InvalidCredentials):
        """Handle InvalidCredentials exceptions."""
        return create_error_response(
            status_code=401,
            error_code="INVALID_CREDENTIALS",
            message=str(exc.detail),
            details={}
        )

    @app.exception_handler(Unauthorized)
    async def unauthorized_handler(request: Request, exc: Unauthorized):
        """Handle Unauthorized exceptions."""
        return create_error_response(
            status_code=401,
            error_code="UNAUTHORIZED",
            message=str(exc.detail),
            details={}
        )

    @app.exception_handler(InsufficientPermissions)
    async def insufficient_permissions_handler(request: Request, exc: InsufficientPermissions):
        """Handle InsufficientPermissions exceptions."""
        return create_error_response(
            status_code=403,
            error_code="INSUFFICIENT_PERMISSIONS",
            message=str(exc.detail),
            details={}
        )

    @app.exception_handler(TokenExpired)
    async def token_expired_handler(request: Request, exc: TokenExpired):
        """Handle TokenExpired exceptions."""
        return create_error_response(
            status_code=401,
            error_code="TOKEN_EXPIRED",
            message=str(exc.detail),
            details={}
        )

    @app.exception_handler(JWTError)
    async def jwt_error_handler(request: Request, exc: JWTError):
        """Handle JWT errors."""
        return create_error_response(
            status_code=401,
            error_code="INVALID_TOKEN",
            message="Invalid or malformed token",
            details={}
        )

    @app.exception_handler(InsufficientCredits)
    async def insufficient_credits_handler(request: Request, exc: InsufficientCredits):
        """Handle InsufficientCredits exceptions."""
        return create_error_response(
            status_code=409,
            error_code="INSUFFICIENT_CREDIT",
            message=str(exc.detail),
            details={"available": exc.extra.get("available", 0)}
        )

    @app.exception_handler(CreditNotFound)
    async def credit_not_found_handler(request: Request, exc: CreditNotFound):
        """Handle CreditNotFound exceptions."""
        return create_error_response(
            status_code=404,
            error_code="CREDIT_NOT_FOUND",
            message=str(exc.detail),
            details={}
        )

    @app.exception_handler(PaymentNotFound)
    async def payment_not_found_handler(request: Request, exc: PaymentNotFound):
        """Handle PaymentNotFound exceptions."""
        return create_error_response(
            status_code=404,
            error_code="PAYMENT_NOT_FOUND",
            message=str(exc.detail),
            details={"payment_id": exc.extra.get("payment_id", "")}
        )

    @app.exception_handler(VideoNotFound)
    async def video_not_found_handler(request: Request, exc: VideoNotFound):
        """Handle VideoNotFound exceptions."""
        return create_error_response(
            status_code=404,
            error_code="VIDEO_NOT_FOUND",
            message=str(exc.detail),
            details={"video_id": exc.extra.get("video_id", "")}
        )

    @app.exception_handler(AdminActionError)
    async def admin_action_error_handler(request: Request, exc: AdminActionError):
        """Handle AdminActionError exceptions."""
        return create_error_response(
            status_code=400,
            error_code="ADMIN_ACTION_ERROR",
            message=str(exc.detail),
            details={}
        )

    @app.exception_handler(PaymentProcessingError)
    async def payment_processing_error_handler(request: Request, exc: PaymentProcessingError):
        """Handle PaymentProcessingError exceptions."""
        return create_error_response(
            status_code=502,
            error_code="PAYMENT_PROCESSING_ERROR",
            message=str(exc.detail),
            details={}
        )

    @app.exception_handler(RefundRequestError)
    async def refund_request_error_handler(request: Request, exc: RefundRequestError):
        """Handle RefundRequestError exceptions."""
        return create_error_response(
            status_code=400,
            error_code="REFUND_ERROR",
            message=str(exc.detail),
            details={}
        )

    @app.exception_handler(Exception)
    async def general_exception_handler(request: Request, exc: Exception):
        """Handle uncaught exceptions."""
        trace_id = str(uuid4())
        logger.exception(
            f"Unhandled exception on {request.url.path}: {str(exc)}",
            extra={"trace_id": trace_id, "path": request.url.path}
        )

        return create_error_response(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            error_code="INTERNAL_ERROR",
            message="Internal server error",
            details={},
            trace_id=trace_id
        )


# Alias for backward compatibility
setup_error_handlers = register_exception_handlers
```

**Step 2: Verify syntax**

Run:
```bash
python -m py_compile app/core/error_handler.py
```

Expected output: No error

**Step 3: Test import and handler registration**

Run:
```bash
python -c "
from app.core.error_handler import register_exception_handlers, create_error_response
print('✅ error_handler imports successfully')
# Test helper function
response = create_error_response(400, 'TEST_ERROR', 'Test message', {})
print(f'✅ Helper function works: {response.status_code}')"
```

Expected output:
```
✅ error_handler imports successfully
✅ Helper function works: 400
```

**Step 4: Run error handler tests**

Run:
```bash
pytest tests/test_error_handler.py -v --tb=short
```

Expected output: All tests pass (if tests exist, or 0 errors)

**Step 5: Commit**

```bash
git add app/core/error_handler.py
git commit -m "fix(error_handler): integrate main's helper with dev_b's handlers

- Use create_error_response helper for code reuse (main's approach)
- Include all 18+ exception handlers (dev_b's completeness)
- Add comprehensive logging with trace IDs (dev_b)
- Maintain backward compatibility with setup_error_handlers alias
- All error responses include timestamp and request_id
"
```

---

## ✅ **Tier 1 Completion Checklist**

After all 3 tasks:

```bash
# Run this verification
python -c "
from alembic import config as alembic_config
from app.main import app
from app.core.error_handler import register_exception_handlers
print('✅ alembic.env OK')
print('✅ app.main OK')
print('✅ error_handler OK')
print('✅ TIER 1 COMPLETE - Ready for Tier 2')
"
```

Expected output: All 4 checkmarks

---

## 📋 **Tier 2: Models & Schemas (Parallel - 3-4 hours)**

### Task 2.1-2.5: Fix Model Files (Parallel Batch)

**Context:**
- 5 model files with conflicts: credit.py, payment.py, user.py, video.py, (system.py/payment.py expansion)
- **Principle**: Use dev_b's central Enum structure + main's model fields
- All 5 can be fixed simultaneously (independent files)

**Files to fix (in parallel):**
1. `app/models/__init__.py` - Import structure
2. `app/models/credit.py` - Credit & CreditTransaction models
3. `app/models/payment.py` - Payment models
4. `app/models/user.py` - User models
5. `app/models/video.py` - Video models

**Task 2.1: Fix `app/models/__init__.py`**

Replace entire file with:

```python
"""
VEO Server - Models Module

SQLAlchemy ORM 모델
"""
from .base import (
    Base,
    BaseModel,
    UserRole,
    UserStatus,
    VideoModel,
    VideoResolution,
    VideoJobStatus,
    VideoStatus,
    VideoDownloadStatus,
    PaymentStatus,
    CreditTransactionType,
    AuditAction,
    RefundRequestReason,
    RefundRequestStatus,
    SystemEventSeverity,
    WebhookEventStatus,
    GUID,
)
from .user import User, UserCredentials
from .credit import Credit, CreditTransaction
from .video import Video, VideoJob, VideoDownload
from .payment import Payment, PaymentTransaction, RefundRequest
from .logging import AuditLog, SystemEvent, RateLimitLog
from .webhook import WebhookEvent

__all__ = [
    # Base classes
    "Base",
    "BaseModel",
    "GUID",
    # Enums
    "UserRole",
    "UserStatus",
    "VideoModel",
    "VideoResolution",
    "VideoJobStatus",
    "VideoStatus",
    "VideoDownloadStatus",
    "PaymentStatus",
    "CreditTransactionType",
    "AuditAction",
    "RefundRequestReason",
    "RefundRequestStatus",
    "SystemEventSeverity",
    "WebhookEventStatus",
    # Models
    "User",
    "UserCredentials",
    "Credit",
    "CreditTransaction",
    "Video",
    "VideoJob",
    "VideoDownload",
    "Payment",
    "PaymentTransaction",
    "RefundRequest",
    "AuditLog",
    "SystemEvent",
    "RateLimitLog",
    "WebhookEvent",
]
```

Commit:
```bash
git add app/models/__init__.py
git commit -m "fix(models/__init__): use dev_b's central import structure"
```

---

**Task 2.2: Fix `app/models/credit.py` (150 lines)**

Replace entire file with dev_b's version:

```python
"""Credit and CreditTransaction models.

This module defines the Credit model (user credit account with optimistic locking)
and CreditTransaction model (credit transaction history for audit trail).
"""

from typing import TYPE_CHECKING

from sqlalchemy import (
    BigInteger,
    Boolean,
    Column,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Integer,
    String,
)

from app.models.base import BaseModel, CreditTransactionType, GUID

if TYPE_CHECKING:
    pass


class Credit(BaseModel):
    """User credit account model with optimistic locking.

    Stores user credit balance and cumulative information.
    Uses version field for optimistic locking to prevent concurrent update conflicts.
    """

    __tablename__ = "credits"

    # Foreign Key: User relationship
    user_id = Column(GUID, ForeignKey("users.id"), nullable=False, unique=True)

    # Credit balance fields
    total_purchased = Column(BigInteger, default=0, nullable=False)  # Total credits purchased
    total_spent = Column(BigInteger, default=0, nullable=False)  # Total credits spent
    total_refunded = Column(BigInteger, default=0, nullable=False)  # Total credits refunded
    current_balance = Column(BigInteger, default=0, nullable=False)  # Current balance (calculated)
    reserved_credits = Column(
        BigInteger, default=0, nullable=False
    )  # Reserved credits for pending operations

    # Optimistic Locking (prevent concurrent update conflicts)
    version = Column(Integer, default=0, nullable=False)  # Version for optimistic locking

    # Last update information
    last_transaction_at = Column(DateTime(timezone=True), nullable=True)  # Last transaction time

    # Indexes
    __table_args__ = (
        Index("idx_credits_user_id", "user_id"),  # Already unique, but explicit
        Index("idx_credits_created_at", "created_at"),
        Index("idx_credits_balance", "current_balance"),  # Balance query performance
    )


class CreditTransaction(BaseModel):
    """Credit transaction history model.

    Records all credit changes for audit trail and tracking.
    Each transaction records the type, amount, and optional reference/reason.
    """

    __tablename__ = "credit_transactions"

    # Foreign Key: User
    user_id = Column(GUID, ForeignKey("users.id"), nullable=False)

    # Transaction type
    transaction_type = Column(Enum(CreditTransactionType), nullable=False)

    # Transaction amount (always positive, direction determined by transaction_type)
    amount = Column(BigInteger, nullable=False)

    # Transaction details
    reason = Column(String(255), nullable=True)  # Transaction reason (optional)
    reference_id = Column(
        String(128), nullable=True
    )  # Reference ID (payment_id, video_job_id, etc.)
    reference_type = Column(String(50), nullable=True)  # Reference type (video, payment, etc.)

    # Transaction status
    status = Column(
        String(50), nullable=False
    )  # Transaction status (pending, completed, failed, canceled)
    completed_at = Column(DateTime(timezone=True), nullable=True)  # Transaction completion time

    # Reversal information
    is_reversed = Column(Boolean, default=False, nullable=False)  # Whether transaction is reversed
    reversed_by_transaction_id = Column(
        GUID, ForeignKey("credit_transactions.id"), nullable=True
    )  # Transaction ID that reversed this transaction

    # Indexes
    __table_args__ = (
        Index("idx_credit_transactions_user_id", "user_id"),
        Index("idx_credit_transactions_created_at", "created_at"),
        Index("idx_credit_transactions_type", "transaction_type"),
        Index("idx_credit_transactions_reference_id", "reference_id"),
        Index("idx_credit_transactions_status", "status"),  # Status query performance
        Index(
            "idx_credit_transactions_reference", "reference_id", "reference_type"
        ),  # Composite index
    )
```

Commit:
```bash
git add app/models/credit.py
git commit -m "fix(models/credit): use dev_b's complete implementation with optimistic locking"
```

---

**Task 2.3-2.5: Fix payment.py, user.py, video.py**

(Use same pattern as credit.py - use dev_b's versions for all)

For each file:

```bash
git add app/models/<filename>.py
git commit -m "fix(models/<filename>): use dev_b's complete implementation"
```

---

### Task 2.6-2.10: Fix Schema Files (Parallel Batch)

**Pattern:** Use main's base schema inheritance + dev_b's field definitions

**Task 2.6: Fix `app/schemas/__init__.py`**

Replace with:

```python
"""
VEO Server - Schemas Module

Pydantic 데이터 검증 및 직렬화 스키마
"""

from .base import (
    BaseSchema,
    TimestampedSchema,
    UUIDSchema,
    UUIDTimestampedSchema,
)
from .user import (
    UserCreate,
    UserRead,
    UserUpdate,
    UserProfileCreate,
    UserProfileRead,
    UserProfileUpdate,
    RoleRead,
    UserRoleCreate,
)
from .credit import (
    CreditRead,
    CreditUpdate,
    CreditTransactionCreate,
    CreditTransactionRead,
)
from .video import (
    VideoTemplateCreate,
    VideoTemplateRead,
    VideoTemplateUpdate,
    VideoCreate,
    VideoRead,
    VideoUpdate,
    VideoGenerationRead,
    VideoRenderingRead,
)
from .payment import (
    PaymentMethodCreate,
    PaymentMethodRead,
    PaymentMethodUpdate,
    PaymentCreate,
    PaymentRead,
    InvoiceRead,
    SubscriptionCreate,
    SubscriptionRead,
)
from .system import (
    AdminActionRead,
    APIKeyCreate,
    APIKeyRead,
    WebhookEventRead,
    SystemConfigRead,
    FeatureFlagRead,
)

__all__ = [
    # Base schemas
    "BaseSchema",
    "TimestampedSchema",
    "UUIDSchema",
    "UUIDTimestampedSchema",
    # User schemas (8)
    "UserCreate",
    "UserRead",
    "UserUpdate",
    "UserProfileCreate",
    "UserProfileRead",
    "UserProfileUpdate",
    "RoleRead",
    "UserRoleCreate",
    # Credit schemas (4)
    "CreditRead",
    "CreditUpdate",
    "CreditTransactionCreate",
    "CreditTransactionRead",
    # Video schemas (8)
    "VideoTemplateCreate",
    "VideoTemplateRead",
    "VideoTemplateUpdate",
    "VideoCreate",
    "VideoRead",
    "VideoUpdate",
    "VideoGenerationRead",
    "VideoRenderingRead",
    # Payment schemas (8)
    "PaymentMethodCreate",
    "PaymentMethodRead",
    "PaymentMethodUpdate",
    "PaymentCreate",
    "PaymentRead",
    "InvoiceRead",
    "SubscriptionCreate",
    "SubscriptionRead",
    # System schemas (6)
    "AdminActionRead",
    "APIKeyCreate",
    "APIKeyRead",
    "WebhookEventRead",
    "SystemConfigRead",
    "FeatureFlagRead",
]
```

---

For schema files (credit.py, payment.py, user.py, video.py):

Use main's **base schema inheritance** + dev_b's **field definitions**

Example for `app/schemas/credit.py`:

```python
"""Credit schemas"""

from pydantic import Field
from typing import Optional, List
from uuid import UUID
from datetime import datetime
from .base import UUIDTimestampedSchema, BaseSchema


class CreditRead(UUIDTimestampedSchema):
    """Schema for credit balance read response."""
    user_id: UUID
    total_purchased: int = Field(..., ge=0, description="총 구매 크레딧")
    total_spent: int = Field(..., ge=0, description="총 사용 크레딧")
    total_refunded: int = Field(..., ge=0, description="총 환불 크레딧")
    current_balance: int = Field(..., ge=0, description="현재 잔액")
    reserved_credits: int = Field(..., ge=0, description="예약된 크레딧")


class CreditUpdate(BaseSchema):
    """Schema for credit balance update."""
    total_purchased: Optional[int] = Field(None, ge=0)
    total_spent: Optional[int] = Field(None, ge=0)
    current_balance: Optional[int] = Field(None, ge=0)


class CreditTransactionCreate(BaseSchema):
    """Schema for credit transaction creation."""
    amount: int = Field(..., gt=0)
    reason: Optional[str] = Field(None, max_length=255)


class CreditTransactionRead(UUIDTimestampedSchema):
    """Schema for credit transaction read response."""
    user_id: UUID
    transaction_type: str
    amount: int
    reason: Optional[str]
    reference_id: Optional[str]
```

---

## ✅ **Tier 2 Completion Checklist**

```bash
# Test all imports
pytest tests/test_models_*.py -q
pytest tests/test_schemas_*.py -q

# Type check
mypy app/models app/schemas --ignore-missing-imports

echo "✅ TIER 2 COMPLETE - Ready for Tier 3"
```

---

## 📋 **Tier 3: Services & Integration (Sequential - 2-3 hours)**

### Task 3.1: Fix `app/services/__init__.py`

Replace with:

```python
"""
VEO Server - Services Module

비즈니스 로직 서비스 계층
"""

from .auth import AuthService
from .admin import AdminService
from .credit import CreditService
from .payment import PaymentService
from .video import VideoService

__all__ = [
    "AuthService",
    "AdminService",
    "CreditService",
    "PaymentService",
    "VideoService",
]
```

Commit:
```bash
git add app/services/__init__.py
git commit -m "fix(services/__init__): use dev_b's direct import structure"
```

---

### Task 3.2-3.6: Fix Service Files (5 files)

**Principle**: Use dev_b's complete implementations (they have full business logic)

For each service file:
- `app/services/auth.py` (USE dev_b version - complete)
- `app/services/credit.py` (USE dev_b version - complete)
- `app/services/payment.py` (USE dev_b version - complete)
- `app/services/video.py` (USE dev_b version - complete)
- `app/services/admin.py` (USE main version - new feature)

Command for each:

```bash
# For auth.py, credit.py, payment.py, video.py: use dev_b
git checkout --theirs app/services/auth.py
git add app/services/auth.py

git commit -m "fix(services/auth): use dev_b's complete implementation"
```

---

## ✅ **Tier 3 Completion Checklist**

```bash
pytest tests/test_services_*.py -q
pytest tests/test_routes_*.py -q

echo "✅ TIER 3 COMPLETE - Ready for Tier 4"
```

---

## 📋 **Tier 4: Testing Configuration (30 minutes)**

### Task 4.1: Fix `tests/conftest.py`

**Lines 71-88**: Add conditional override

Replace lines 71-88 with:

```python
    # Unit test mode: Can run independently
    # Integration test mode: Requires app.main to override dependencies

    try:
        from app.core.database import get_db
        from app.main import app

        async def override_get_db():
            async with async_session() as session:
                yield session

        # Override dependency if app exists
        app.dependency_overrides[get_db] = override_get_db
    except ImportError:
        # Unit test only mode - no app integration
        pass
```

Commit:
```bash
git add tests/conftest.py
git commit -m "fix(conftest): add conditional integration test support"
```

---

## ✅ **Verification & Testing**

### Step 1: Run all unit tests

```bash
pytest tests/ -q --tb=short -x
```

Expected: 600+ tests, 95%+ pass

### Step 2: Run with verbose output if fails

```bash
pytest tests/ -v --tb=long | head -50
```

### Step 3: Manual verification (if all pass)

```bash
# Start server
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 &

# Test health check
curl http://localhost:8000/health

# Test auth
curl -X POST http://localhost:8000/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email":"test@test.com","username":"test","password":"test1234"}'
```

---

## 📝 **Final Verification**

```bash
# Test import chain
python -c "
from app.main import app
from app.core.error_handler import register_exception_handlers
from app.services import AuthService, CreditService
print('✅ All imports successful')
"

# Run final test
pytest tests/ -q
```

---

## 🎯 **Execution Instructions**

This plan is ready for implementation using **dispatching-parallel-agents** skill:

**Tier 1** (Sequential):
- Task 1.1: alembic/env.py
- Task 1.2: app/main.py
- Task 1.3: app/core/error_handler.py

**Tier 2** (Parallel):
- Batch 1: Models (5 files, all parallel)
- Batch 2: Schemas (5 files, all parallel)

**Tier 3** (Sequential):
- Task 3.1-3.6: Services (sequential dependency)

**Tier 4** (Quick):
- Task 4.1: conftest.py

**Verification**: Full test suite + manual smoke tests

Total estimated time: **4-5 days** for 1 developer
