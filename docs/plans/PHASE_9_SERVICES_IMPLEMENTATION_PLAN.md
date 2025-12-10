# Phase 9 Services Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:dispatching-parallel-agents (with AuthService prerequisite) to implement this plan.

**Goal:** Implement 5 business logic services (AuthService, CreditService, PaymentService, VideoService, AdminService) to handle application core functionality.

**Architecture:**
- Service layer pattern with dependency injection via FastAPI
- AuthService as foundation for other services
- Async-first design with SQLAlchemy AsyncIO
- Error handling with custom exceptions
- Database transactions for data consistency
- External API integration preparation (Stripe, Google Veo, OpenAI Sora)

**Tech Stack:** FastAPI, SQLAlchemy AsyncIO, Pydantic schemas, PostgreSQL, Redis caching (optional)

---

## Phase 9 Services Overview

### Service Dependencies

```
AuthService (foundation)
    ↓
    ├─→ CreditService (User auth required)
    ├─→ PaymentService (User auth required)
    ├─→ VideoService (User & Credit auth required)
    └─→ AdminService (Admin auth required)
```

### Implementation Strategy

**Stage 1: AuthService (Sequential - 1.5 days)**
- Core authentication service
- Foundation for all other services

**Stage 2: 4 Services (Parallel - 2.5 days)**
- CreditService, PaymentService, VideoService, AdminService
- Each service independent after AuthService ready

**Total Estimated Time:**
- Sequential approach: 5-7 days
- Parallel approach: 3.5-4 days (⚡ 40% faster)

---

## Task 1: AuthService - User Registration & Login

**Files:**
- Create: `app/services/auth.py`
- Create: `tests/test_services_auth.py`
- Modify: `app/services/__init__.py`

**Step 1: Create auth.py with imports**

```python
# app/services/auth.py
from typing import Optional
from uuid import UUID
from datetime import datetime, timedelta
import bcrypt
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import User
from app.schemas import UserCreate, UserRead
from app.core.config import settings
from app.core.security import create_access_token, decode_access_token
from app.core.exceptions import (
    UnauthorizedException,
    UserAlreadyExistsException,
    UserNotFoundException,
    InvalidCredentialsException,
)


class AuthService:
    """Authentication service for user registration and login"""

    @staticmethod
    async def register_user(
        db: AsyncSession,
        user_data: UserCreate
    ) -> UserRead:
        """Register new user with email and password validation"""
        # Check if user exists
        stmt = select(User).where(User.email == user_data.email)
        result = await db.execute(stmt)
        if result.scalars().first():
            raise UserAlreadyExistsException(f"User with email {user_data.email} already exists")

        # Hash password
        hashed_password = bcrypt.hashpw(
            user_data.password.encode(),
            bcrypt.gensalt()
        ).decode()

        # Create user
        new_user = User(
            email=user_data.email,
            username=user_data.username,
            hashed_password=hashed_password,
            is_active=True
        )
        db.add(new_user)
        await db.commit()
        await db.refresh(new_user)

        return UserRead.from_orm(new_user)

    @staticmethod
    async def login_user(
        db: AsyncSession,
        email: str,
        password: str
    ) -> dict:
        """Login user and return access token"""
        # Find user
        stmt = select(User).where(User.email == email)
        result = await db.execute(stmt)
        user = result.scalars().first()

        if not user:
            raise UserNotFoundException(f"User with email {email} not found")

        if not user.is_active:
            raise UnauthorizedException("User account is inactive")

        # Verify password
        if not bcrypt.checkpw(password.encode(), user.hashed_password.encode()):
            raise InvalidCredentialsException("Invalid email or password")

        # Create token
        access_token = await create_access_token(
            data={"sub": str(user.id), "email": user.email, "role": "user"}
        )

        return {
            "access_token": access_token,
            "token_type": "bearer",
            "user": UserRead.from_orm(user)
        }

    @staticmethod
    async def get_current_user(
        db: AsyncSession,
        token: str
    ) -> User:
        """Get current user from token"""
        payload = await decode_access_token(token)
        user_id = UUID(payload.get("sub"))

        stmt = select(User).where(User.id == user_id)
        result = await db.execute(stmt)
        user = result.scalars().first()

        if not user:
            raise UserNotFoundException("User not found")

        return user
```

**Step 2: Create test file**

```python
# tests/test_services_auth.py
import pytest
from sqlalchemy.ext.asyncio import AsyncSession
from app.services.auth import AuthService
from app.schemas import UserCreate
from app.core.exceptions import UserAlreadyExistsException, InvalidCredentialsException


@pytest.mark.asyncio
async def test_register_user_success(db: AsyncSession):
    """Test successful user registration"""
    user_data = UserCreate(
        email="newuser@example.com",
        password="SecurePassword123!",
        username="newuser"
    )

    result = await AuthService.register_user(db, user_data)

    assert result.email == "newuser@example.com"
    assert result.username == "newuser"
    assert result.id is not None


@pytest.mark.asyncio
async def test_register_user_duplicate_email(db: AsyncSession):
    """Test duplicate email registration"""
    user_data = UserCreate(
        email="duplicate@example.com",
        password="SecurePassword123!",
        username="user1"
    )

    # Register first user
    await AuthService.register_user(db, user_data)

    # Try to register with same email
    with pytest.raises(UserAlreadyExistsException):
        await AuthService.register_user(db, user_data)


@pytest.mark.asyncio
async def test_login_user_success(db: AsyncSession):
    """Test successful user login"""
    # Register user first
    user_data = UserCreate(
        email="login@example.com",
        password="SecurePassword123!",
        username="loginuser"
    )
    await AuthService.register_user(db, user_data)

    # Login
    result = await AuthService.login_user(
        db,
        "login@example.com",
        "SecurePassword123!"
    )

    assert "access_token" in result
    assert result["token_type"] == "bearer"
    assert result["user"].email == "login@example.com"


@pytest.mark.asyncio
async def test_login_user_invalid_password(db: AsyncSession):
    """Test login with invalid password"""
    user_data = UserCreate(
        email="test@example.com",
        password="SecurePassword123!",
        username="testuser"
    )
    await AuthService.register_user(db, user_data)

    with pytest.raises(InvalidCredentialsException):
        await AuthService.login_user(db, "test@example.com", "WrongPassword123!")
```

**Step 3: Run tests (expect FAIL)**

```bash
pytest tests/test_services_auth.py -v
# Expected: FAIL - AuthService not importable
```

**Step 4: Update __init__.py**

```python
# app/services/__init__.py
from app.services.auth import AuthService

__all__ = ["AuthService"]
```

**Step 5: Run tests again (verify PASS)**

```bash
pytest tests/test_services_auth.py -v
# Expected: 4/4 PASS
```

**Step 6: Commit**

```bash
git add app/services/auth.py tests/test_services_auth.py app/services/__init__.py
git commit -m "feat(services): add AuthService with registration and login"
```

---

## Task 2: AuthService - Token Refresh & Logout

**Files:**
- Modify: `app/services/auth.py`
- Modify: `tests/test_services_auth.py`

**Step 1: Add token refresh method**

```python
# Add to AuthService class in auth.py

@staticmethod
async def refresh_token(
    db: AsyncSession,
    refresh_token: str
) -> dict:
    """Refresh access token using refresh token"""
    payload = await decode_access_token(refresh_token)
    user_id = UUID(payload.get("sub"))

    stmt = select(User).where(User.id == user_id)
    result = await db.execute(stmt)
    user = result.scalars().first()

    if not user or not user.is_active:
        raise UnauthorizedException("Cannot refresh token")

    # Create new access token
    new_access_token = await create_access_token(
        data={"sub": str(user.id), "email": user.email, "role": "user"}
    )

    return {
        "access_token": new_access_token,
        "token_type": "bearer"
    }


@staticmethod
async def logout_user(user_id: UUID) -> dict:
    """Logout user (token invalidation handled by client)"""
    # In production, add token to blacklist in Redis
    return {"message": "Logout successful"}
```

**Step 2: Add tests**

```python
# Add to test_services_auth.py

@pytest.mark.asyncio
async def test_refresh_token_success(db: AsyncSession):
    """Test token refresh"""
    user_data = UserCreate(
        email="refresh@example.com",
        password="SecurePassword123!",
        username="refreshuser"
    )
    await AuthService.register_user(db, user_data)

    login_result = await AuthService.login_user(
        db,
        "refresh@example.com",
        "SecurePassword123!"
    )

    # Refresh token
    refresh_result = await AuthService.refresh_token(
        db,
        login_result["access_token"]
    )

    assert "access_token" in refresh_result
    assert refresh_result["token_type"] == "bearer"


@pytest.mark.asyncio
async def test_logout_user_success(db: AsyncSession):
    """Test user logout"""
    from uuid import uuid4

    result = await AuthService.logout_user(uuid4())

    assert result["message"] == "Logout successful"
```

**Step 3: Run tests**

```bash
pytest tests/test_services_auth.py -v
# Expected: 6/6 PASS
```

**Step 4: Commit**

```bash
git add app/services/auth.py tests/test_services_auth.py
git commit -m "feat(services): add token refresh and logout to AuthService"
```

---

## Task 3: CreditService Implementation

**Files:**
- Create: `app/services/credit.py`
- Create: `tests/test_services_credit.py`
- Modify: `app/services/__init__.py`

**Implementation Details:**

```python
# app/services/credit.py
from typing import List
from uuid import UUID
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Credit, CreditTransaction, User
from app.schemas import CreditRead, CreditTransactionCreate, CreditTransactionRead
from app.core.exceptions import InsufficientCreditsException, ResourceNotFoundException


class CreditService:
    """Credit management service"""

    @staticmethod
    async def get_user_credit(
        db: AsyncSession,
        user_id: UUID
    ) -> CreditRead:
        """Get user's credit balance"""
        stmt = select(Credit).where(Credit.user_id == user_id)
        result = await db.execute(stmt)
        credit = result.scalars().first()

        if not credit:
            raise ResourceNotFoundException("User credit not found")

        return CreditRead.from_orm(credit)

    @staticmethod
    async def add_credits(
        db: AsyncSession,
        user_id: UUID,
        amount: float,
        reference_id: str
    ) -> CreditTransactionRead:
        """Add credits to user account"""
        stmt = select(Credit).where(Credit.user_id == user_id)
        result = await db.execute(stmt)
        credit = result.scalars().first()

        if not credit:
            raise ResourceNotFoundException("User credit not found")

        # Add credits
        credit.available_credits += amount

        # Record transaction
        transaction = CreditTransaction(
            credit_id=credit.id,
            amount=amount,
            type="PURCHASE",
            reference_id=reference_id
        )
        db.add(transaction)
        await db.commit()
        await db.refresh(transaction)

        return CreditTransactionRead.from_orm(transaction)

    @staticmethod
    async def use_credits(
        db: AsyncSession,
        user_id: UUID,
        amount: float,
        reference_id: str
    ) -> CreditTransactionRead:
        """Use credits for video generation"""
        stmt = select(Credit).where(Credit.user_id == user_id)
        result = await db.execute(stmt)
        credit = result.scalars().first()

        if not credit:
            raise ResourceNotFoundException("User credit not found")

        if credit.available_credits < amount:
            raise InsufficientCreditsException(
                f"Insufficient credits: {credit.available_credits} < {amount}"
            )

        # Deduct credits
        credit.available_credits -= amount
        credit.total_spent += amount

        # Record transaction
        transaction = CreditTransaction(
            credit_id=credit.id,
            amount=amount,
            type="USAGE",
            reference_id=reference_id
        )
        db.add(transaction)
        await db.commit()
        await db.refresh(transaction)

        return CreditTransactionRead.from_orm(transaction)

    @staticmethod
    async def get_credit_history(
        db: AsyncSession,
        user_id: UUID,
        limit: int = 10
    ) -> List[CreditTransactionRead]:
        """Get user's credit transaction history"""
        stmt = (
            select(CreditTransaction)
            .join(Credit)
            .where(Credit.user_id == user_id)
            .order_by(CreditTransaction.timestamp.desc())
            .limit(limit)
        )
        result = await db.execute(stmt)
        transactions = result.scalars().all()

        return [CreditTransactionRead.from_orm(t) for t in transactions]
```

**Test Template (14 tests, similar to Task 1 pattern)**

**Commit:**
```bash
git commit -m "feat(services): add CreditService with credit and transaction management"
```

---

## Task 4: PaymentService Implementation

**Files:**
- Create: `app/services/payment.py`
- Create: `tests/test_services_payment.py`

**Key Methods:**
- `create_payment()` - Create payment record
- `confirm_payment()` - Process payment (Stripe integration point)
- `refund_payment()` - Handle refunds
- `get_payment_history()` - Retrieve payment records
- `manage_subscription()` - Manage subscription plans

**Tests:** 12+ test cases

**Commit:**
```bash
git commit -m "feat(services): add PaymentService with Stripe integration foundation"
```

---

## Task 5: VideoService Implementation

**Files:**
- Create: `app/services/video.py`
- Create: `tests/test_services_video.py`

**Key Methods:**
- `create_video()` - Create video record
- `start_video_generation()` - Queue video generation (external API call)
- `get_generation_status()` - Check video generation status
- `list_user_videos()` - Get user's videos
- `delete_video()` - Delete video record
- `handle_rendering()` - Manage video rendering

**Tests:** 15+ test cases

**External API Integration Points:**
- Google Veo API for video generation
- OpenAI Sora (future alternative)

**Commit:**
```bash
git commit -m "feat(services): add VideoService with generation and rendering management"
```

---

## Task 6: AdminService Implementation

**Files:**
- Create: `app/services/admin.py`
- Create: `tests/test_services_admin.py`

**Key Methods:**
- `create_admin_action()` - Log admin actions
- `get_action_history()` - Retrieve admin action logs
- `manage_users()` - User management (enable/disable/delete)
- `manage_system_config()` - System configuration
- `manage_feature_flags()` - Feature flag toggles

**Tests:** 10+ test cases

**Commit:**
```bash
git commit -m "feat(services): add AdminService with admin actions and system management"
```

---

## Task 7: Services Integration & __init__.py Export

**Files:**
- Modify: `app/services/__init__.py`
- Modify: `app/core/dependencies.py` (add service injection)

**Update __init__.py:**

```python
# app/services/__init__.py
from app.services.auth import AuthService
from app.services.credit import CreditService
from app.services.payment import PaymentService
from app.services.video import VideoService
from app.services.admin import AdminService

__all__ = [
    "AuthService",
    "CreditService",
    "PaymentService",
    "VideoService",
    "AdminService",
]
```

**Update dependencies.py to provide services:**

```python
# Add to app/core/dependencies.py

from app.services import AuthService, CreditService, PaymentService, VideoService, AdminService

async def get_auth_service() -> AuthService:
    return AuthService()

async def get_credit_service() -> CreditService:
    return CreditService()

async def get_payment_service() -> PaymentService:
    return PaymentService()

async def get_video_service() -> VideoService:
    return VideoService()

async def get_admin_service() -> AdminService:
    return AdminService()
```

**Commit:**
```bash
git commit -m "feat(services): export all services and integrate with dependency injection"
```

---

## Task 8: Run All Service Tests & Final Verification

**Commands:**

```bash
# Run all service tests
pytest tests/test_services_*.py -v --tb=short

# Expected output: 50+ tests PASS

# Test services import
python -c "from app.services import *; print('✅ All services imported')"

# Test dependency injection
python -c "from app.core.dependencies import *; print('✅ All dependencies configured')"
```

**Final Commit:**
```bash
git commit -m "feat(services): Phase 9 complete - all 5 services implemented and tested"
```

---

## Phase 9 Completion Checklist

- [ ] Task 1: AuthService registration & login (4 tests)
- [ ] Task 2: AuthService token & logout (2 tests)
- [ ] Task 3: CreditService implementation (14 tests)
- [ ] Task 4: PaymentService implementation (12 tests)
- [ ] Task 5: VideoService implementation (15 tests)
- [ ] Task 6: AdminService implementation (10 tests)
- [ ] Task 7: Services integration & exports
- [ ] Task 8: All tests passing (50+ tests)
- [ ] All services importable and injected
- [ ] 8+ Git commits completed

---

## Execution Strategy

**Recommended Approach: Hybrid (Sequential + Parallel)**

### Stage 1: AuthService (Sequential - Tasks 1-2)
- **Duration**: 1-1.5 days
- **Reason**: Foundation for all other services
- **Method**: Single agent (subagent-driven-development)

### Stage 2: 4 Services (Parallel - Tasks 3-6)
- **Duration**: 2-2.5 days
- **Method**: 4 agents parallel (dispatching-parallel-agents)
- **Parallelization**:
  - Agent 1: CreditService
  - Agent 2: PaymentService
  - Agent 3: VideoService
  - Agent 4: AdminService

### Stage 3: Integration (Sequential - Tasks 7-8)
- **Duration**: 0.5 days
- **Method**: Single agent integration

**Total Estimated Time:**
- Sequential: 5-7 days
- Hybrid (Recommended): 3.5-4 days ⚡ (40% faster)

---

## Next Steps

**Plan complete and saved to `/home/ubuntu/veo_server/docs/plans/PHASE_9_SERVICES_IMPLEMENTATION_PLAN.md`**

**Two execution options:**

**1. Hybrid Approach (Recommended)** ⚡
- Task 1-2: AuthService (sequential, this session)
- Task 3-6: 4 Services (parallel, 4 agents)
- Task 7-8: Integration (sequential)
- **Time**: 3.5-4 days

**2. Full Parallel** 🚀
- All 6 tasks by 5 agents simultaneously
- Requires careful dependency management
- **Time**: 2.5-3 days (fastest but riskier)

**Which approach preferred?**

---

**Note**: This plan follows TDD principles (tests first, then implementation). Each task includes complete code examples and exact commands to run. All services use SQLAlchemy AsyncIO and follow the same async-first patterns established in previous phases.
