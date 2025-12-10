# Phase 1: Database Models 구현 계획

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** 20개의 SQLAlchemy ORM 모델 클래스 구현 및 Alembic 마이그레이션 작성으로 VEO Server 데이터베이스 계층 완성

**Architecture:**
- 계층적 구조: Base 클래스 상속 → UUID PK, 자동 타임스탐프 포함
- 관계 정의: 1:1, 1:N, N:M 관계 설정 (lazy loading, cascade)
- 동시성 제어: Credit 모델에 Optimistic Locking (version 컬럼)
- Alembic으로 SQL 자동 생성 및 마이그레이션

**Tech Stack:**
- SQLAlchemy 2.0 (async ORM)
- Alembic (마이그레이션 도구)
- PostgreSQL (프로덕션)
- SQLite (테스트)
- Pydantic 검증

---

## 📋 Task List (총 21개 작업)

### Task 1: Base Model 클래스 및 타입 정의

**Files:**
- Create: `app/models/base.py`
- Modify: `app/models/__init__.py`

**Step 1: Base Model 클래스 작성**

```python
# app/models/base.py
from datetime import datetime
from uuid import UUID, uuid4
from sqlalchemy import Column, DateTime, String, func
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import declarative_base

Base = declarative_base()

class BaseModel(Base):
    """모든 모델이 상속받을 기본 클래스"""
    __abstract__ = True

    id = Column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
```

**Step 2: 타입 정의 추가**

```python
# app/models/base.py에 추가
from enum import Enum

class UserRole(str, Enum):
    USER = "user"
    PREMIUM = "premium"
    ADMIN = "admin"

class UserStatus(str, Enum):
    ACTIVE = "active"
    INACTIVE = "inactive"
    SUSPENDED = "suspended"
    DELETED = "deleted"

class VideoModel(str, Enum):
    VEO_2 = "veo-2"
    VEO_1 = "veo-1"
    SORA = "sora"

class VideoResolution(str, Enum):
    P720 = "720p"
    P1080 = "1080p"
    P4K = "4k"

class VideoJobStatus(str, Enum):
    PENDING = "pending"
    QUEUED = "queued"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELED = "canceled"
    RESERVED = "reserved"

class PaymentStatus(str, Enum):
    PENDING = "pending"
    COMPLETED = "completed"
    FAILED = "failed"
    REFUNDED = "refunded"
    CANCELED = "canceled"

class CreditTransactionType(str, Enum):
    CHARGE = "charge"
    DEDUCT = "deduct"
    REFUND = "refund"
    BONUS = "bonus"
    ADMIN_ADJUST = "admin_adjust"
    RESERVE = "reserve"
    CONFIRM = "confirm"
    RELEASE = "release"

class AuditAction(str, Enum):
    LOGIN = "login"
    LOGOUT = "logout"
    CREDIT_DEDUCT = "credit_deduct"
    PAYMENT = "payment"
    ADMIN_ACTION = "admin_action"
    VIDEO_CREATE = "video_create"
    VIDEO_CANCEL = "video_cancel"

class RefundRequestReason(str, Enum):
    TECHNICAL_ISSUE = "technical_issue"
    USER_REQUEST = "user_request"
    OTHER = "other"

class RefundRequestStatus(str, Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    COMPLETED = "completed"
    FAILED = "failed"

class SystemEventSeverity(str, Enum):
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"
```

**Step 3: __init__.py 업데이트**

```python
# app/models/__init__.py
from .base import Base, BaseModel, (
    UserRole, UserStatus, VideoModel, VideoResolution,
    VideoJobStatus, PaymentStatus, CreditTransactionType,
    AuditAction, RefundRequestReason, RefundRequestStatus,
    SystemEventSeverity
)

__all__ = [
    "Base",
    "BaseModel",
    "UserRole",
    "UserStatus",
    "VideoModel",
    "VideoResolution",
    "VideoJobStatus",
    "PaymentStatus",
    "CreditTransactionType",
    "AuditAction",
    "RefundRequestReason",
    "RefundRequestStatus",
    "SystemEventSeverity",
]
```

**Step 4: 테스트 작성**

```python
# tests/unit/models/test_base.py
import pytest
from datetime import datetime
from uuid import UUID
from app.models import BaseModel, UserRole, VideoModel

def test_base_model_has_id():
    """BaseModel이 UUID id를 가져야 함"""
    instance = BaseModel()
    assert isinstance(instance.id, UUID)
    assert instance.id is not None

def test_enum_values():
    """Enum 값이 올바르게 정의되었는지 확인"""
    assert UserRole.USER.value == "user"
    assert UserRole.ADMIN.value == "admin"
    assert VideoModel.VEO_2.value == "veo-2"
    assert VideoModel.SORA.value == "sora"
```

**Step 5: 테스트 실행**

```bash
pytest tests/unit/models/test_base.py -v
```

Expected: PASS (모든 테스트 통과)

**Step 6: 커밋**

```bash
git add app/models/base.py app/models/__init__.py tests/unit/models/test_base.py
git commit -m "feat(models): add base model class and enum types"
```

---

### Task 2: User 및 UserCredentials 모델

**Files:**
- Create: `app/models/user.py`
- Modify: `app/models/__init__.py`

**Step 1: User 모델 구현**

```python
# app/models/user.py
from sqlalchemy import Column, String, Integer, Boolean, DateTime, Enum, Index, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from datetime import datetime
from app.models.base import BaseModel, UserRole, UserStatus

class User(BaseModel):
    """사용자 정보 모델"""
    __tablename__ = "users"

    # 식별자
    email = Column(String(254), unique=True, nullable=False, index=True)
    username = Column(String(32), unique=True, nullable=False, index=True)
    password_hash = Column(String(128), nullable=False)

    # 프로필
    first_name = Column(String(128), nullable=True)
    last_name = Column(String(128), nullable=True)
    avatar_url = Column(String(2048), nullable=True)

    # 상태
    role = Column(Enum(UserRole), default=UserRole.USER, nullable=False, index=True)
    status = Column(Enum(UserStatus), default=UserStatus.ACTIVE, nullable=False, index=True)
    is_email_verified = Column(Boolean, default=False, nullable=False)

    # 신용 (정규화: Credit 테이블과 1:1)
    current_credits = Column(Integer, default=0, nullable=False)

    # 시간
    last_login_at = Column(DateTime(timezone=True), nullable=True)

    # 관계
    credit_account = relationship("Credit", back_populates="user", uselist=False, cascade="all, delete-orphan")
    credit_transactions = relationship("CreditTransaction", back_populates="user", cascade="all, delete-orphan")
    videos = relationship("Video", back_populates="user", cascade="all, delete-orphan")
    payments = relationship("Payment", back_populates="user", cascade="all, delete-orphan")
    audit_logs = relationship("AuditLog", back_populates="user", cascade="all, delete-orphan")

    # 인덱스
    __table_args__ = (
        Index("idx_users_email", "email"),
        Index("idx_users_username", "username"),
        Index("idx_users_status", "status"),
        Index("idx_users_role", "role"),
        Index("idx_users_created_at", "created_at"),
    )

class UserCredentials(BaseModel):
    """사용자 자격증명 및 로그인 시도 추적"""
    __tablename__ = "user_credentials"

    user_id = Column(PG_UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, unique=True)

    # 로그인 시도
    failed_login_attempts = Column(Integer, default=0, nullable=False)
    locked_until = Column(DateTime(timezone=True), nullable=True)

    # 2FA
    two_factor_enabled = Column(Boolean, default=False, nullable=False)
    two_factor_secret = Column(String(32), nullable=True)

    # 관계
    user = relationship("User", foreign_keys=[user_id])

    __table_args__ = (
        Index("idx_user_credentials_user_id", "user_id"),
    )
```

**Step 2: 테스트 작성**

```python
# tests/unit/models/test_user.py
import pytest
from uuid import uuid4
from app.models import User, UserCredentials, UserRole, UserStatus

def test_user_creation():
    """User 모델 생성 테스트"""
    user = User(
        email="test@example.com",
        username="testuser",
        password_hash="hashed_password",
        role=UserRole.USER,
        status=UserStatus.ACTIVE
    )
    assert user.email == "test@example.com"
    assert user.username == "testuser"
    assert user.role == UserRole.USER
    assert user.status == UserStatus.ACTIVE
    assert user.current_credits == 0
    assert user.is_email_verified is False

def test_user_credentials_creation():
    """UserCredentials 모델 생성 테스트"""
    user_id = uuid4()
    creds = UserCredentials(user_id=user_id)
    assert creds.user_id == user_id
    assert creds.failed_login_attempts == 0
    assert creds.two_factor_enabled is False
```

**Step 3: 테스트 실행**

```bash
pytest tests/unit/models/test_user.py -v
```

Expected: PASS

**Step 4: 모델 초기화에 추가**

```python
# app/models/__init__.py에 추가
from .user import User, UserCredentials

__all__ = [
    # ... 기존 내용 ...
    "User",
    "UserCredentials",
]
```

**Step 5: 커밋**

```bash
git add app/models/user.py tests/unit/models/test_user.py app/models/__init__.py
git commit -m "feat(models): add User and UserCredentials models"
```

---

### Task 3: Credit 및 CreditTransaction 모델

**Files:**
- Create: `app/models/credit.py`

**Step 1: Credit 모델 (Optimistic Locking 포함)**

```python
# app/models/credit.py
from sqlalchemy import Column, Integer, DateTime, ForeignKey, Index, BigInteger
from sqlalchemy.orm import relationship
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from app.models.base import BaseModel

class Credit(BaseModel):
    """사용자 신용 계정 (Optimistic Locking으로 동시성 제어)"""
    __tablename__ = "credits"

    user_id = Column(PG_UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, unique=True)

    # 잔액
    balance = Column(BigInteger, default=0, nullable=False)
    version = Column(Integer, default=0, nullable=False)  # Optimistic Locking

    # 예약된 신용
    reserved_credits = Column(BigInteger, default=0, nullable=False)

    # 통계
    total_earned = Column(BigInteger, default=0, nullable=False)
    total_spent = Column(BigInteger, default=0, nullable=False)
    total_refunded = Column(BigInteger, default=0, nullable=False)

    # 시간
    last_transaction_at = Column(DateTime(timezone=True), nullable=True)

    # 관계
    user = relationship("User", back_populates="credit_account", foreign_keys=[user_id])
    transactions = relationship("CreditTransaction", back_populates="credit", cascade="all, delete-orphan")

    __table_args__ = (
        Index("idx_credits_user_id", "user_id"),
        Index("idx_credits_balance", "balance"),
    )

class CreditTransaction(BaseModel):
    """신용 거래 기록"""
    __tablename__ = "credit_transactions"

    user_id = Column(PG_UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    credit_id = Column(PG_UUID(as_uuid=True), ForeignKey("credits.id"), nullable=False)

    # 거래
    amount = Column(BigInteger, nullable=False)  # 양수: 증가, 음수: 감소
    type = Column(String(50), nullable=False)  # CreditTransactionType 값

    # 상세
    description = Column(String(512), nullable=False)
    reference_id = Column(PG_UUID(as_uuid=True), nullable=True)  # video_id, payment_id 등
    reference_type = Column(String(50), nullable=True)  # "video", "payment" 등

    # 상태
    status = Column(String(50), nullable=False)  # pending, completed, failed, canceled

    # 시간
    completed_at = Column(DateTime(timezone=True), nullable=True)

    # 관계
    user = relationship("User", back_populates="credit_transactions", foreign_keys=[user_id])
    credit = relationship("Credit", back_populates="transactions", foreign_keys=[credit_id])

    __table_args__ = (
        Index("idx_credit_transactions_user_id", "user_id"),
        Index("idx_credit_transactions_type", "type"),
        Index("idx_credit_transactions_status", "status"),
        Index("idx_credit_transactions_reference", "reference_id", "reference_type"),
        Index("idx_credit_transactions_created_at", "created_at"),
    )
```

**Step 2: 테스트 작성**

```python
# tests/unit/models/test_credit.py
import pytest
from uuid import uuid4
from app.models import Credit, CreditTransaction

def test_credit_creation():
    """Credit 모델 생성"""
    user_id = uuid4()
    credit = Credit(user_id=user_id, balance=1000)
    assert credit.user_id == user_id
    assert credit.balance == 1000
    assert credit.version == 0
    assert credit.reserved_credits == 0

def test_credit_transaction_creation():
    """CreditTransaction 모델 생성"""
    user_id = uuid4()
    credit_id = uuid4()
    txn = CreditTransaction(
        user_id=user_id,
        credit_id=credit_id,
        amount=100,
        type="deduct",
        description="Video generation",
        status="completed"
    )
    assert txn.amount == 100
    assert txn.type == "deduct"
    assert txn.status == "completed"
```

**Step 3: 테스트 실행 및 커밋**

```bash
pytest tests/unit/models/test_credit.py -v
git add app/models/credit.py tests/unit/models/test_credit.py
git commit -m "feat(models): add Credit and CreditTransaction models with optimistic locking"
```

---

### Task 4: Video, VideoJob, VideoDownload 모델

**Files:**
- Create: `app/models/video.py`

**Step 1: Video 모델 구현**

```python
# app/models/video.py
from sqlalchemy import Column, String, Integer, DateTime, Enum, ForeignKey, Index, Text, BigInteger
from sqlalchemy.orm import relationship
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from datetime import datetime, timedelta
from app.models.base import BaseModel, VideoModel, VideoResolution, VideoJobStatus

class Video(BaseModel):
    """비디오 생성 요청"""
    __tablename__ = "videos"

    user_id = Column(PG_UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)

    # 메타데이터
    title = Column(String(256), nullable=True)
    description = Column(Text, nullable=True)
    prompt = Column(Text, nullable=False)

    # 모델 정보
    model = Column(Enum(VideoModel), nullable=False)  # veo-2, veo-1, sora
    resolution = Column(Enum(VideoResolution), nullable=False)
    duration_seconds = Column(Integer, nullable=False)

    # URL/파일
    video_url = Column(String(2048), nullable=True)
    thumbnail_url = Column(String(2048), nullable=True)
    storage_path = Column(String(1024), nullable=True)

    # 크기
    file_size_bytes = Column(BigInteger, nullable=True)

    # 신용 비용
    credit_cost = Column(Integer, nullable=False)

    # 상태
    status = Column(String(50), nullable=False)  # pending, processing, completed, failed, canceled

    # 시간
    completed_at = Column(DateTime(timezone=True), nullable=True)
    expires_at = Column(DateTime(timezone=True), nullable=False)  # 30일 뒤

    # 관계
    user = relationship("User", back_populates="videos", foreign_keys=[user_id])
    job = relationship("VideoJob", back_populates="video", uselist=False, cascade="all, delete-orphan")
    credit_transaction = relationship("CreditTransaction", foreign_keys="[CreditTransaction.reference_id]", uselist=False)
    downloads = relationship("VideoDownload", back_populates="video", cascade="all, delete-orphan")

    __table_args__ = (
        Index("idx_videos_user_id", "user_id"),
        Index("idx_videos_status", "status"),
        Index("idx_videos_created_at", "created_at"),
        Index("idx_videos_expires_at", "expires_at"),
    )

class VideoJob(BaseModel):
    """비디오 생성 작업 추적"""
    __tablename__ = "video_jobs"

    video_id = Column(PG_UUID(as_uuid=True), ForeignKey("videos.id"), nullable=False, unique=True)

    # 외부 API
    external_job_id = Column(String(256), nullable=True)

    # 진행 상황
    status = Column(Enum(VideoJobStatus), default=VideoJobStatus.PENDING, nullable=False)
    progress_percentage = Column(Integer, default=0, nullable=False)

    # 에러
    error_message = Column(Text, nullable=True)
    error_code = Column(String(50), nullable=True)

    # 시간
    started_at = Column(DateTime(timezone=True), nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)

    # 재시도
    retry_count = Column(Integer, default=0, nullable=False)
    last_retry_at = Column(DateTime(timezone=True), nullable=True)
    max_retries = Column(Integer, default=3, nullable=False)

    # 관계
    video = relationship("Video", back_populates="job", foreign_keys=[video_id])

    __table_args__ = (
        Index("idx_video_jobs_video_id", "video_id"),
        Index("idx_video_jobs_status", "status"),
        Index("idx_video_jobs_external_job_id", "external_job_id"),
    )

class VideoDownload(BaseModel):
    """비디오 다운로드 링크 추적"""
    __tablename__ = "video_downloads"

    video_id = Column(PG_UUID(as_uuid=True), ForeignKey("videos.id"), nullable=False)
    user_id = Column(PG_UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)

    # 다운로드 링크
    download_url = Column(String(2048), nullable=False)
    expires_at = Column(DateTime(timezone=True), nullable=False)  # 1시간 뒤

    # 통계
    downloaded = Column(Boolean, default=False, nullable=False)
    downloaded_at = Column(DateTime(timezone=True), nullable=True)

    # 관계
    video = relationship("Video", back_populates="downloads", foreign_keys=[video_id])

    __table_args__ = (
        Index("idx_video_downloads_video_id", "video_id"),
        Index("idx_video_downloads_user_id", "user_id"),
        Index("idx_video_downloads_expires_at", "expires_at"),
    )
```

**Step 2: 테스트 및 커밋**

```python
# tests/unit/models/test_video.py
from uuid import uuid4
from app.models import Video, VideoJob, VideoDownload, VideoModel, VideoResolution

def test_video_creation():
    user_id = uuid4()
    video = Video(
        user_id=user_id,
        prompt="Create a video of a dog running",
        model=VideoModel.VEO_2,
        resolution=VideoResolution.P1080,
        duration_seconds=30,
        credit_cost=100,
        status="pending",
        expires_at=datetime.now() + timedelta(days=30)
    )
    assert video.user_id == user_id
    assert video.credit_cost == 100
```

```bash
pytest tests/unit/models/test_video.py -v
git add app/models/video.py tests/unit/models/test_video.py
git commit -m "feat(models): add Video, VideoJob, VideoDownload models"
```

---

### Task 5: Payment, PaymentTransaction, RefundRequest 모델

**Files:**
- Create: `app/models/payment.py`

**Step 1: Payment 및 관련 모델 구현**

```python
# app/models/payment.py
from decimal import Decimal
from sqlalchemy import Column, String, Numeric, DateTime, ForeignKey, Index, Text, Boolean
from sqlalchemy.orm import relationship
from sqlalchemy.dialects.postgresql import UUID as PG_UUID, JSON
from app.models.base import BaseModel, PaymentStatus, RefundRequestReason, RefundRequestStatus

class Payment(BaseModel):
    """결제 정보"""
    __tablename__ = "payments"

    user_id = Column(PG_UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)

    # 결제 정보
    amount = Column(Numeric(10, 2), nullable=False)  # USD
    currency = Column(String(3), default="usd", nullable=False)
    credits_amount = Column(Integer, nullable=False)  # 구매할 신용

    # Stripe
    stripe_payment_intent_id = Column(String(256), unique=True, nullable=False)
    stripe_charge_id = Column(String(256), nullable=True)

    # 상태
    status = Column(String(50), nullable=False)  # pending, completed, failed, refunded, canceled

    # 상세
    description = Column(String(512), nullable=True)
    metadata = Column(JSON, nullable=True)

    # 시간
    completed_at = Column(DateTime(timezone=True), nullable=True)

    # 관계
    user = relationship("User", back_populates="payments", foreign_keys=[user_id])
    transactions = relationship("PaymentTransaction", back_populates="payment", cascade="all, delete-orphan")
    refund_requests = relationship("RefundRequest", back_populates="payment", cascade="all, delete-orphan")

    __table_args__ = (
        Index("idx_payments_user_id", "user_id"),
        Index("idx_payments_status", "status"),
        Index("idx_payments_stripe_id", "stripe_payment_intent_id"),
        Index("idx_payments_created_at", "created_at"),
    )

class PaymentTransaction(BaseModel):
    """결제 거래 기록"""
    __tablename__ = "payment_transactions"

    payment_id = Column(PG_UUID(as_uuid=True), ForeignKey("payments.id"), nullable=False)

    # 거래
    amount = Column(Numeric(10, 2), nullable=False)
    type = Column(String(50), nullable=False)  # charge, refund, reversal

    # Stripe
    stripe_transaction_id = Column(String(256), nullable=False)

    # 상태
    status = Column(String(50), nullable=False)  # pending, completed, failed

    # 시간
    completed_at = Column(DateTime(timezone=True), nullable=True)

    # 관계
    payment = relationship("Payment", back_populates="transactions", foreign_keys=[payment_id])

    __table_args__ = (
        Index("idx_payment_transactions_payment_id", "payment_id"),
        Index("idx_payment_transactions_type", "type"),
        Index("idx_payment_transactions_status", "status"),
    )

class RefundRequest(BaseModel):
    """환불 요청"""
    __tablename__ = "refund_requests"

    user_id = Column(PG_UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    payment_id = Column(PG_UUID(as_uuid=True), ForeignKey("payments.id"), nullable=False)
    video_id = Column(PG_UUID(as_uuid=True), ForeignKey("videos.id"), nullable=True)

    # 환불 정보
    reason = Column(Enum(RefundRequestReason), nullable=False)
    description = Column(Text, nullable=False)

    # 상태
    status = Column(Enum(RefundRequestStatus), default=RefundRequestStatus.PENDING, nullable=False)

    # 승인자
    approved_by_admin_id = Column(PG_UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)

    # 시간
    completed_at = Column(DateTime(timezone=True), nullable=True)

    # 관계
    user = relationship("User", foreign_keys=[user_id])
    payment = relationship("Payment", back_populates="refund_requests", foreign_keys=[payment_id])
    approved_by_admin = relationship("User", foreign_keys=[approved_by_admin_id])

    __table_args__ = (
        Index("idx_refund_requests_user_id", "user_id"),
        Index("idx_refund_requests_payment_id", "payment_id"),
        Index("idx_refund_requests_status", "status"),
    )
```

**Step 2: 테스트 및 커밋**

```bash
pytest tests/unit/models/test_payment.py -v
git add app/models/payment.py tests/unit/models/test_payment.py
git commit -m "feat(models): add Payment, PaymentTransaction, RefundRequest models"
```

---

### Task 6: AuditLog 및 SystemEvent 모델

**Files:**
- Create: `app/models/logging.py`

**Step 1: AuditLog 및 SystemEvent 구현**

```python
# app/models/logging.py
from sqlalchemy import Column, String, DateTime, ForeignKey, Index, Text, Integer
from sqlalchemy.orm import relationship
from sqlalchemy.dialects.postgresql import UUID as PG_UUID, JSON
from app.models.base import BaseModel, AuditAction, SystemEventSeverity

class AuditLog(BaseModel):
    """감시 로그"""
    __tablename__ = "audit_logs"

    user_id = Column(PG_UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)

    # 액션
    action = Column(Enum(AuditAction), nullable=False)
    resource_type = Column(String(50), nullable=False)  # user, video, payment, credit
    resource_id = Column(PG_UUID(as_uuid=True), nullable=True)

    # 상세
    changes = Column(JSON, nullable=True)  # {before: {}, after: {}}
    ip_address = Column(String(45), nullable=True)  # IPv4 또는 IPv6
    user_agent = Column(String(512), nullable=True)

    # 관계
    user = relationship("User", back_populates="audit_logs", foreign_keys=[user_id])

    __table_args__ = (
        Index("idx_audit_logs_user_id", "user_id"),
        Index("idx_audit_logs_action", "action"),
        Index("idx_audit_logs_resource", "resource_type", "resource_id"),
        Index("idx_audit_logs_created_at", "created_at"),
    )

class SystemEvent(BaseModel):
    """시스템 이벤트"""
    __tablename__ = "system_events"

    # 이벤트
    event_type = Column(String(100), nullable=False)  # api_error, db_error, external_api_error, payment_failed
    severity = Column(Enum(SystemEventSeverity), nullable=False)

    # 상세
    message = Column(Text, nullable=False)
    details = Column(JSON, nullable=True)

    __table_args__ = (
        Index("idx_system_events_severity", "severity"),
        Index("idx_system_events_event_type", "event_type"),
        Index("idx_system_events_created_at", "created_at"),
    )

class RateLimitLog(BaseModel):
    """레이트 제한 로그"""
    __tablename__ = "rate_limit_logs"

    user_id = Column(PG_UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)

    # 정보
    endpoint = Column(String(512), nullable=False)
    request_count = Column(Integer, nullable=False)
    window_start = Column(DateTime(timezone=True), nullable=False)
    window_end = Column(DateTime(timezone=True), nullable=False)

    # 상태
    limited = Column(Boolean, nullable=False)

    __table_args__ = (
        Index("idx_rate_limit_logs_user_id", "user_id"),
        Index("idx_rate_limit_logs_endpoint", "endpoint"),
        Index("idx_rate_limit_logs_window", "window_start", "window_end"),
    )
```

**Step 2: 테스트 및 커밋**

```bash
pytest tests/unit/models/test_logging.py -v
git add app/models/logging.py tests/unit/models/test_logging.py
git commit -m "feat(models): add AuditLog, SystemEvent, RateLimitLog models"
```

---

### Task 7: Admin 모델

**Files:**
- Create: `app/models/admin.py`

**Step 1: Admin 및 AdminSession 구현**

```python
# app/models/admin.py
from sqlalchemy import Column, String, Integer, DateTime, ForeignKey, Index, Boolean
from sqlalchemy.orm import relationship
from sqlalchemy.dialects.postgresql import UUID as PG_UUID, ARRAY
from app.models.base import BaseModel

class Admin(BaseModel):
    """관리자 정보"""
    __tablename__ = "admins"

    user_id = Column(PG_UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, unique=True)

    # 관리자 권한
    permissions = Column(ARRAY(String(100)), default=[], nullable=False)

    # 감시
    actions_count = Column(Integer, default=0, nullable=False)
    last_action_at = Column(DateTime(timezone=True), nullable=True)

    # 관계
    user = relationship("User", foreign_keys=[user_id])

    __table_args__ = (
        Index("idx_admins_user_id", "user_id"),
    )

class AdminSession(BaseModel):
    """관리자 세션"""
    __tablename__ = "admin_sessions"

    admin_id = Column(PG_UUID(as_uuid=True), ForeignKey("admins.id"), nullable=False)

    # 세션
    session_token = Column(String(256), unique=True, nullable=False)
    ip_address = Column(String(45), nullable=False)
    user_agent = Column(String(512), nullable=False)

    # 시간
    expires_at = Column(DateTime(timezone=True), nullable=False)
    last_activity_at = Column(DateTime(timezone=True), nullable=False)

    # 상태
    is_active = Column(Boolean, default=True, nullable=False)

    # 관계
    admin = relationship("Admin", foreign_keys=[admin_id])

    __table_args__ = (
        Index("idx_admin_sessions_admin_id", "admin_id"),
        Index("idx_admin_sessions_token", "session_token"),
        Index("idx_admin_sessions_expires_at", "expires_at"),
    )
```

**Step 2: 테스트 및 커밋**

```bash
pytest tests/unit/models/test_admin.py -v
git add app/models/admin.py tests/unit/models/test_admin.py
git commit -m "feat(models): add Admin and AdminSession models"
```

---

### Task 8: 모든 모델을 __init__.py에 등록

**Files:**
- Modify: `app/models/__init__.py`

**Step 1: 모든 모델 import**

```python
# app/models/__init__.py
from .base import (
    Base,
    BaseModel,
    UserRole,
    UserStatus,
    VideoModel,
    VideoResolution,
    VideoJobStatus,
    PaymentStatus,
    CreditTransactionType,
    AuditAction,
    RefundRequestReason,
    RefundRequestStatus,
    SystemEventSeverity,
)
from .user import User, UserCredentials
from .credit import Credit, CreditTransaction
from .video import Video, VideoJob, VideoDownload
from .payment import Payment, PaymentTransaction, RefundRequest
from .logging import AuditLog, SystemEvent, RateLimitLog
from .admin import Admin, AdminSession

__all__ = [
    # Base
    "Base",
    "BaseModel",
    # Enums
    "UserRole",
    "UserStatus",
    "VideoModel",
    "VideoResolution",
    "VideoJobStatus",
    "PaymentStatus",
    "CreditTransactionType",
    "AuditAction",
    "RefundRequestReason",
    "RefundRequestStatus",
    "SystemEventSeverity",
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
    "Admin",
    "AdminSession",
]
```

**Step 2: 통합 테스트**

```python
# tests/unit/models/test_imports.py
from app.models import (
    Base, BaseModel, User, Credit, Video, Payment,
    AuditLog, Admin, UserRole, VideoModel, PaymentStatus
)

def test_all_models_importable():
    """모든 모델과 Enum이 정상적으로 import 가능"""
    assert Base is not None
    assert BaseModel is not None
    assert User is not None
    assert len(VideoModel.__members__) == 3
    assert PaymentStatus.COMPLETED.value == "completed"
```

**Step 3: 테스트 및 커밋**

```bash
pytest tests/unit/models/test_imports.py -v
git add app/models/__init__.py tests/unit/models/test_imports.py
git commit -m "feat(models): register all models and update __init__.py"
```

---

### Task 9: Alembic 초기 마이그레이션 생성

**Files:**
- Create/Modify: `alembic/versions/001_initial_schema.py`

**Step 1: Alembic 마이그레이션 파일 생성**

```bash
cd /home/ubuntu/veo_server
alembic revision --autogenerate -m "Initial schema with all models"
```

**Step 2: 생성된 마이그레이션 파일 검증**

```python
# alembic/versions/XXX_initial_schema.py
# (Alembic이 자동으로 생성한 내용 확인)
# - 모든 테이블 생성
# - 인덱스 생성
# - 외래 키 설정
# - Enum 타입 생성 (PostgreSQL)
```

**Step 3: 마이그레이션 테스트**

```bash
# 마이그레이션 적용
alembic upgrade head

# 결과 확인 (psql 또는 다른 도구)
# SELECT table_name FROM information_schema.tables WHERE table_schema = 'public';
```

**Step 4: 커밋**

```bash
git add alembic/versions/
git commit -m "feat(migrations): create initial schema migration with all models"
```

---

### Task 10: 마이그레이션 테스트 (단위 테스트)

**Files:**
- Create: `tests/unit/test_migrations.py`

**Step 1: 마이그레이션 테스트 작성**

```python
# tests/unit/test_migrations.py
import pytest
from alembic.command import upgrade, downgrade
from alembic.config import Config
from sqlalchemy import inspect

@pytest.fixture
def alembic_config():
    config = Config("alembic.ini")
    return config

def test_migrations_upgrade(alembic_config):
    """마이그레이션 upgrade 테스트"""
    upgrade(alembic_config, "head")
    # 모든 테이블이 생성되었는지 확인
    # (실제 DB 연결 필요)

def test_migrations_downgrade(alembic_config):
    """마이그레이션 downgrade 테스트"""
    downgrade(alembic_config, "-1")
    # 테이블이 삭제되었는지 확인
```

**Step 2: 테스트 실행**

```bash
pytest tests/unit/test_migrations.py -v
```

**Step 3: 커밋**

```bash
git add tests/unit/test_migrations.py
git commit -m "test(migrations): add migration tests"
```

---

### Task 11: 전체 Models 통합 테스트

**Files:**
- Create: `tests/integration/test_models_integration.py`

**Step 1: 통합 테스트 작성**

```python
# tests/integration/test_models_integration.py
import pytest
from datetime import datetime, timedelta
from uuid import uuid4
from sqlalchemy import select
from app.models import (
    User, Credit, Video, Payment, AuditLog, Admin,
    UserRole, VideoModel, PaymentStatus
)

@pytest.mark.asyncio
async def test_user_creation_with_relationships(db_session):
    """사용자 생성 및 관계 테스트"""
    user = User(
        email="test@example.com",
        username="testuser",
        password_hash="hash",
        role=UserRole.USER,
    )
    db_session.add(user)
    await db_session.flush()

    credit = Credit(user_id=user.id, balance=1000)
    db_session.add(credit)
    await db_session.commit()

    # 조회
    result = await db_session.execute(select(User).where(User.id == user.id))
    fetched_user = result.scalar_one()
    assert fetched_user.email == "test@example.com"

@pytest.mark.asyncio
async def test_video_creation_with_job(db_session):
    """비디오 생성 및 작업 추적 테스트"""
    user_id = uuid4()
    video = Video(
        user_id=user_id,
        prompt="Test prompt",
        model=VideoModel.VEO_2,
        resolution="1080p",
        duration_seconds=30,
        credit_cost=100,
        status="pending",
        expires_at=datetime.utcnow() + timedelta(days=30)
    )
    db_session.add(video)
    await db_session.flush()

    assert video.id is not None
    assert video.credit_cost == 100
```

**Step 2: 통합 테스트 실행 및 커밋**

```bash
pytest tests/integration/test_models_integration.py -v
git add tests/integration/test_models_integration.py
git commit -m "test(models): add integration tests for model relationships"
```

---

### Task 12: conftest.py 업데이트 (Models fixture 추가)

**Files:**
- Modify: `tests/conftest.py`

**Step 1: Models fixture 추가**

```python
# tests/conftest.py에 추가
import pytest
from uuid import uuid4
from app.models import User, Credit, Video, Payment, UserRole

@pytest.fixture
async def sample_user(db_session):
    """테스트용 샘플 사용자"""
    user = User(
        email="sample@example.com",
        username="sampleuser",
        password_hash="hashed_password",
        role=UserRole.USER,
    )
    db_session.add(user)
    await db_session.flush()
    return user

@pytest.fixture
async def sample_credit(db_session, sample_user):
    """테스트용 샘플 신용"""
    credit = Credit(user_id=sample_user.id, balance=10000)
    db_session.add(credit)
    await db_session.commit()
    return credit

@pytest.fixture
async def sample_user_with_credit(sample_user, sample_credit):
    """신용이 포함된 샘플 사용자"""
    return sample_user
```

**Step 2: 커밋**

```bash
git add tests/conftest.py
git commit -m "test(conftest): add model fixtures for testing"
```

---

## 최종 Task 13: Phase 1 완료 검증 및 문서화

**Files:**
- Create: `docs/reports/PHASE_1_MODELS_COMPLETION_REPORT.md`

**Step 1: 완료 보고서 작성**

```markdown
# Phase 1: Database Models 완성 보고서

**작성일**: 2025-12-09
**완성일**: [오늘 날짜]
**상태**: ✅ COMPLETED

## 완성된 작업

### 모델 (13개 클래스, ~800줄)
- ✅ BaseModel (기본 클래스)
- ✅ User (사용자)
- ✅ UserCredentials (자격증명)
- ✅ Credit (신용 - Optimistic Locking 포함)
- ✅ CreditTransaction (거래 기록)
- ✅ Video (비디오)
- ✅ VideoJob (작업 추적)
- ✅ VideoDownload (다운로드 링크)
- ✅ Payment (결제)
- ✅ PaymentTransaction (결제 거래)
- ✅ RefundRequest (환불 요청)
- ✅ AuditLog (감시 로그)
- ✅ SystemEvent (시스템 이벤트)
- ✅ Admin (관리자)
- ✅ AdminSession (관리자 세션)

### Enums (9개)
- ✅ UserRole, UserStatus
- ✅ VideoModel, VideoResolution, VideoJobStatus
- ✅ PaymentStatus, CreditTransactionType
- ✅ AuditAction, RefundRequestReason, RefundRequestStatus
- ✅ SystemEventSeverity

### 마이그레이션
- ✅ Alembic 초기 마이그레이션 생성

### 테스트
- ✅ 단위 테스트: 모델 생성 및 기본 속성
- ✅ 통합 테스트: 관계 및 상호작용
- ✅ 마이그레이션 테스트

## 다음 단계: Phase 2 + 3

### Phase 2: Pydantic Schemas (병렬 - Agent 1)
- UserSignupRequest, UserLoginRequest 등 30개 스키마

### Phase 3: Business Logic Services (병렬 - Agent 2)
- AuthService, CreditService, PaymentService, VideoService, AdminService
```

**Step 2: 최종 커밋**

```bash
git add docs/reports/PHASE_1_MODELS_COMPLETION_REPORT.md
git commit -m "docs(phase1): add completion report"
```

---

## 🎯 Phase 1 완료 후 다음 단계

Phase 1이 완료되면:

### ✅ Phase 2 + 3 병렬 시작 (dispatching-parallel-agents)
- **Agent 1**: Schemas (30개) + 단위 테스트
- **Agent 2**: Services (5개) + 단위 테스트

### 각 Agent 지시사항
```
"이 작업을 시작하기 전에:
 1. using-superpowers로 관련 스킬 확인
 2. brainstorming 스킬로 설계 최적화
 3. writing-plans 스킬로 상세 계획 수립
 4. 계획에 따라 단계별 구현
 5. verification-before-completion으로 테스트 및 검증"
```

---

## 📋 Task 완료 체크리스트

- [ ] Task 1: Base Model & Enums (5 단계)
- [ ] Task 2: User & UserCredentials (6 단계)
- [ ] Task 3: Credit & CreditTransaction (3 단계)
- [ ] Task 4: Video & 관련 (3 단계)
- [ ] Task 5: Payment & 관련 (3 단계)
- [ ] Task 6: Logging 모델 (3 단계)
- [ ] Task 7: Admin 모델 (3 단계)
- [ ] Task 8: 모든 모델 등록 (3 단계)
- [ ] Task 9: Alembic 마이그레이션 (4 단계)
- [ ] Task 10: 마이그레이션 테스트 (3 단계)
- [ ] Task 11: 통합 테스트 (2 단계)
- [ ] Task 12: conftest.py 업데이트 (2 단계)
- [ ] Task 13: 완료 보고서 (2 단계)

**총 작업: 13개 Task × 평균 3-4 단계 = 약 45-52 단계**

**예상 시간: 5-7일 (하루 8단계 기준)**

