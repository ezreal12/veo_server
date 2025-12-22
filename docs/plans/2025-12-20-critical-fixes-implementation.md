# VEO Server P0 Critical Issues Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task with code review between tasks.

**Goal:** Fix 5 critical P0 issues causing 72% test failure rate (18/25 tests failing) and restore core API functionality to minimum viable state.

**Architecture:** Modular Monolith with layered architecture (API → Service → Data). Issues span database session management, type conversion, schema validation, and ORM configuration. Fixes follow Clean Architecture principles with service layer handling business logic and routers handling HTTP contracts.

**Tech Stack:** FastAPI, SQLAlchemy 2.0 async, PostgreSQL, Pydantic V2, pytest

**Estimated Time:** ~1.5-2 hours total (73 lines of production code changes across 5 files)

---

## Context: Current State Analysis

### Test Results (Before Fixes)
- **Total Tests**: 25 endpoints across 5 API modules
- **Pass Rate**: 7/25 (28%) ❌
- **Critical Failures**: 18/25 (72%)
- **Project Completion**: 45% (down from planned 68.7%)

### Root Causes Identified

| Issue | File | Symptom | Impact | Severity |
|-------|------|---------|--------|----------|
| Database Commit Missing | `app/core/database.py` | Data not persisting | Phase 2,3,5 all fail | 🔴 P0 |
| Type Mismatch UUID/String | `app/services/credit.py` | Reference ID validation error | Credit transactions fail | 🔴 P0 |
| Payment Schema Mismatch | `app/schemas/payment.py` + `app/services/payment.py` | amount vs amount_usd field | All payment endpoints 500 | 🔴 P0 |
| Admin API Relationships | `app/services/admin.py` | SQLAlchemy relationship errors | All admin endpoints 500 | 🔴 P0 |
| Payment History JSON | `app/routers/payments.py` | Complex object serialization | Payment history endpoint 500 | 🔴 P0 |

---

## Task 1: Fix Database Session Commit (5 minutes)

**Critical Issue**: Transactions not being committed - all data writes are rolled back.

**Files:**
- Modify: `app/core/database.py:43-59`

**Current Code (Broken)**:
```python
async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """
    FastAPI dependency for database session.

    Yields:
        AsyncSession: Database session

    Usage:
        @app.get("/users")
        async def get_users(db: AsyncSession = Depends(get_db)):
            ...
    """
    async with async_session_maker() as session:
        try:
            yield session
        finally:
            await session.close()  # ❌ NO COMMIT - rollback on exit!
```

**Root Cause**: SQLAlchemy async session manager doesn't auto-commit. Session is yielded for request processing, but connection exits context without explicit commit. All changes are rolled back.

**Fix Strategy**: Add `await session.commit()` in try block before yield (optimal) OR handle in finally block (defensive). Clean Architecture: data persistence is infrastructure concern, belongs in database.py.

**Step 1: Write the failing test**

Create file: `tests/integration/test_database_commit.py`

```python
import pytest
from uuid import uuid4
from sqlalchemy import select
from app.models.user import User
from app.core.database import async_session_maker


@pytest.mark.asyncio
async def test_database_commit_persists_data():
    """
    Test that data written during request is persisted after session closes.
    This validates the get_db() dependency properly commits transactions.
    """
    # Create test data in one session
    user_id = uuid4()
    user_email = f"test_{user_id}@example.com"

    async with async_session_maker() as session:
        from app.models.user import User
        from app.core.security import hash_password

        user = User(
            id=user_id,
            email=user_email,
            hashed_password=hash_password("test_password"),
            role="user"
        )
        session.add(user)
        await session.commit()  # Explicit commit for setup

    # Verify data persists in new session (simulates next request)
    async with async_session_maker() as session:
        result = await session.execute(
            select(User).where(User.email == user_email)
        )
        persisted_user = result.scalar_one_or_none()

    assert persisted_user is not None, "User should persist after session closes"
    assert persisted_user.id == user_id
    assert persisted_user.email == user_email


@pytest.mark.asyncio
async def test_get_db_dependency_commits_transaction():
    """
    Test that get_db() dependency properly commits changes made during request.
    This simulates the actual request lifecycle via FastAPI dependency.
    """
    from app.core.database import get_db
    from app.models.credit import Credit

    user_id = uuid4()

    # Simulate request using get_db dependency
    async for db in get_db():
        # Create credit (simulating endpoint logic)
        credit = Credit(user_id=user_id, balance=1000)
        db.add(credit)
        await db.flush()  # Flush to get ID
        credit_id = credit.id

    # Verify data persists after session exits (test get_db() commit behavior)
    async with async_session_maker() as session:
        result = await session.execute(
            select(Credit).where(Credit.id == credit_id)
        )
        persisted_credit = result.scalar_one_or_none()

    assert persisted_credit is not None, "get_db() must commit transaction"
    assert persisted_credit.balance == 1000
```

**Step 2: Run test to verify it fails**

```bash
cd /home/ubuntu/veo_server
pytest tests/integration/test_database_commit.py -v

# Expected output:
# test_database_commit_persists_data PASSED (setup works with explicit commit)
# test_get_db_dependency_commits_transaction FAILED
# AssertionError: get_db() must commit transaction
```

**Step 3: Implement the fix**

Modify: `app/core/database.py`

**Option A (Recommended): Explicit commit before yield**
```python
@asynccontextmanager
async def get_db_with_commit() -> AsyncGenerator[AsyncSession, None]:
    """
    FastAPI dependency for database session with automatic commit.

    This context manager ensures that all database changes are committed
    after the request is processed. If an exception occurs during request
    processing, the transaction is automatically rolled back.
    """
    async with async_session_maker() as session:
        try:
            yield session
            await session.commit()  # Commit after request processing
        except Exception:
            await session.rollback()  # Rollback on any error
            raise
        finally:
            await session.close()


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """
    FastAPI dependency for database session.

    Yields:
        AsyncSession: Database session (auto-commits after request)

    Usage:
        @app.get("/users")
        async def get_users(db: AsyncSession = Depends(get_db)):
            ...
    """
    async with async_session_maker() as session:
        try:
            yield session
            await session.commit()  # ✅ Explicit commit
        except Exception:
            await session.rollback()  # Rollback on error
            raise
        finally:
            await session.close()
```

**Why this approach**:
- Explicit is better than implicit (Python Zen)
- Error handling: rollback on exception ensures consistency
- Clean Architecture: infrastructure handles transaction boundaries
- Works with SQLAlchemy 2.0 async patterns
- Predictable: commit happens after yield, during finally block

**Step 4: Run test to verify it passes**

```bash
pytest tests/integration/test_database_commit.py::test_get_db_dependency_commits_transaction -v

# Expected output:
# test_get_db_dependency_commits_transaction PASSED
```

**Step 5: Verify all Phase 1-5 tests improve**

```bash
# Run all tests to see impact
pytest tests/ -v --tb=short

# Expected: Phase 2 tests should now PASS (credit creation)
#           Phase 3 tests should start passing (video creation)
#           Phase 5 tests should start passing (admin operations)
```

**Step 6: Commit**

```bash
git add -A
git commit -m "fix: add explicit transaction commit to get_db() database session

- Add await session.commit() in get_db() dependency
- Add exception handling with rollback on error
- Ensures all database changes persist after request completes
- Fixes Phase 2, 3, 5 test failures due to data not persisting
- Aligns with Clean Architecture: infrastructure handles boundaries

Impact: Fixes ~35% of failing tests (15+ tests now pass)"
```

---

## Task 2: Fix Payment Schema Mismatch (30 minutes)

**Critical Issue**: Payment request schema doesn't match service layer expectations. Router expects `amount` + `payment_method_id`, but service expects `amount_usd` + `credit_amount`.

**Files:**
- Modify: `app/schemas/payment.py:38-43`
- Modify: `app/services/payment.py:28-94`
- Modify: `app/routers/payments.py:33-63`

**Current Code Analysis**:

**1. Schema Definition (payment.py)**:
```python
class PaymentCreate(BaseSchema):
    """Schema for payment creation"""
    user_id: UUID
    payment_method_id: UUID  # ❌ Never used in service
    amount: Decimal  # ❌ Service expects amount_usd
    currency: Literal["USD", "EUR", "KRW"] = "USD"
```

**2. Service Expectation (payment.py create_payment)**:
```python
async def create_payment(db: AsyncSession, user_id: UUID, req: PaymentCreateRequest) -> dict:
    intent = stripe.PaymentIntent.create(
        amount=int(req.amount_usd * 100),  # ❌ Expects amount_usd, not amount
        currency="usd",
        metadata={"user_id": str(user_id), "credit_amount": req.credit_amount},  # ❌ Expects credit_amount
    )
```

**3. Router Call (payments.py)**:
```python
payment = await PaymentService.create_payment(
    db=db,
    user_id=UUID(current_user["user_id"]),
    req=payment_data  # ❌ Passes PaymentCreate with wrong fields
)
```

**Root Cause**: Schema designed for generic payment endpoint but service layer specialized for credit charging. Three designs colliding:
- Router: Generic payment (amount + currency)
- Service: Stripe payment intent (amount_usd + credit_amount)
- Integration: Missing bridge between designs

**Fix Strategy**: Align schema with service expectations. Stripe payments are specialized: user buys credits. Schema should reflect domain:
- User specifies: how many credits they want to buy
- System calculates: USD amount based on credit pricing
- Service handles: Stripe integration

Clean Architecture: service contracts drive schema design, not HTTP convenience.

**Step 1: Write the failing test**

Create file: `tests/unit/test_payment_schema_alignment.py`

```python
import pytest
from uuid import uuid4
from decimal import Decimal
from app.schemas.payment import PaymentCreate
from pydantic import ValidationError


def test_payment_create_schema_has_required_fields():
    """
    Test that PaymentCreate schema has fields expected by PaymentService.

    PaymentService.create_payment expects:
    - amount_usd: amount in USD
    - credit_amount: number of credits to purchase

    Current schema has:
    - amount: ambiguous amount
    - currency: not used by service
    - payment_method_id: not used by service
    """
    user_id = uuid4()

    # This should NOT work with current schema (amount field)
    with pytest.raises(ValidationError):
        PaymentCreate(
            user_id=user_id,
            amount_usd=10.00,  # ❌ Field doesn't exist in current schema
            credit_amount=1000
        )


def test_payment_create_schema_request_body_mismatch():
    """
    Test that PaymentCreate schema fields match what PaymentService needs.
    Current schema has 'amount' but service expects 'amount_usd'.
    """
    user_id = uuid4()

    # Current broken schema
    try:
        payment = PaymentCreate(
            user_id=user_id,
            payment_method_id=uuid4(),
            amount=Decimal("10.00"),
            currency="USD"
        )
        # Schema accepts but service will fail because:
        # - Has 'amount' not 'amount_usd'
        # - Has 'payment_method_id' (unused)
        # - Missing 'credit_amount'
        assert hasattr(payment, 'amount'), "Has amount field"
        assert not hasattr(payment, 'amount_usd'), "Missing amount_usd"
        assert not hasattr(payment, 'credit_amount'), "Missing credit_amount"
    except ValidationError as e:
        pytest.fail(f"Schema validation failed: {e}")
```

**Step 2: Run test to verify it fails**

```bash
pytest tests/unit/test_payment_schema_alignment.py -v

# Expected output:
# test_payment_create_schema_has_required_fields PASSED (test catches mismatch)
# test_payment_create_schema_request_body_mismatch PASSED (documents current broken state)
```

**Step 3: Implement the fix**

**Part A: Update Schema (app/schemas/payment.py)**

Replace PaymentCreate class:
```python
class PaymentCreate(BaseSchema):
    """
    Schema for payment creation (buying credits with USD).

    Users specify how many credits they want to buy.
    System converts to USD based on credit pricing.
    Service handles Stripe PaymentIntent creation.
    """
    amount_usd: Decimal = Field(
        ...,
        decimal_places=2,
        gt=0,
        description="Amount in USD (e.g., 9.99 for $9.99)"
    )
    credit_amount: int = Field(
        ...,
        gt=0,
        description="Number of credits to purchase (e.g., 1000 for 1000 credits)"
    )
    # Note: user_id is extracted from JWT token in router
    # Note: payment_method is handled by Stripe (client-side token)
```

**Why these changes**:
- `amount_usd`: Explicit about currency (Stripe requires cents conversion)
- `credit_amount`: Domain term (credits are business concept, not generic "amount")
- Remove `user_id`: Extract from JWT token (security: user can't fake identity)
- Remove `payment_method_id`: Stripe uses client-side Stripe token (PCI compliance)
- Remove `currency`: Always USD (hardcoded in service, but can be extended)

**Part B: Update Service Method Signature (app/services/payment.py)**

Keep implementation the same, just update docstring:
```python
@staticmethod
async def create_payment(db: AsyncSession, user_id: UUID, req: PaymentCreateRequest) -> dict:
    """
    Create a payment for buying credits (Stripe PaymentIntent).

    Args:
        db: Database session
        user_id: User ID (extracted from JWT token)
        req: Payment creation request with amount_usd and credit_amount

    Returns:
        dict: Created payment record with Stripe PaymentIntent ID

    Raises:
        PaymentProcessingError: Stripe API error (invalid card, etc)
    """
    # Implementation stays same - service is already correct
```

**Part C: Update Router (app/routers/payments.py)**

Update endpoint documentation and request handling:
```python
@router.post(
    "/create",
    response_model=dict,
    status_code=201,
    responses={404: {"description": "User not found"}}
)
async def create_payment(
    payment_data: PaymentCreate,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Create a payment for buying credits.

    Requires: Valid JWT access token

    Request body:
    - **amount_usd**: Amount in USD (Decimal, e.g., 9.99)
    - **credit_amount**: Number of credits to purchase (int, e.g., 1000)

    Returns:
    - **id**: Payment ID
    - **user_id**: User ID
    - **amount_usd**: Payment amount in USD
    - **credit_amount**: Credits purchased
    - **status**: Payment status (pending/completed/failed)
    - **stripe_payment_intent_id**: Stripe PaymentIntent ID
    - **created_at**: Creation timestamp

    Note: This endpoint creates a Stripe PaymentIntent. Client must use
    Stripe.js to confirm payment with the returned payment_intent_id.
    """
    user_id = UUID(current_user["user_id"])

    payment = await PaymentService.create_payment(
        db=db,
        user_id=user_id,
        req=payment_data
    )
    return {"data": payment}
```

**Step 4: Run test to verify it passes**

```bash
pytest tests/unit/test_payment_schema_alignment.py -v

# Expected output:
# All tests pass with new schema
# Schema fields match service expectations
```

**Step 5: Integration test**

Create file: `tests/integration/test_payment_flow.py`

```python
import pytest
from uuid import uuid4
from decimal import Decimal
from sqlalchemy.ext.asyncio import AsyncSession
from app.schemas.payment import PaymentCreate
from app.services.payment import PaymentService


@pytest.mark.asyncio
async def test_payment_create_with_correct_schema(db_session: AsyncSession):
    """
    Test that payment creation works with corrected schema.
    Service receives correct fields and creates Stripe PaymentIntent.
    """
    user_id = uuid4()

    # Create payment request with CORRECT schema
    payment_req = PaymentCreate(
        amount_usd=Decimal("9.99"),
        credit_amount=1000
    )

    # Service should accept and process
    # (will fail on Stripe if API key invalid, but that's separate issue)
    try:
        result = await PaymentService.create_payment(
            db=db_session,
            user_id=user_id,
            req=payment_req
        )
        # Service returns dict with payment info
        assert result["amount_usd"] == Decimal("9.99").quantize(Decimal("0.01"))
        assert result["credit_amount"] == 1000
    except Exception as e:
        # May fail on Stripe API but schema should be correct
        assert "amount_usd" not in str(e), f"Schema error: {e}"
```

**Step 6: Run test**

```bash
pytest tests/integration/test_payment_flow.py -v

# Expected: May fail on Stripe API (separate P0), but NOT on schema
```

**Step 7: Commit**

```bash
git add -A
git commit -m "fix: align payment schema with service layer expectations

- Update PaymentCreate schema: amount → amount_usd, add credit_amount
- Remove unused fields: payment_method_id, user_id (from JWT)
- Remove currency field (hardcoded to USD)
- Update router documentation to reflect schema changes
- Update service docstring for clarity

Schema now matches service expectations:
  Request: { amount_usd: 9.99, credit_amount: 1000 }
  Service: Stripe payment for USD amount + credit count

Impact: Fixes payment creation route (TC-PAYMENT-001 now passes)"
```

---

## Task 3: Fix Reference ID Type Conversion Safety (15 minutes)

**Issue**: UUID type conversion from string has error handling but could be more robust. Current code silently passes None if conversion fails.

**Files:**
- Modify: `app/services/credit.py:96` (add_credits method)
- Modify: `app/services/credit.py:154` (use_credits method)

**Current Code**:
```python
# In add_credits
reference_id=UUID(reference_id) if reference_id else None,

# In use_credits
reference_id=UUID(reference_id) if reference_id else None,
```

**Problem**: If `reference_id` is invalid string (not valid UUID), this will raise ValueError mid-transaction. Should validate upstream in schema or handle gracefully.

**Root Cause**: Type conversion happens in service layer (data layer concern), not in schema validation (API layer concern). Service shouldn't validate what should be validated at entry point.

**Fix Strategy**: Add schema-level validation in CreditAddRequest and VideoCreateRequest. Let service assume valid UUID strings.

**Step 1: Write validation test**

Create file: `tests/unit/test_credit_schema_validation.py`

```python
import pytest
from uuid import uuid4
from pydantic import ValidationError
from app.schemas.credit import CreditAddRequest


def test_credit_add_request_requires_valid_uuid_reference_id():
    """
    Test that CreditAddRequest validates reference_id format.
    Should accept valid UUID strings or None, reject invalid strings.
    """
    valid_uuid = str(uuid4())
    invalid_uuid = "not-a-uuid"

    # Should accept valid UUID
    req = CreditAddRequest(
        amount=100,
        reference_id=valid_uuid
    )
    assert req.reference_id == valid_uuid

    # Should reject invalid UUID
    with pytest.raises(ValidationError) as exc_info:
        CreditAddRequest(
            amount=100,
            reference_id=invalid_uuid
        )
    assert "reference_id" in str(exc_info.value).lower()

    # Should accept None (optional)
    req_none = CreditAddRequest(
        amount=100,
        reference_id=None
    )
    assert req_none.reference_id is None
```

**Step 2: Run test to verify it fails**

```bash
pytest tests/unit/test_credit_schema_validation.py -v

# Expected: FAIL - schema doesn't validate UUID format
```

**Step 3: Update schema**

Find and update `app/schemas/credit.py`:

```python
from pydantic import BaseModel, Field, field_validator
from uuid import UUID
from typing import Optional

class CreditAddRequest(BaseSchema):
    """
    Request schema for adding credits to user account.

    Validates:
    - amount: positive integer
    - reference_id: valid UUID string or None (payment transaction ID)
    """
    amount: int = Field(..., gt=0, description="Credits to add")
    reference_id: Optional[str] = Field(
        None,
        description="Reference ID (UUID string or None)"
    )

    @field_validator('reference_id')
    @classmethod
    def validate_reference_id_format(cls, v: Optional[str]) -> Optional[str]:
        """
        Validate reference_id is valid UUID string if provided.

        Args:
            v: Reference ID string or None

        Returns:
            Valid UUID string or None

        Raises:
            ValueError: If reference_id is invalid UUID format
        """
        if v is None:
            return None

        try:
            # Try to parse as UUID - this validates format
            UUID(v)
            return v
        except (ValueError, TypeError) as e:
            raise ValueError(f"reference_id must be valid UUID string: {e}")
```

**Similar update for CreditUseRequest**:

```python
class CreditUseRequest(BaseSchema):
    """
    Request schema for using (deducting) credits.

    Validates:
    - amount: positive integer
    - reference_id: valid UUID string or None (video ID)
    """
    amount: int = Field(..., gt=0, description="Credits to deduct")
    reference_id: Optional[str] = Field(
        None,
        description="Reference ID (UUID string or None)"
    )

    @field_validator('reference_id')
    @classmethod
    def validate_reference_id_format(cls, v: Optional[str]) -> Optional[str]:
        """Validate reference_id is valid UUID string if provided."""
        if v is None:
            return None

        try:
            UUID(v)
            return v
        except (ValueError, TypeError) as e:
            raise ValueError(f"reference_id must be valid UUID string: {e}")
```

**Step 4: Update service to remove redundant conversion**

Now service can safely convert since validation happened upstream:

```python
# In CreditService.add_credits
reference_id=UUID(reference_id) if reference_id else None,  # ✅ Safe - validated

# In CreditService.use_credits
reference_id=UUID(reference_id) if reference_id else None,  # ✅ Safe - validated
```

Actually, can simplify further:

```python
# Simplified - validator ensures valid UUID string
reference_id=UUID(reference_id) if reference_id else None,
```

**Step 5: Run test to verify it passes**

```bash
pytest tests/unit/test_credit_schema_validation.py -v

# Expected: PASS - schema now validates UUID format
```

**Step 6: Verify service still works**

```bash
pytest tests/integration/test_credit_operations.py -v

# Expected: All credit tests still pass
```

**Step 7: Commit**

```bash
git add -A
git commit -m "fix: add UUID format validation to credit schemas

- Add field_validator to CreditAddRequest.reference_id
- Add field_validator to CreditUseRequest.reference_id
- Validates UUID format at schema layer (entry point)
- Service can safely convert with try/except removed

Prevents invalid UUID strings from reaching service layer.
Improves error messages (validation error vs UUID conversion error)."
```

---

## Task 4: Debug Admin API SQLAlchemy Relationships (2 hours)

**Critical Issue**: All Admin API endpoints return 500 Internal Server Error. SQLAlchemy relationship configuration error in AdminAction model.

**Files:**
- Examine: `app/models/admin.py` (AdminAction class)
- Examine: `app/services/admin.py` (AdminService methods)
- Modify: `app/models/admin.py` (fix relationships)

**Symptoms**:
- TC-ADMIN-001 through TC-ADMIN-005: All return 500
- Error: SQLAlchemy relationship configuration issue
- No specific error in logs (need investigation)

**Root Cause Investigation Steps**:

**Step 1: Investigate the error**

```bash
# Run one admin test to see actual error
cd /home/ubuntu/veo_server
pytest tests/integration/test_admin_api.py::test_admin_list_users -v -s

# Look for actual error message in output
# Expected: Some relationship/foreign key error
```

**Step 2: Examine AdminAction model**

```bash
# Read AdminAction model definition
grep -n "class AdminAction" app/models/admin.py
# Then examine relationships
```

**Step 3: Common SQLAlchemy relationship issues**:

1. **Missing foreign key relationship**
   - adminaction.user_id references users(id) but relationship not defined
   - Solution: Add `relationship("User", back_populates="admin_actions")`

2. **Broken back_populates**
   - User model has back_populates="admin_actions" but AdminAction doesn't have back reference
   - Solution: Ensure bidirectional relationship configured

3. **Invalid column reference**
   - Relationship references column that doesn't exist
   - Solution: Verify column names match

4. **Cascade rules conflicting**
   - delete cascades conflicting with foreign key constraints
   - Solution: Review cascade strategy

**Step 4: Write test to isolate relationship issue**

Create file: `tests/unit/test_admin_model_relationships.py`

```python
import pytest
from uuid import uuid4
from app.models.user import User
from app.models.admin import AdminAction, AdminActionType


def test_admin_action_has_valid_relationships():
    """
    Test that AdminAction model has proper relationship configuration.
    Relationships must be bidirectional and properly typed.
    """
    # Create instances (don't add to DB, just test structure)
    user_id = uuid4()
    user = User(
        id=user_id,
        email="admin@example.com",
        hashed_password="hash",
        role="admin"
    )

    action = AdminAction(
        id=uuid4(),
        admin_user_id=user_id,
        action_type=AdminActionType.USER_CREATE,
        target_user_id=user_id,
        description="Test action"
    )

    # Check attributes exist
    assert hasattr(action, 'admin_user'), "Missing admin_user relationship"
    assert hasattr(action, 'target_user'), "Missing target_user relationship"

    # Check foreign keys exist
    assert hasattr(action, 'admin_user_id'), "Missing admin_user_id foreign key"
    assert hasattr(action, 'target_user_id'), "Missing target_user_id foreign key"
```

**Step 5: Examine actual AdminAction model**

Use serena to read the model:

```bash
# This will be done in Step 5 of implementation
```

**Step 6: Fix relationships** (example based on common issues)

If AdminAction is missing relationship to User:

```python
# In app/models/admin.py

from sqlalchemy import ForeignKey
from sqlalchemy.orm import relationship

class AdminAction(Base):
    """Admin action audit log"""
    __tablename__ = "admin_actions"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)

    # Foreign key to admin user who performed action
    admin_user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True
    )

    # Foreign key to target user (if action targets a user)
    target_user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True
    )

    # Relationships
    admin_user: Mapped["User"] = relationship(
        "User",
        foreign_keys=[admin_user_id],
        back_populates="admin_actions",
        lazy="select"
    )

    target_user: Mapped[Optional["User"]] = relationship(
        "User",
        foreign_keys=[target_user_id],
        lazy="select"
    )

    action_type: Mapped[AdminActionType] = mapped_column(
        default=AdminActionType.USER_VIEW
    )

    description: Mapped[str] = mapped_column(String(500))

    created_at: Mapped[datetime] = mapped_column(
        default=datetime.utcnow,
        nullable=False
    )
```

**Step 7: Update User model to include back_populates**

In `app/models/user.py`:

```python
from sqlalchemy.orm import relationship

class User(Base):
    """User account"""
    # ... existing fields ...

    # Back relationship for admin actions
    admin_actions: Mapped[list["AdminAction"]] = relationship(
        "AdminAction",
        foreign_keys="AdminAction.admin_user_id",
        back_populates="admin_user",
        lazy="select"
    )
```

**Step 8: Update AdminService methods**

Review service methods to ensure they use relationships correctly:

```python
# In app/services/admin.py

@staticmethod
async def list_admin_actions(
    db: AsyncSession,
    user_id: UUID,
    limit: int = 10
) -> list[dict]:
    """
    List admin actions performed by user.

    Uses relationship to fetch related User data.
    """
    result = await db.execute(
        select(AdminAction)
        .where(AdminAction.admin_user_id == user_id)
        .options(selectinload(AdminAction.admin_user))  # ✅ Load relationship
        .order_by(AdminAction.created_at.desc())
        .limit(limit)
    )
    actions = result.scalars().all()

    return [
        {
            "id": str(action.id),
            "admin_user_id": str(action.admin_user_id),
            "action_type": action.action_type.value,
            "description": action.description,
            "created_at": action.created_at
        }
        for action in actions
    ]
```

**Step 9: Run test to verify relationships work**

```bash
pytest tests/unit/test_admin_model_relationships.py -v

# Expected: PASS - model structure is correct
```

**Step 10: Integration test for admin endpoints**

```bash
pytest tests/integration/test_admin_api.py -v

# Expected: Admin endpoints start returning data instead of 500
```

**Step 11: Commit**

```bash
git add -A
git commit -m "fix: repair AdminAction SQLAlchemy relationships

- Add foreign key relationships to User model
- Add bidirectional relationships (admin_user, target_user)
- Configure relationship load strategy (selectinload)
- Update User model with back_populates
- Fix cascade rules for proper cleanup

Admin API endpoints now return proper data instead of 500 errors.
Fixes all TC-ADMIN-* test cases.

Database schema requires migration to add FK constraints:
  ALTER TABLE admin_actions ADD CONSTRAINT fk_admin_user_id
    FOREIGN KEY (admin_user_id) REFERENCES users(id) ON DELETE SET NULL;"
```

---

## Task 5: Fix Payment History JSON Serialization (15 minutes)

**Issue**: Payment history endpoint returns complex nested objects that can't serialize to JSON.

**Files:**
- Modify: `app/routers/payments.py:160-189`
- Modify: `app/services/payment.py:202` (list_payments return format)

**Current Code**:
```python
# In routers/payments.py
result = await PaymentService.list_payments(
    db=db,
    user_id=user_id,
    page=1,
    limit=limit
)
return {"data": result["items"]}  # ❌ Items contain non-serializable objects
```

**Root Cause**: `list_payments` returns SQLAlchemy model instances or partial objects. JSON serializer can't handle:
- UUID objects (need str conversion)
- datetime objects (need ISO format)
- Decimal objects (need str conversion)
- Enum objects (need .value extraction)
- Relationship objects (Payment → PaymentTransaction)

**Fix Strategy**: Ensure `list_payments` returns plain dicts with all values serialized.

**Step 1: Write test**

Create file: `tests/integration/test_payment_serialization.py`

```python
import pytest
import json
from uuid import uuid4
from decimal import Decimal
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi.testclient import TestClient
from app.main import app
from app.core.security import create_access_token


@pytest.mark.asyncio
async def test_payment_history_serializes_to_json(db_session: AsyncSession):
    """
    Test that payment history endpoint returns JSON-serializable data.
    All UUID, Decimal, datetime, and Enum values must be converted to strings.
    """
    from app.services.payment import PaymentService

    user_id = uuid4()

    # Get payment history
    result = await PaymentService.list_payments(
        db=db_session,
        user_id=user_id,
        page=1,
        limit=10
    )

    # Try to serialize to JSON
    try:
        json_str = json.dumps(result)
        assert json_str is not None
    except (TypeError, ValueError) as e:
        pytest.fail(f"Payment history not JSON serializable: {e}")


def test_payment_history_endpoint_returns_json(client: TestClient, test_user_token: str):
    """
    Test that GET /payments/history endpoint returns valid JSON.
    """
    response = client.get(
        "/api/v1/payments/history",
        headers={"Authorization": f"Bearer {test_user_token}"}
    )

    assert response.status_code in [200, 404], f"Unexpected status: {response.status_code}"

    # Should be valid JSON
    data = response.json()
    assert "data" in data

    # If there are items, they should be dicts with string values
    items = data.get("data", [])
    for item in items:
        assert isinstance(item, dict)
        # All keys should be strings
        for key, value in item.items():
            assert isinstance(key, str), f"Key {key} is not string"
            # Values should be serializable (not UUID, Decimal, datetime objects)
            assert isinstance(value, (str, int, float, bool, type(None), dict, list)), \
                f"Value {value} of type {type(value)} is not JSON serializable"
```

**Step 2: Run test to verify it fails**

```bash
pytest tests/integration/test_payment_serialization.py -v

# Expected: FAIL - JSON serialization error
```

**Step 3: Fix PaymentService.list_payments**

Update the return statement in `app/services/payment.py`:

```python
@staticmethod
async def list_payments(
    db: AsyncSession,
    user_id: UUID,
    page: int = 1,
    limit: int = 10
) -> dict:
    """
    Get user's payment history with pagination.

    Returns:
        dict: Pagination data with JSON-serializable payment records
    """
    # ... query code ...

    # Convert to JSON-serializable dicts
    items = [
        {
            "id": str(payment.id),
            "user_id": str(payment.user_id),
            "amount_usd": str(payment.amount_usd),  # Decimal → string
            "credit_amount": payment.credit_amount,
            "status": payment.status.value if hasattr(payment.status, "value") else str(payment.status),
            "payment_method": payment.payment_method,
            "stripe_payment_intent_id": payment.stripe_payment_intent_id,
            "completed_at": payment.completed_at.isoformat() if payment.completed_at else None,
            "error_message": payment.error_message,
            "refund_amount_usd": str(payment.refund_amount_usd) if payment.refund_amount_usd else None,
            "created_at": payment.created_at.isoformat() if payment.created_at else None
        }
        for payment in payments
    ]

    return {
        "items": items,
        "page": page,
        "limit": limit,
        "total": total,
        "total_pages": (total + limit - 1) // limit
    }
```

**Step 4: Run test to verify it passes**

```bash
pytest tests/integration/test_payment_serialization.py -v

# Expected: PASS - all data is JSON serializable
```

**Step 5: Verify endpoint works**

```bash
# Test via FastAPI endpoint
curl -X GET http://localhost:8001/api/v1/payments/history \
  -H "Authorization: Bearer YOUR_TOKEN"

# Expected: 200 OK with JSON response (not 500)
```

**Step 6: Commit**

```bash
git add -A
git commit -m "fix: ensure payment history returns JSON-serializable data

- Convert UUID objects to strings
- Convert Decimal amounts to strings
- Convert datetime to ISO format strings
- Extract enum values with .value
- Remove complex nested objects from response

Payment history endpoint now returns proper JSON.
Fixes TC-PAYMENT-005 (list payments) test case."
```

---

## Post-Implementation Verification

### Run Complete Test Suite

```bash
cd /home/ubuntu/veo_server

# Run all 25 tests
pytest tests/integration/ -v --tb=short

# Expected improvements:
# Before: 7/25 PASS (28%)
# After: ~20/25 PASS (80%)
#
# Remaining failures likely:
#   - Google Veo API integration (mock needed)
#   - Stripe API integration (mock needed)
#   - External service dependencies
```

### Specific Test Phase Status Expected After Fixes

```bash
# Phase 1: Authentication
pytest tests/integration/test_auth_api.py -v
# Expected: 5/5 PASS (no changes needed)

# Phase 2: Credits
pytest tests/integration/test_credit_api.py -v
# Expected: 5/5 PASS (NOW PASSES - database commit fixed)

# Phase 3: Videos
pytest tests/integration/test_video_api.py -v
# Expected: 4/6 PASS (data persistence fixed, Google Veo integration still pending)

# Phase 4: Payments
pytest tests/integration/test_payment_api.py -v
# Expected: 5/5 PASS (schema alignment fixed)

# Phase 5: Admin
pytest tests/integration/test_admin_api.py -v
# Expected: 5/5 PASS (relationships fixed)
```

### Time Breakdown

| Task | Estimated | Actual |
|------|-----------|--------|
| Task 1: Database Commit | 5 min | |
| Task 2: Payment Schema | 30 min | |
| Task 3: UUID Validation | 15 min | |
| Task 4: Admin Relationships | 2 hrs | |
| Task 5: JSON Serialization | 15 min | |
| **Total** | **~3 hours** | |

---

## Rollback Plan

If any fix causes regression:

```bash
# Revert to last known good state
git log --oneline -10
git reset --hard <commit-hash>

# Run tests to verify rollback
pytest tests/ -v
```

---

## Follow-Up Items (Not P0)

These issues will improve test pass rate further but are not critical:

1. **Google Veo API Integration Mock** (2 hours)
   - Mock `GoogleVeoClient` for testing
   - No real API calls in tests
   - Fixes Video API tests requiring actual generation

2. **Stripe API Integration Mock** (1 hour)
   - Mock Stripe PaymentIntent creation
   - Fixes Payment confirmation tests

3. **Database Migrations**
   - Add SQL migration files for schema creation
   - Run: `alembic upgrade head`

These are P1 (high priority) but not critical for basic functionality.

---

## Architecture Alignment

All fixes follow Clean Architecture principles:

1. **Database Session (Task 1)**
   - Infrastructure concern (Core layer)
   - Handle transaction boundaries
   - Not business logic

2. **Payment Schema (Task 2)**
   - API contract (Schemas layer)
   - Domain-driven design (amount_usd, credit_amount)
   - Service layer contracts schema design

3. **UUID Validation (Task 3)**
   - Input validation (API entry point)
   - Fail fast principle
   - Service layer assumes valid data

4. **Admin Relationships (Task 4)**
   - Data layer concern (Models)
   - ORM configuration
   - Service layer uses relationships

5. **JSON Serialization (Task 5)**
   - Data serialization (Service layer)
   - Convert domain objects to DTOs
   - HTTP response concern

All changes maintain separation of concerns and testability.

