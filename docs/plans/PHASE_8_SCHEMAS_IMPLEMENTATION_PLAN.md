# Phase 8 Schemas Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:dispatching-parallel-agents to implement this plan with parallel task execution.

**Goal:** Implement 30 Pydantic request/response schemas for all Phase 7 models to enable API input validation and response serialization.

**Architecture:**
- Pydantic v2.5.0 for schema validation and serialization
- Separate schemas for Create (POST), Update (PUT/PATCH), Read (responses)
- Group schemas by domain: User, Credit, Video, Payment, System
- Enable API validation at FastAPI route level
- Support for nested schemas and relationships

**Tech Stack:** Pydantic v2.5.0, Python 3.11+, SQLAlchemy models from Phase 7

---

## Phase 8 Schema Breakdown (30 schemas total)

### Group A: User Schemas (8개)
- UserCreate, UserRead, UserUpdate
- UserProfileCreate, UserProfileRead, UserProfileUpdate
- RoleRead, UserRoleCreate

### Group B: Credit Schemas (4개)
- CreditRead, CreditUpdate
- CreditTransactionCreate, CreditTransactionRead

### Group C: Video Schemas (8개)
- VideoTemplateCreate, VideoTemplateRead, VideoTemplateUpdate
- VideoCreate, VideoRead, VideoUpdate
- VideoGenerationRead, VideoRenderingRead

### Group D: Payment Schemas (6개)
- PaymentMethodCreate, PaymentMethodRead, PaymentMethodUpdate
- PaymentCreate, PaymentRead
- InvoiceRead, SubscriptionCreate, SubscriptionRead

### Group E: System Schemas (4개)
- AdminActionRead
- APIKeyCreate, APIKeyRead
- WebhookEventRead, SystemConfigRead, FeatureFlag Read

---

## Task 1: Setup Pydantic BaseModel 공통 스키마

**Files:**
- Create: `app/schemas/base.py`

**Step 1: Write base schema module**

```python
# app/schemas/base.py
from pydantic import BaseModel
from datetime import datetime
from typing import Optional
from uuid import UUID


class BaseSchema(BaseModel):
    """Base schema with common timestamp fields"""

    class Config:
        from_attributes = True  # SQLAlchemy model 호환성
        json_schema_extra = {
            "example": {}
        }


class TimestampedSchema(BaseSchema):
    """Schema with created_at, updated_at timestamps"""
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


class UUIDSchema(BaseSchema):
    """Schema with UUID ID"""
    id: Optional[UUID] = None


class UUIDTimestampedSchema(UUIDSchema, TimestampedSchema):
    """Schema with UUID ID and timestamps"""
    pass
```

**Step 2: Create __init__.py**

```python
# app/schemas/__init__.py
"""Pydantic schemas for API request/response validation"""

from .base import (
    BaseSchema,
    TimestampedSchema,
    UUIDSchema,
    UUIDTimestampedSchema,
)

__all__ = [
    "BaseSchema",
    "TimestampedSchema",
    "UUIDSchema",
    "UUIDTimestampedSchema",
]
```

**Step 3: Commit**

```bash
git add app/schemas/base.py app/schemas/__init__.py
git commit -m "feat(schemas): add base schema classes for reusability"
```

---

## Task 2: User Schemas (Group A - 8개)

**Files:**
- Create: `app/schemas/user.py`
- Test: `tests/test_schemas_user.py`

**Step 1: Write test for UserCreate schema**

```python
# tests/test_schemas_user.py
import pytest
from pydantic import ValidationError
from app.schemas.user import UserCreate, UserRead, UserUpdate


def test_user_create_valid():
    """Test valid UserCreate schema"""
    data = {
        "email": "john@example.com",
        "password": "SecurePassword123!",
        "username": "john_doe"
    }
    user = UserCreate(**data)
    assert user.email == "john@example.com"
    assert user.password == "SecurePassword123!"


def test_user_create_invalid_email():
    """Test invalid email validation"""
    data = {
        "email": "invalid-email",
        "password": "SecurePassword123!",
        "username": "john_doe"
    }
    with pytest.raises(ValidationError):
        UserCreate(**data)


def test_user_create_weak_password():
    """Test weak password validation"""
    data = {
        "email": "john@example.com",
        "password": "weak",
        "username": "john_doe"
    }
    with pytest.raises(ValidationError):
        UserCreate(**data)


def test_user_read_includes_timestamps():
    """Test UserRead includes timestamps"""
    data = {
        "id": "550e8400-e29b-41d4-a716-446655440000",
        "email": "john@example.com",
        "username": "john_doe",
        "is_active": True,
        "created_at": "2025-12-10T10:00:00",
        "updated_at": "2025-12-10T10:00:00"
    }
    user = UserRead(**data)
    assert user.email == "john@example.com"
    assert user.created_at is not None


def test_user_update_partial():
    """Test UserUpdate allows partial updates"""
    data = {
        "email": "newemail@example.com"
    }
    user = UserUpdate(**data)
    assert user.email == "newemail@example.com"
    assert user.password is None
```

**Step 2: Run tests (expected FAIL)**

```bash
pytest tests/test_schemas_user.py -v
# Expected: FAIL - ModuleNotFoundError: No module named 'app.schemas.user'
```

**Step 3: Implement UserCreate, UserRead, UserUpdate schemas**

```python
# app/schemas/user.py
from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List
from uuid import UUID
from datetime import datetime
from .base import UUIDTimestampedSchema, BaseSchema


class UserCreate(BaseSchema):
    """Schema for user registration/creation"""
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=72)
    username: str = Field(..., min_length=3, max_length=50)

    @property
    def validate_password_strength(self):
        """Validate password contains uppercase, lowercase, number, special char"""
        import re
        pwd = self.password
        if not (re.search(r'[A-Z]', pwd) and
                re.search(r'[a-z]', pwd) and
                re.search(r'[0-9]', pwd) and
                re.search(r'[!@#$%^&*]', pwd)):
            raise ValueError("Password must contain uppercase, lowercase, number, and special character")
        return True


class UserRead(UUIDTimestampedSchema):
    """Schema for user read response"""
    email: str
    username: str
    is_active: bool = True
    phone_number: Optional[str] = None


class UserUpdate(BaseSchema):
    """Schema for user update (partial)"""
    email: Optional[EmailStr] = None
    password: Optional[str] = Field(None, min_length=8, max_length=72)
    username: Optional[str] = Field(None, min_length=3, max_length=50)
    is_active: Optional[bool] = None


class UserProfileCreate(BaseSchema):
    """Schema for user profile creation"""
    first_name: str = Field(..., max_length=100)
    last_name: str = Field(..., max_length=100)
    phone_number: Optional[str] = Field(None, max_length=20)
    avatar_url: Optional[str] = None
    company: Optional[str] = Field(None, max_length=200)


class UserProfileRead(UUIDTimestampedSchema):
    """Schema for user profile read response"""
    user_id: UUID
    first_name: str
    last_name: str
    phone_number: Optional[str]
    avatar_url: Optional[str]
    company: Optional[str]


class UserProfileUpdate(BaseSchema):
    """Schema for user profile update"""
    first_name: Optional[str] = Field(None, max_length=100)
    last_name: Optional[str] = Field(None, max_length=100)
    phone_number: Optional[str] = Field(None, max_length=20)
    avatar_url: Optional[str] = None
    company: Optional[str] = Field(None, max_length=200)


class RoleRead(UUIDTimestampedSchema):
    """Schema for role read response"""
    name: str
    permissions: List[str]


class UserRoleCreate(BaseSchema):
    """Schema for assigning role to user"""
    user_id: UUID
    role_id: UUID
    assigned_by_id: Optional[UUID] = None
```

**Step 4: Run tests (verify PASS)**

```bash
pytest tests/test_schemas_user.py -v
# Expected: PASS (7/7 tests)
```

**Step 5: Commit**

```bash
git add app/schemas/user.py tests/test_schemas_user.py app/schemas/__init__.py
git commit -m "feat(schemas): add 8 user-related schemas with validation"
```

---

## Task 3: Credit Schemas (Group B - 4개)

**Files:**
- Create: `app/schemas/credit.py`
- Test: `tests/test_schemas_credit.py`

**Step 1: Write credit schema tests**

```python
# tests/test_schemas_credit.py
import pytest
from uuid import UUID
from pydantic import ValidationError
from app.schemas.credit import (
    CreditRead, CreditUpdate,
    CreditTransactionCreate, CreditTransactionRead
)


def test_credit_read_has_balances():
    """Test CreditRead includes all balance fields"""
    data = {
        "id": "550e8400-e29b-41d4-a716-446655440000",
        "user_id": "550e8400-e29b-41d4-a716-446655440001",
        "available_credits": 100.0,
        "reserved_credits": 50.0,
        "total_spent": 200.0
    }
    credit = CreditRead(**data)
    assert credit.available_credits == 100.0
    assert credit.reserved_credits == 50.0


def test_credit_update_partial():
    """Test CreditUpdate allows partial updates"""
    data = {
        "available_credits": 150.0
    }
    update = CreditUpdate(**data)
    assert update.available_credits == 150.0
    assert update.reserved_credits is None


def test_credit_transaction_enum_values():
    """Test CreditTransaction type enum"""
    data = {
        "credit_id": "550e8400-e29b-41d4-a716-446655440000",
        "amount": 50.0,
        "type": "PURCHASE",
        "reference_id": "order_123"
    }
    transaction = CreditTransactionCreate(**data)
    assert transaction.type in ["PURCHASE", "USAGE", "REFUND"]


def test_credit_transaction_read_has_timestamp():
    """Test CreditTransactionRead has timestamp"""
    data = {
        "id": "550e8400-e29b-41d4-a716-446655440000",
        "credit_id": "550e8400-e29b-41d4-a716-446655440001",
        "amount": 50.0,
        "type": "PURCHASE",
        "timestamp": "2025-12-10T10:00:00"
    }
    transaction = CreditTransactionRead(**data)
    assert transaction.timestamp is not None
```

**Step 2: Run tests (expected FAIL)**

```bash
pytest tests/test_schemas_credit.py -v
# Expected: FAIL - ModuleNotFoundError
```

**Step 3: Implement credit schemas**

```python
# app/schemas/credit.py
from pydantic import BaseModel, Field
from typing import Optional, Literal
from uuid import UUID
from datetime import datetime
from .base import UUIDTimestampedSchema, BaseSchema


class CreditRead(UUIDTimestampedSchema):
    """Schema for credit balance read response"""
    user_id: UUID
    available_credits: float = Field(..., ge=0)
    reserved_credits: float = Field(..., ge=0)
    total_spent: float = Field(..., ge=0)


class CreditUpdate(BaseSchema):
    """Schema for credit balance update"""
    available_credits: Optional[float] = Field(None, ge=0)
    reserved_credits: Optional[float] = Field(None, ge=0)
    total_spent: Optional[float] = Field(None, ge=0)


class CreditTransactionCreate(BaseSchema):
    """Schema for credit transaction creation"""
    credit_id: UUID
    amount: float = Field(..., gt=0)
    type: Literal["PURCHASE", "USAGE", "REFUND"]
    reference_id: Optional[str] = Field(None, max_length=255)


class CreditTransactionRead(UUIDTimestampedSchema):
    """Schema for credit transaction read response"""
    credit_id: UUID
    amount: float
    type: Literal["PURCHASE", "USAGE", "REFUND"]
    reference_id: Optional[str]
    timestamp: datetime
```

**Step 4: Run tests (verify PASS)**

```bash
pytest tests/test_schemas_credit.py -v
# Expected: PASS (4/4 tests)
```

**Step 5: Commit**

```bash
git add app/schemas/credit.py tests/test_schemas_credit.py
git commit -m "feat(schemas): add 4 credit-related schemas"
```

---

## Task 4: Video Schemas (Group C - 8개)

**Files:**
- Create: `app/schemas/video.py`
- Test: `tests/test_schemas_video.py`

**Step 1: Write video schema tests (simplified)**

```python
# tests/test_schemas_video.py
import pytest
from uuid import UUID
from app.schemas.video import (
    VideoTemplateCreate, VideoTemplateRead,
    VideoCreate, VideoRead,
    VideoGenerationRead, VideoRenderingRead
)


def test_video_template_read():
    """Test VideoTemplateRead"""
    data = {
        "id": "550e8400-e29b-41d4-a716-446655440000",
        "name": "Product Demo",
        "description": "Professional product demo template",
        "thumbnail_url": "https://example.com/thumb.jpg",
        "is_public": True
    }
    template = VideoTemplateRead(**data)
    assert template.name == "Product Demo"
    assert template.is_public is True


def test_video_create():
    """Test VideoCreate schema"""
    data = {
        "user_id": "550e8400-e29b-41d4-a716-446655440000",
        "title": "My Video",
        "prompt": "Create a video about...",
        "duration": 30,
        "resolution": "1080p",
        "model": "google_veo"
    }
    video = VideoCreate(**data)
    assert video.title == "My Video"
    assert video.duration == 30


def test_video_read_includes_status():
    """Test VideoRead includes status field"""
    data = {
        "id": "550e8400-e29b-41d4-a716-446655440000",
        "user_id": "550e8400-e29b-41d4-a716-446655440001",
        "title": "My Video",
        "status": "COMPLETED",
        "resolution": "1080p",
        "model": "google_veo"
    }
    video = VideoRead(**data)
    assert video.status in ["DRAFT", "QUEUED", "PROCESSING", "COMPLETED", "FAILED"]


def test_video_generation_read():
    """Test VideoGenerationRead"""
    data = {
        "id": "550e8400-e29b-41d4-a716-446655440000",
        "video_id": "550e8400-e29b-41d4-a716-446655440001",
        "status": "SUCCESS"
    }
    gen = VideoGenerationRead(**data)
    assert gen.status in ["PENDING", "PROCESSING", "SUCCESS", "FAILED"]


def test_video_rendering_read():
    """Test VideoRenderingRead"""
    data = {
        "id": "550e8400-e29b-41d4-a716-446655440000",
        "video_id": "550e8400-e29b-41d4-a716-446655440001",
        "format": "mp4",
        "status": "COMPLETED",
        "progress": 100,
        "output_url": "https://example.com/video.mp4"
    }
    render = VideoRenderingRead(**data)
    assert render.format in ["mp4", "webm", "mov"]
    assert render.progress == 100
```

**Step 2: Run tests (expected FAIL)**

```bash
pytest tests/test_schemas_video.py -v
```

**Step 3: Implement video schemas**

```python
# app/schemas/video.py
from pydantic import BaseModel, Field, HttpUrl
from typing import Optional, Literal, Dict, Any
from uuid import UUID
from .base import UUIDTimestampedSchema, BaseSchema


class VideoTemplateCreate(BaseSchema):
    """Schema for video template creation"""
    name: str = Field(..., max_length=200)
    description: Optional[str] = None
    thumbnail_url: Optional[HttpUrl] = None
    is_public: bool = True


class VideoTemplateRead(UUIDTimestampedSchema):
    """Schema for video template read response"""
    name: str
    description: Optional[str]
    thumbnail_url: Optional[str]
    is_public: bool


class VideoTemplateUpdate(BaseSchema):
    """Schema for video template update"""
    name: Optional[str] = Field(None, max_length=200)
    description: Optional[str] = None
    thumbnail_url: Optional[str] = None
    is_public: Optional[bool] = None


class VideoCreate(BaseSchema):
    """Schema for video creation"""
    user_id: UUID
    template_id: Optional[UUID] = None
    title: str = Field(..., max_length=200)
    prompt: str = Field(..., max_length=2000)
    duration: int = Field(..., ge=1, le=300)
    resolution: Literal["720p", "1080p", "2K", "4K"]
    model: Literal["google_veo", "openai_sora"]


class VideoRead(UUIDTimestampedSchema):
    """Schema for video read response"""
    user_id: UUID
    template_id: Optional[UUID]
    title: str
    prompt: str
    duration: int
    resolution: str
    model: str
    status: Literal["DRAFT", "QUEUED", "PROCESSING", "COMPLETED", "FAILED"]
    video_metadata: Optional[Dict[str, Any]] = None


class VideoUpdate(BaseSchema):
    """Schema for video update"""
    title: Optional[str] = Field(None, max_length=200)
    prompt: Optional[str] = Field(None, max_length=2000)
    status: Optional[Literal["DRAFT", "QUEUED", "PROCESSING", "COMPLETED", "FAILED"]] = None


class VideoGenerationRead(UUIDTimestampedSchema):
    """Schema for video generation read response"""
    video_id: UUID
    status: Literal["PENDING", "PROCESSING", "SUCCESS", "FAILED"]
    generation_metadata: Optional[Dict[str, Any]] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None


class VideoRenderingRead(UUIDTimestampedSchema):
    """Schema for video rendering read response"""
    video_id: UUID
    format: Literal["mp4", "webm", "mov"]
    status: Literal["PENDING", "PROCESSING", "COMPLETED", "FAILED"]
    progress: int = Field(..., ge=0, le=100)
    output_url: Optional[str] = None
```

**Step 4: Run tests (verify PASS)**

```bash
pytest tests/test_schemas_video.py -v
# Expected: PASS
```

**Step 5: Commit**

```bash
git add app/schemas/video.py tests/test_schemas_video.py
git commit -m "feat(schemas): add 8 video-related schemas"
```

---

## Task 5: Payment Schemas (Group D - 6개)

**Files:**
- Create: `app/schemas/payment.py`
- Test: `tests/test_schemas_payment.py`

**Implementation:** Similar to Tasks 2-4

```python
# app/schemas/payment.py
from pydantic import BaseModel, Field
from typing import Optional, Literal
from uuid import UUID
from decimal import Decimal
from .base import UUIDTimestampedSchema, BaseSchema


class PaymentMethodCreate(BaseSchema):
    """Schema for payment method creation"""
    user_id: UUID
    provider: Literal["STRIPE", "PAYPAL", "CREDIT_CARD"]
    provider_id: str = Field(..., max_length=255)
    is_default: bool = False


class PaymentMethodRead(UUIDTimestampedSchema):
    """Schema for payment method read response"""
    user_id: UUID
    provider: str
    is_default: bool


class PaymentMethodUpdate(BaseSchema):
    """Schema for payment method update"""
    is_default: Optional[bool] = None
    provider_id: Optional[str] = Field(None, max_length=255)


class PaymentCreate(BaseSchema):
    """Schema for payment creation"""
    user_id: UUID
    payment_method_id: UUID
    amount: Decimal = Field(..., decimal_places=2, gt=0)
    currency: Literal["USD", "EUR", "KRW"] = "USD"


class PaymentRead(UUIDTimestampedSchema):
    """Schema for payment read response"""
    user_id: UUID
    payment_method_id: UUID
    amount: Decimal
    currency: str
    status: Literal["PENDING", "COMPLETED", "FAILED", "REFUNDED"]
    stripe_payment_intent_id: Optional[str] = None


class InvoiceRead(UUIDTimestampedSchema):
    """Schema for invoice read response"""
    payment_id: UUID
    invoice_number: str = Field(..., max_length=100)
    total_amount: Decimal
    tax: Optional[Decimal] = None


class SubscriptionCreate(BaseSchema):
    """Schema for subscription creation"""
    user_id: UUID
    plan_type: Literal["FREE", "PRO", "ENTERPRISE"]


class SubscriptionRead(UUIDTimestampedSchema):
    """Schema for subscription read response"""
    user_id: UUID
    plan_type: str
    status: Literal["ACTIVE", "CANCELLED", "EXPIRED", "TRIAL"]
    current_period_end: Optional[datetime] = None
```

**Test file structure:** Same as Tasks 2-4

```bash
git add app/schemas/payment.py tests/test_schemas_payment.py
git commit -m "feat(schemas): add 6 payment-related schemas"
```

---

## Task 6: System Schemas (Group E - 4개)

**Files:**
- Create: `app/schemas/system.py`
- Test: `tests/test_schemas_system.py`

**Implementation:**

```python
# app/schemas/system.py
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any, Literal
from uuid import UUID
from .base import UUIDTimestampedSchema, BaseSchema


class AdminActionRead(UUIDTimestampedSchema):
    """Schema for admin action read response"""
    admin_id: UUID
    action_type: str = Field(..., max_length=100)
    target_resource: str = Field(..., max_length=50)
    target_id: str = Field(..., max_length=255)
    reason: Optional[str] = None


class APIKeyCreate(BaseSchema):
    """Schema for API key creation"""
    user_id: UUID
    name: str = Field(..., max_length=100)


class APIKeyRead(UUIDTimestampedSchema):
    """Schema for API key read response"""
    user_id: UUID
    name: str
    is_active: bool
    last_used_at: Optional[datetime] = None


class WebhookEventRead(UUIDTimestampedSchema):
    """Schema for webhook event read response"""
    event_type: str = Field(..., max_length=100)
    payload: Dict[str, Any]
    status: Literal["PENDING", "SENT", "FAILED"]
    retries: int = Field(default=0, ge=0)


class SystemConfigRead(UUIDTimestampedSchema):
    """Schema for system config read response"""
    key: str = Field(..., max_length=100)
    value: Dict[str, Any]
    description: Optional[str] = None


class FeatureFlagRead(UUIDTimestampedSchema):
    """Schema for feature flag read response"""
    name: str = Field(..., max_length=100)
    enabled: bool
    description: Optional[str] = None
```

**Commit:**

```bash
git add app/schemas/system.py tests/test_schemas_system.py
git commit -m "feat(schemas): add 4 system-related schemas"
```

---

## Task 7: Update app/schemas/__init__.py with all exports

**Step 1: Update exports**

```python
# app/schemas/__init__.py - add all imports
from .base import (
    BaseSchema,
    TimestampedSchema,
    UUIDSchema,
    UUIDTimestampedSchema,
)
from .user import (
    UserCreate, UserRead, UserUpdate,
    UserProfileCreate, UserProfileRead, UserProfileUpdate,
    RoleRead, UserRoleCreate,
)
from .credit import (
    CreditRead, CreditUpdate,
    CreditTransactionCreate, CreditTransactionRead,
)
from .video import (
    VideoTemplateCreate, VideoTemplateRead, VideoTemplateUpdate,
    VideoCreate, VideoRead, VideoUpdate,
    VideoGenerationRead, VideoRenderingRead,
)
from .payment import (
    PaymentMethodCreate, PaymentMethodRead, PaymentMethodUpdate,
    PaymentCreate, PaymentRead,
    InvoiceRead, SubscriptionCreate, SubscriptionRead,
)
from .system import (
    AdminActionRead, APIKeyCreate, APIKeyRead,
    WebhookEventRead, SystemConfigRead, FeatureFlagRead,
)

__all__ = [
    # Base
    "BaseSchema", "TimestampedSchema", "UUIDSchema", "UUIDTimestampedSchema",
    # User (8)
    "UserCreate", "UserRead", "UserUpdate",
    "UserProfileCreate", "UserProfileRead", "UserProfileUpdate",
    "RoleRead", "UserRoleCreate",
    # Credit (4)
    "CreditRead", "CreditUpdate",
    "CreditTransactionCreate", "CreditTransactionRead",
    # Video (8)
    "VideoTemplateCreate", "VideoTemplateRead", "VideoTemplateUpdate",
    "VideoCreate", "VideoRead", "VideoUpdate",
    "VideoGenerationRead", "VideoRenderingRead",
    # Payment (6)
    "PaymentMethodCreate", "PaymentMethodRead", "PaymentMethodUpdate",
    "PaymentCreate", "PaymentRead",
    "InvoiceRead", "SubscriptionCreate", "SubscriptionRead",
    # System (4)
    "AdminActionRead", "APIKeyCreate", "APIKeyRead",
    "WebhookEventRead", "SystemConfigRead", "FeatureFlagRead",
]
```

**Step 2: Test imports**

```bash
python -c "from app.schemas import *; print('All schemas imported successfully')"
```

**Step 3: Commit**

```bash
git add app/schemas/__init__.py
git commit -m "feat(schemas): export all 30 schemas from __init__.py"
```

---

## Task 8: Run All Schema Tests

```bash
pytest tests/test_schemas_*.py -v --tb=short
```

**Expected Output:**
```
tests/test_schemas_user.py ........... [7 passed]
tests/test_schemas_credit.py ........ [4 passed]
tests/test_schemas_video.py ......... [8 passed]
tests/test_schemas_payment.py ....... [6 passed]
tests/test_schemas_system.py ........ [4 passed]

=============== 29 passed in 2.34s ===============
```

---

## Phase 8 Complete Checklist

- [ ] Task 1: Base schemas created
- [ ] Task 2: 8 User schemas + 7 tests ✅ PASS
- [ ] Task 3: 4 Credit schemas + 4 tests ✅ PASS
- [ ] Task 4: 8 Video schemas + 8 tests ✅ PASS
- [ ] Task 5: 6 Payment schemas + 6 tests ✅ PASS
- [ ] Task 6: 4 System schemas + 4 tests ✅ PASS
- [ ] Task 7: All schemas exported
- [ ] Task 8: All tests passing (29/29)
- [ ] All files have been committed

**Total:** 30 Pydantic schemas + 33 test cases = ~1,500 lines of code

---

## Execution Instructions

**Two execution options:**

### Option 1: Parallel Implementation (RECOMMENDED)
Use **dispatching-parallel-agents** to divide Phase 8 into **3-4 parallel groups**:
- **Agent 1**: Task 1 (Base) + Task 2 (8 User schemas)
- **Agent 2**: Task 3 (4 Credit) + Task 4 (8 Video)
- **Agent 3**: Task 5 (6 Payment) + Task 6 (4 System)
- **Agent 4**: Task 7-8 (Integration & tests)

**Expected duration:** 2-4 hours (parallel) vs 5-7 hours (sequential)

### Option 2: Sequential Implementation
Run all 8 tasks sequentially in single session with reviews between tasks.

**Which approach would you prefer?**
