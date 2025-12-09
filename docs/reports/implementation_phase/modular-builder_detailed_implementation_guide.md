# VEO Server - 상세 구현 진행 가이드 (71개 파일)

**문서 버전**: 1.0
**생성**: 2025-12-07
**대상**: modular-builder Agent, test-coverage Agent, security-guardian Agent
**상태**: Phase 6 Implementation - 연속 진행 (6/77 완료 후)

---

## 📋 Executive Summary

modular-builder가 기초 6개 파일(requirements.txt, .env.example, pyproject.toml, .gitignore, app/core/config.py, __init__.py)을 완성했습니다.

**이 문서의 목적**:
- 남은 71개 파일의 구현 순서 및 우선순위 명시
- 각 파일별 목적, 주요 클래스/함수, 코드 패턴 정의
- 파일 간 의존성 관계 정리
- test-coverage와 security-guardian의 검증 포인트 사전 정의

**구현 전략**:
- **Phase 6-1 (Critical Infrastructure)**: 핵심 15개 파일 구현 (데이터베이스, 보안, 예외처리)
- **Phase 6-2 (Core Models)**: 9개 SQLAlchemy 모델 구현
- **Phase 6-3 (Schemas & Services)**: 12개 Pydantic 스키마, 15개 서비스 로직 구현
- **Phase 6-4 (API Routers)**: 6개 API 라우터 구현
- **Phase 6-5 (Integrations)**: 5개 외부 API 통합 구현

---

## 🎯 파일 완성도 현황

### ✅ 완료된 파일 (6/77)

```
backend/
├── requirements.txt                           ✅ 완료
├── pyproject.toml                              ✅ 완료
├── .env.example                                ✅ 완료
├── .gitignore                                  ✅ 완료
├── app/
│   ├── __init__.py                             ✅ 완료
│   └── core/
│       └── config.py                           ✅ 완료
```

**현재 상태**:
- 기초 설정 및 의존성 정의 완료
- 환경변수 템플릿 정의 완료
- Pydantic Settings 기반 설정 로더 완료

---

## 📂 남은 71개 파일 구현 계획

### Phase 6-1: Critical Infrastructure (15개 파일) - 최우선

**파일 목록** (의존성 순서):

#### 1️⃣ `app/core/database.py` (중요도: 🔴 Critical)

**목적**: SQLAlchemy 비동기 엔진 및 세션 설정

**주요 내용**:
```python
# 핵심 구성요소
- Engine: create_async_engine() with PostgreSQL driver
- SessionLocal: async_sessionmaker
- Base: declarative_base() for ORM models
- get_db(): FastAPI Depends 함수
- init_db(): 테이블 생성 함수

# 설정 값
- SQLALCHEMY_DATABASE_URL: 환경변수로부터
- echo: DEBUG 모드 시 SQL 출력
- pool_size: 20, max_overflow: 0
- isolation_level: SERIALIZABLE
```

**코드 패턴**:
```python
from sqlalchemy.ext.asyncio import (
    create_async_engine,
    AsyncSession,
    async_sessionmaker
)
from sqlalchemy.orm import declarative_base

Base = declarative_base()

async def get_db():
    async with SessionLocal() as session:
        yield session
```

**의존성**: config.py
**테스트 포인트**: DB 연결, 세션 관리

---

#### 2️⃣ `app/core/security.py` (중요도: 🔴 Critical)

**목적**: JWT, bcrypt 기반 보안 유틸리티

**주요 함수**:
```python
# JWT 관련
- create_access_token(data: dict, expires_delta: Optional[timedelta])
- create_refresh_token(data: dict, expires_delta: Optional[timedelta])
- verify_token(token: str) -> dict
- decode_token(token: str) -> dict

# 비밀번호 관련
- hash_password(password: str) -> str
- verify_password(plain_password: str, hashed_password: str) -> bool

# 의존성 함수
- get_current_user(token: str = Depends(...)) -> User
- get_current_admin(current_user: User = Depends(...)) -> User
```

**핵심 구현**:
- Algorithm: HS256
- Access Token: 15분 TTL
- Refresh Token: 7일 TTL
- JWT Secret: config.SECRET_KEY로부터
- Bcrypt rounds: 12

**의존성**: config.py
**보안 검증 포인트**: Token 만료 시간, Bcrypt strength, RBAC

---

#### 3️⃣ `app/core/exceptions.py` (중요도: 🔴 Critical)

**목적**: 프로젝트 전역 예외 클래스 정의 (70+ 종류)

**주요 예외 그룹**:
```python
# HTTP 4xx Errors (Client)
HTTPException 기반:
- 400: BadRequest
- 401: Unauthorized, InvalidCredentials, TokenExpired, TokenRevoked
- 403: Forbidden, InsufficientPermissions, AccountSuspended
- 404: NotFound (User, Video, Payment, Credit)
- 409: Conflict (DuplicateEmail, ConcurrentModification, InsufficientCredit)
- 429: TooManyRequests (RateLimitExceeded)

# HTTP 5xx Errors (Server)
- 500: InternalServerError, DatabaseError
- 502: ExternalAPIError, StripeError, VeoError, SoraError
- 503: ServiceUnavailable, RedisConnectionError

# 비즈니스 로직 예외
- CreditTransactionError
- RefundRequestError
- VideoGenerationError
- PaymentProcessingError
- AdminActionError
```

**코드 구조**:
```python
class VeoException(Exception):
    """Base exception"""
    status_code: int = 500
    detail: str = "Internal Server Error"

class InvalidCredentials(VeoException):
    status_code = 401
    detail = "Invalid email or password"
```

**의존성**: None
**테스트 포인트**: 모든 HTTP 상태 코드 커버리지

---

#### 4️⃣ `app/core/error_handler.py` (중요도: 🔴 Critical)

**목적**: FastAPI 글로벌 예외 핸들러

**주요 기능**:
```python
# 등록할 예외 핸들러
- VeoException → JSONResponse(status_code, detail)
- ValidationError → 400 with field errors
- Uncaught Exception → 500 with generic message

# 응답 형식 (일관성)
{
    "error": "ErrorType",
    "message": "상세 메시지",
    "status_code": 400,
    "timestamp": "2025-12-07T...",
    "trace_id": "uuid"  # 디버깅용
}
```

**구현**:
```python
@app.exception_handler(VeoException)
async def veo_exception_handler(request: Request, exc: VeoException):
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": exc.__class__.__name__, "message": exc.detail}
    )
```

**의존성**: exceptions.py
**보안 포인트**: 스택 트레이스 노출 금지

---

#### 5️⃣ `app/core/logging.py` (중요도: 🟠 High)

**목적**: 구조화된 로깅 설정

**주요 기능**:
```python
- JSON 형식 로깅 (ELK 스택 호환)
- 요청 ID 추적 (correlation_id)
- 민감 데이터 마스킹 (passwords, tokens)
- 다양한 레벨: DEBUG, INFO, WARNING, ERROR, CRITICAL

# 로그 구조
{
    "timestamp": "2025-12-07T10:30:00Z",
    "level": "INFO",
    "logger": "app.services.auth",
    "message": "User login successful",
    "user_id": "uuid",
    "correlation_id": "uuid",
    "response_time_ms": 150
}
```

**의존성**: config.py
**테스트 포인트**: 민감 정보 마스킹, 로그 레벨

---

#### 6️⃣ `app/core/dependencies.py` (중요도: 🟠 High)

**목적**: FastAPI 의존성 주입 함수 정의

**주요 함수**:
```python
# 데이터베이스
- get_db() -> AsyncSession

# 인증/인가
- get_current_user() -> User
- get_current_admin() -> User

# 검증
- validate_credit_amount(amount: int)
- validate_user_id(user_id: UUID)
- validate_email(email: str)

# 레이트 제한
- rate_limit_check(request: Request)
```

**코드 예시**:
```python
async def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: AsyncSession = Depends(get_db)
) -> User:
    # 1. Token 검증
    payload = verify_token(token)
    # 2. DB에서 사용자 조회
    user = await db.get(User, payload["sub"])
    # 3. 활성 상태 확인
    if user.status != UserStatus.ACTIVE:
        raise AccountSuspended()
    return user
```

**의존성**: security.py, database.py, schemas (User)
**보안 포인트**: Token 검증, 사용자 상태 확인

---

#### 7️⃣ `app/core/__init__.py`

**목적**: 핵심 모듈 export

```python
from .config import settings
from .database import Base, SessionLocal, get_db
from .security import (
    create_access_token,
    create_refresh_token,
    verify_token,
    hash_password,
    verify_password,
    get_current_user,
    get_current_admin
)
from .exceptions import VeoException
from .error_handler import setup_error_handlers
from .logging import setup_logging
from .dependencies import (
    get_db,
    get_current_user,
    get_current_admin,
    rate_limit_check
)
```

---

#### 8️⃣ `app/main.py` (중요도: 🔴 Critical)

**목적**: FastAPI 애플리케이션 초기화 및 실행

**주요 구성**:
```python
# 앱 생성
app = FastAPI(
    title="VEO Server",
    description="Video Generation API",
    version="1.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc"
)

# CORS 설정
CORSMiddleware(
    allow_origins=["http://localhost:3000"],  # 환경변수로부터
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)

# 라우터 등록
app.include_router(auth_router, prefix="/v1/auth")
app.include_router(video_router, prefix="/v1/videos")
app.include_router(credit_router, prefix="/v1/credits")
app.include_router(payment_router, prefix="/v1/payments")
app.include_router(admin_router, prefix="/v1/admin")

# 이벤트 핸들러
@app.on_event("startup")
async def startup_event():
    # 데이터베이스 초기화
    # Redis 연결 확인
    # 외부 API 클라이언트 초기화

@app.on_event("shutdown")
async def shutdown_event():
    # 리소스 정리
```

**의존성**: 모든 라우터, 설정, 미들웨어
**테스트 포인트**: 앱 시작/종료, 라우터 등록

---

#### 9️⃣ `app/utils/__init__.py`

**목적**: 유틸리티 모듈 export

```python
from .helpers import (
    generate_uuid,
    get_current_timestamp,
    format_timestamp,
    mask_email,
    mask_credit_card
)
from .validators import (
    validate_email_format,
    validate_password_strength,
    validate_url,
    validate_amount_precision
)
from .converters import (
    cents_to_dollars,
    dollars_to_cents,
    serialize_date
)
```

---

#### 🔟 `app/utils/helpers.py` (중요도: 🟡 Medium)

**목적**: 범용 헬퍼 함수

```python
def generate_uuid() -> str:
    """UUID v4 생성"""

def get_current_timestamp() -> datetime:
    """현재 UTC 시간"""

def mask_email(email: str) -> str:
    """user@...com 형식으로 마스킹"""

def mask_credit_card(card_number: str) -> str:
    """****-****-****-1234 형식"""

def format_error_response(error_code: str, message: str, details: dict = None):
    """일관된 에러 응답 형식"""
```

**의존성**: None
**테스트 포인트**: 포맷팅 정확성

---

#### 1️⃣1️⃣ `app/utils/validators.py`

**목적**: 입력값 검증 함수

```python
def validate_email_format(email: str) -> bool:
    """이메일 형식 검증 (RFC 5322)"""

def validate_password_strength(password: str) -> tuple[bool, str]:
    """비밀번호 요구사항 검증
    - 최소 8자
    - 대문자, 소문자, 숫자, 특수문자 포함
    """

def validate_credit_amount(amount: int) -> bool:
    """크레딧 금액 검증
    - 양수
    - 센트 단위 (최소 100센트 = $1.00)
    """

def validate_url(url: str) -> bool:
    """URL 형식 검증"""
```

**의존성**: None
**보안 포인트**: 비밀번호 요구사항

---

#### 1️⃣2️⃣ `app/utils/converters.py`

**목적**: 데이터 타입 변환

```python
def cents_to_dollars(cents: int) -> float:
    """100 → 1.00"""

def dollars_to_cents(dollars: float) -> int:
    """1.00 → 100 (부동소수점 오류 방지)"""

def serialize_date(dt: datetime) -> str:
    """ISO 8601 형식: 2025-12-07T10:30:00Z"""

def parse_duration(duration_str: str) -> timedelta:
    """'5m', '2h' → timedelta"""
```

**의존성**: None
**테스트 포인트**: 반올림 오류, 타임존

---

#### 1️⃣3️⃣ `app/utils/constants.py`

**목적**: 프로젝트 전역 상수

```python
# 크레딧 관련
MINIMUM_CREDIT_AMOUNT = 100  # 1달러
MAXIMUM_CREDIT_PURCHASE = 1_000_000  # 10,000달러
CREDIT_EXPIRY_DAYS = 365

# 비디오 생성
VIDEO_RETENTION_DAYS = 30
VIDEO_EXPIRY_NOTICE_DAYS = 7
MAX_VIDEO_TITLE_LENGTH = 200
MAX_VIDEO_DESCRIPTION_LENGTH = 2000

# 외부 API
EXTERNAL_API_TIMEOUT_SECONDS = 300  # 5분
EXTERNAL_API_RETRY_MAX = 3
EXTERNAL_API_RETRY_DELAY = 2  # 초

# 레이트 제한
RATE_LIMIT_PER_MINUTE = 100
RATE_LIMIT_PER_HOUR = 5000
RATE_LIMIT_PER_DAY = 100_000

# JWT
ACCESS_TOKEN_EXPIRE_MINUTES = 15
REFRESH_TOKEN_EXPIRE_DAYS = 7

# 동시 세션
MAX_CONCURRENT_SESSIONS_PER_USER = 3

# 환불 정책
REFUND_WINDOW_DAYS = 30
REFUND_FEE_PERCENTAGE = 0.07  # 7% (7일 이후)
```

**의존성**: None
**검증 포인트**: 전체 프로젝트와 일관성

---

#### 1️⃣4️⃣ `app/schemas/__init__.py`

**목적**: Pydantic 스키마 모듈 export

```python
from .auth import (
    LoginRequest,
    LoginResponse,
    RefreshTokenRequest,
    RefreshTokenResponse,
    RegisterRequest,
    RegisterResponse
)
from .user import UserResponse, UserUpdate
from .credit import CreditResponse, CreditTransferRequest
from .video import VideoCreateRequest, VideoResponse
from .payment import PaymentCreateRequest, PaymentResponse
from .common import (
    PaginationParams,
    PaginatedResponse,
    ErrorResponse
)
```

---

#### 1️⃣5️⃣ `app/models/__init__.py`

**목적**: SQLAlchemy 모델 모듈 export

```python
from .user import User
from .credit import Credit, CreditTransaction
from .video import Video, VideoJob
from .payment import Payment, Refund
from .system import AuditLog, SystemLog
from .api_model import ApiModel
from .user_role import UserRole
from ..core.database import Base

__all__ = [
    "Base",
    "User",
    "Credit",
    "CreditTransaction",
    "Video",
    "VideoJob",
    "Payment",
    "Refund",
    "AuditLog",
    "SystemLog",
    "ApiModel",
    "UserRole"
]
```

---

### Phase 6-2: Core Models (9개 파일) - 높은 우선순위

#### 16️⃣ `app/models/user.py`

**목적**: 사용자 정보 모델

**주요 필드**:
```python
class User(Base):
    __tablename__ = "users"

    # 기본
    id: UUID
    email: str (UNIQUE, INDEXED)
    hashed_password: str
    username: str

    # 상태
    status: UserStatus (ENUM: ACTIVE, SUSPENDED, DELETED)
    is_admin: bool (기본값: False)

    # 프로필
    full_name: Optional[str]
    avatar_url: Optional[str]
    bio: Optional[str]

    # 메타데이터
    created_at: datetime
    updated_at: datetime
    last_login_at: Optional[datetime]
    email_verified_at: Optional[datetime]

    # 관계
    credits: Relationship to Credit
    videos: Relationship to Video
    transactions: Relationship to CreditTransaction
    payments: Relationship to Payment

    # 인덱스
    Index on email, status, created_at
```

**의존성**: None
**보안 포인트**: 비밀번호 해싱 확인, status 필드

---

#### 17️⃣ `app/models/credit.py`

**목적**: 크레딧 관리 모델

**주요 모델**:
```python
class Credit(Base):
    __tablename__ = "credits"

    id: UUID
    user_id: UUID (FK → users)
    balance: int (센트 단위)
    reserved: int (예약된 크레딧, 진행 중인 거래용)
    total_earned: int
    total_spent: int

    # 낙관적 잠금
    version: int

    # 메타
    created_at: datetime
    updated_at: datetime

    # 관계
    user: Relationship to User
    transactions: Relationship to CreditTransaction

class CreditTransaction(Base):
    __tablename__ = "credit_transactions"

    id: UUID
    user_id: UUID (FK → users)
    credit_id: UUID (FK → credits)

    # 거래 정보
    type: TransactionType (PURCHASE, USAGE, REFUND, RESTORATION)
    amount: int (항상 양수, 부호는 type으로 결정)
    reason: str

    # 상태
    status: TransactionStatus (PENDING, CONFIRMED, FAILED, CANCELLED)

    # 참조
    related_entity_type: Optional[str] ('video', 'refund', 'restoration')
    related_entity_id: Optional[UUID]

    # 메타
    created_at: datetime
    updated_at: datetime
```

**의존성**: User
**동시성 포인트**: Version control, Reserved credits, SERIALIZABLE isolation

---

#### 18️⃣ `app/models/video.py`

**목적**: 비디오 생성 관련 모델

```python
class Video(Base):
    __tablename__ = "videos"

    id: UUID
    user_id: UUID (FK → users)

    # 메타
    title: str
    description: Optional[str]
    prompt: str
    model: str ('veo' or 'sora')

    # 상태
    status: VideoStatus (PENDING, PROCESSING, COMPLETED, FAILED)

    # 파일
    file_path: Optional[str] (local or S3 URL)
    file_size: Optional[int] (바이트)
    duration_seconds: Optional[float]

    # 비용
    credit_cost: int (미리 결정, 모델별)

    # 타임스탬프
    created_at: datetime
    expires_at: datetime (30일 후)
    expiry_notice_sent_at: Optional[datetime] (7일 전)
    deleted_at: Optional[datetime] (soft delete)

    # 관계
    user: Relationship to User
    job: Relationship to VideoJob

    # 인덱스
    Index on user_id, created_at
    Index on status, expires_at

class VideoJob(Base):
    __tablename__ = "video_jobs"

    id: UUID
    video_id: UUID (FK → videos)
    user_id: UUID (FK → users)

    # 외부 API 추적
    provider_job_id: str
    provider: str ('veo' or 'sora')

    # 폴링 상태
    status: JobStatus (QUEUED, PROCESSING, SUCCESS, FAILED)
    last_polled_at: datetime
    poll_count: int

    # 재시도
    retry_count: int
    next_retry_at: Optional[datetime]

    # 에러
    error_message: Optional[str]
    error_code: Optional[str]

    # 타임스탬프
    created_at: datetime
    updated_at: datetime

    # 관계
    video: Relationship to Video
```

**의존성**: User
**검증 포인트**: 만료 날짜, 파일 경로 관리

---

#### 19️⃣ `app/models/payment.py`

**목적**: 결제 및 환불 모델

```python
class Payment(Base):
    __tablename__ = "payments"

    id: UUID
    user_id: UUID (FK → users)

    # 결제 정보
    amount: int (센트)
    currency: str ('USD')
    status: PaymentStatus (PENDING, COMPLETED, FAILED, REFUNDED)

    # Stripe 연동
    stripe_payment_intent_id: str (UNIQUE)
    stripe_charge_id: Optional[str]

    # 메타
    created_at: datetime
    updated_at: datetime
    completed_at: Optional[datetime]

    # 관계
    user: Relationship to User
    credit_transaction: Relationship to CreditTransaction
    refunds: Relationship to Refund

class Refund(Base):
    __tablename__ = "refunds"

    id: UUID
    payment_id: UUID (FK → payments)
    user_id: UUID (FK → users)

    # 환불 정보
    amount: int (센트)
    reason: str
    status: RefundStatus (PENDING, APPROVED, COMPLETED, REJECTED)

    # 정책
    fee_applied: bool
    fee_amount: int (7% 또는 0)
    net_refund_amount: int (amount - fee_amount)

    # Stripe
    stripe_refund_id: Optional[str]

    # 타임스탬프
    requested_at: datetime
    approved_at: Optional[datetime]
    completed_at: Optional[datetime]

    # 관계
    payment: Relationship to Payment
    user: Relationship to User
    transaction: Relationship to CreditTransaction
```

**의존성**: User, CreditTransaction
**비즈니스 로직**: 환불 정책(30일, 7% 수수료)

---

#### 2️⃣0️⃣ `app/models/api_model.py`

**목적**: 지원되는 비디오 생성 모델 정보

```python
class ApiModel(Base):
    __tablename__ = "api_models"

    id: UUID

    # 모델 정보
    name: str (UNIQUE) ('veo', 'sora')
    provider: str ('google', 'openai')
    version: str ('1.0', '2.0')

    # 비용
    credit_cost_per_request: int

    # 가용성
    is_available: bool
    is_beta: bool

    # 메타
    created_at: datetime
    updated_at: datetime
    deprecated_at: Optional[datetime]
```

**의존성**: None
**데이터**: 초기 데이터 생성 필요

---

#### 2️⃣1️⃣ `app/models/user_role.py`

**목적**: 사용자 권한 관리

```python
class UserRole(Base):
    __tablename__ = "user_roles"

    id: UUID
    user_id: UUID (FK → users, UNIQUE with role)

    # 역할
    role: str ('USER', 'ADMIN')

    # 권한
    permissions: JSON (선택적, ADMIN 역할에만)
    # {
    #   "can_view_all_users": true,
    #   "can_suspend_users": true,
    #   "can_refund": true,
    #   "can_view_logs": true
    # }

    # 메타
    assigned_at: datetime
    assigned_by: UUID (FK → users)
```

**의존성**: User
**권한 설계**: 최소 권한 원칙

---

#### 2️⃣2️⃣ `app/models/audit_log.py`

**목적**: 감사 로그

```python
class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: UUID

    # 액션
    action: str ('USER_LOGIN', 'PAYMENT_COMPLETED', 'REFUND_REQUESTED')
    entity_type: str ('user', 'payment', 'video')
    entity_id: UUID

    # 주체
    actor_id: Optional[UUID] (관리자 또는 NULL)
    actor_type: str ('USER', 'ADMIN', 'SYSTEM')

    # 변경 사항
    changes: JSON
    # {
    #   "before": {"status": "ACTIVE"},
    #   "after": {"status": "SUSPENDED"}
    # }

    # 결과
    status: str ('SUCCESS', 'FAILURE')
    error_message: Optional[str]

    # 메타
    created_at: datetime
    client_ip: Optional[str]
    user_agent: Optional[str]

    # 인덱스
    Index on entity_type, created_at
    Index on actor_id, created_at
```

**의존성**: None
**보안**: 모든 중요 작업 기록

---

#### 2️⃣3️⃣ `app/models/system_log.py`

**목적**: 시스템 로그

```python
class SystemLog(Base):
    __tablename__ = "system_logs"

    id: UUID

    # 로그
    level: str ('INFO', 'WARNING', 'ERROR', 'CRITICAL')
    component: str ('auth', 'video', 'payment', 'external_api')
    message: str

    # 구조화된 데이터
    data: JSON

    # 에러
    error_type: Optional[str]
    error_traceback: Optional[str]

    # 메타
    created_at: datetime

    # 인덱스
    Index on level, created_at
    Index on component, created_at
```

**의존성**: None
**보존 정책**: 30일 후 자동 삭제

---

#### 2️⃣4️⃣ `app/models/__init__.py` (재정의)

**수정 후**:
```python
from .user import User
from .credit import Credit, CreditTransaction
from .video import Video, VideoJob
from .payment import Payment, Refund
from .api_model import ApiModel
from .user_role import UserRole
from .audit_log import AuditLog
from .system_log import SystemLog
from ..core.database import Base

__all__ = [
    "Base",
    "User",
    "Credit",
    "CreditTransaction",
    "Video",
    "VideoJob",
    "Payment",
    "Refund",
    "ApiModel",
    "UserRole",
    "AuditLog",
    "SystemLog"
]
```

---

### Phase 6-3: Pydantic Schemas (12개 파일) - 중간 우선순위

#### 2️⃣5️⃣ `app/schemas/common.py`

**목적**: 공통 스키마

```python
from pydantic import BaseModel, Field
from typing import Optional, List, Generic, TypeVar
from uuid import UUID
from datetime import datetime

# 응답 래퍼
class SuccessResponse(BaseModel):
    success: bool = True
    data: dict = {}
    timestamp: datetime

class ErrorResponse(BaseModel):
    success: bool = False
    error: str
    message: str
    status_code: int
    timestamp: datetime

# 페이지네이션
class PaginationParams(BaseModel):
    page: int = Field(1, ge=1)
    per_page: int = Field(20, ge=1, le=100)

T = TypeVar('T')

class PaginatedResponse(BaseModel, Generic[T]):
    items: List[T]
    total: int
    page: int
    per_page: int
    total_pages: int

# 타임스탬프 믹스인
class TimestampMixin(BaseModel):
    created_at: datetime
    updated_at: datetime

    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }
```

**의존성**: None
**테스트**: 응답 형식 일관성

---

#### 2️⃣6️⃣ `app/schemas/auth.py`

**목적**: 인증 관련 스키마

```python
from pydantic import BaseModel, EmailStr, Field
from typing import Optional
from datetime import datetime

class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=8)

class LoginResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int  # 초 단위
    user: dict

class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=8)
    username: str = Field(..., min_length=3, max_length=50)
    full_name: Optional[str]

class RegisterResponse(BaseModel):
    user_id: str
    email: str
    username: str
    message: str = "Registration successful"

class RefreshTokenRequest(BaseModel):
    refresh_token: str

class RefreshTokenResponse(BaseModel):
    access_token: str
    expires_in: int
    token_type: str = "bearer"

class LogoutRequest(BaseModel):
    pass

class LogoutResponse(BaseModel):
    message: str = "Logout successful"
```

**의존성**: common.py
**보안**: Email 검증, 비밀번호 길이

---

#### 2️⃣7️⃣ `app/schemas/user.py`

```python
class UserResponse(BaseModel):
    id: str
    email: str
    username: str
    full_name: Optional[str]
    avatar_url: Optional[str]
    status: str
    created_at: datetime
    last_login_at: Optional[datetime]

class UserUpdate(BaseModel):
    full_name: Optional[str] = None
    avatar_url: Optional[str] = None
    bio: Optional[str] = None

class AdminUserResponse(UserResponse):
    is_admin: bool
    email_verified_at: Optional[datetime]

class AdminUserSuspend(BaseModel):
    reason: str = Field(..., min_length=10)

class AdminUserRestore(BaseModel):
    reason: str = Field(..., min_length=10)
```

**의존성**: common.py
**권한**: UserResponse는 기본, AdminUserResponse는 ADMIN만

---

#### 2️⃣8️⃣ `app/schemas/credit.py`

```python
class CreditResponse(BaseModel):
    id: str
    user_id: str
    balance: int
    reserved: int
    total_earned: int
    total_spent: int
    updated_at: datetime

class CreditTransactionResponse(BaseModel):
    id: str
    user_id: str
    type: str  # PURCHASE, USAGE, REFUND, RESTORATION
    amount: int
    reason: str
    status: str  # PENDING, CONFIRMED, FAILED
    created_at: datetime

class CreditTransactionHistoryResponse(BaseModel):
    transactions: List[CreditTransactionResponse]
    total: int

class CreditRestorationRequest(BaseModel):
    """크레딧 복구 요청"""
    transaction_id: str = Field(..., description="실패한 거래 ID")
    reason: str = Field(..., min_length=10)

class CreditRestorationResponse(BaseModel):
    success: bool
    restored_amount: int
    message: str
```

**의존성**: common.py
**비즈니스 로직**: 복구 요청, 트랜잭션 추적

---

#### 2️⃣9️⃣ `app/schemas/video.py`

```python
class VideoCreateRequest(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    description: Optional[str] = Field(None, max_length=2000)
    prompt: str = Field(..., min_length=10, max_length=1000)
    model: str = Field(..., pattern="^(veo|sora)$")

class VideoResponse(BaseModel):
    id: str
    user_id: str
    title: str
    description: Optional[str]
    status: str  # PENDING, PROCESSING, COMPLETED, FAILED
    model: str
    file_url: Optional[str]
    duration_seconds: Optional[float]
    credit_cost: int
    created_at: datetime
    expires_at: datetime

class VideoListResponse(BaseModel):
    videos: List[VideoResponse]
    total: int

class VideoDetailResponse(VideoResponse):
    prompt: str
    file_size: Optional[int]
    error_message: Optional[str]

class VideoJobResponse(BaseModel):
    id: str
    video_id: str
    provider_job_id: str
    status: str
    last_polled_at: datetime
    poll_count: int
    error_message: Optional[str]
```

**의존성**: common.py
**검증**: 제목, 설명, 프롬프트 길이

---

#### 3️⃣0️⃣ `app/schemas/payment.py`

```python
class PaymentCreateRequest(BaseModel):
    amount: int = Field(..., ge=100, le=1_000_000)
    currency: str = "USD"

class PaymentResponse(BaseModel):
    id: str
    user_id: str
    amount: int
    status: str
    stripe_payment_intent_id: str
    created_at: datetime
    completed_at: Optional[datetime]

class RefundRequest(BaseModel):
    payment_id: str
    reason: str = Field(..., min_length=10)

class RefundResponse(BaseModel):
    id: str
    payment_id: str
    user_id: str
    amount: int
    status: str
    fee_applied: bool
    fee_amount: int
    net_refund_amount: int
    requested_at: datetime
    approved_at: Optional[datetime]

class RefundApprovalRequest(BaseModel):
    refund_id: str
    approve: bool
    reason: Optional[str]  # 거절 사유
```

**의존성**: common.py
**금액 검증**: 최소/최대 금액

---

#### 3️⃣1️⃣ `app/schemas/admin.py`

```python
class AdminStatisticsResponse(BaseModel):
    total_users: int
    active_users: int
    suspended_users: int
    total_revenue: int  # 센트
    total_videos_generated: int
    failed_videos: int

class AdminUserListResponse(BaseModel):
    users: List[AdminUserResponse]
    total: int

class AdminPaymentListResponse(BaseModel):
    payments: List[PaymentResponse]
    total: int
    total_revenue: int

class AdminRefundListResponse(BaseModel):
    refunds: List[RefundResponse]
    total: int
    total_refunded: int

class AdminAuditLogResponse(BaseModel):
    id: str
    action: str
    entity_type: str
    entity_id: str
    actor_id: Optional[str]
    actor_type: str
    status: str
    created_at: datetime
```

**의존성**: user.py, payment.py, common.py
**권한**: ADMIN만 접근

---

#### 3️⃣2️⃣ `app/schemas/__init__.py` (재정의)

```python
from .common import (
    SuccessResponse,
    ErrorResponse,
    PaginationParams,
    PaginatedResponse,
    TimestampMixin
)
from .auth import (
    LoginRequest,
    LoginResponse,
    RegisterRequest,
    RegisterResponse,
    RefreshTokenRequest,
    RefreshTokenResponse,
    LogoutRequest,
    LogoutResponse
)
from .user import (
    UserResponse,
    UserUpdate,
    AdminUserResponse,
    AdminUserSuspend,
    AdminUserRestore
)
from .credit import (
    CreditResponse,
    CreditTransactionResponse,
    CreditTransactionHistoryResponse,
    CreditRestorationRequest,
    CreditRestorationResponse
)
from .video import (
    VideoCreateRequest,
    VideoResponse,
    VideoListResponse,
    VideoDetailResponse,
    VideoJobResponse
)
from .payment import (
    PaymentCreateRequest,
    PaymentResponse,
    RefundRequest,
    RefundResponse,
    RefundApprovalRequest
)
from .admin import (
    AdminStatisticsResponse,
    AdminUserListResponse,
    AdminPaymentListResponse,
    AdminRefundListResponse,
    AdminAuditLogResponse
)

__all__ = [
    # Common
    "SuccessResponse",
    "ErrorResponse",
    "PaginationParams",
    "PaginatedResponse",
    "TimestampMixin",
    # Auth
    "LoginRequest",
    "LoginResponse",
    "RegisterRequest",
    "RegisterResponse",
    "RefreshTokenRequest",
    "RefreshTokenResponse",
    "LogoutRequest",
    "LogoutResponse",
    # User
    "UserResponse",
    "UserUpdate",
    "AdminUserResponse",
    "AdminUserSuspend",
    "AdminUserRestore",
    # Credit
    "CreditResponse",
    "CreditTransactionResponse",
    "CreditTransactionHistoryResponse",
    "CreditRestorationRequest",
    "CreditRestorationResponse",
    # Video
    "VideoCreateRequest",
    "VideoResponse",
    "VideoListResponse",
    "VideoDetailResponse",
    "VideoJobResponse",
    # Payment
    "PaymentCreateRequest",
    "PaymentResponse",
    "RefundRequest",
    "RefundResponse",
    "RefundApprovalRequest",
    # Admin
    "AdminStatisticsResponse",
    "AdminUserListResponse",
    "AdminPaymentListResponse",
    "AdminRefundListResponse",
    "AdminAuditLogResponse"
]
```

---

### Phase 6-4: Service Layer (15개 파일) - 구현 핵심

#### 3️⃣3️⃣ `app/services/__init__.py`

```python
from .auth_service import AuthService
from .user_service import UserService
from .credit_service import CreditService
from .video_service import VideoService
from .payment_service import PaymentService
from .admin_service import AdminService

__all__ = [
    "AuthService",
    "UserService",
    "CreditService",
    "VideoService",
    "PaymentService",
    "AdminService"
]
```

---

#### 3️⃣4️⃣ `app/services/auth_service.py` (중요도: 🔴 Critical)

**목적**: 인증 비즈니스 로직

**주요 메서드**:
```python
class AuthService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def register(self, email: str, password: str, username: str, full_name: Optional[str]) -> User:
        """신규 사용자 등록
        - 이메일 중복 확인
        - 비밀번호 해싱
        - 크레딧 초기화 (0)
        - 초기 활성 상태 ('ACTIVE')
        """

    async def login(self, email: str, password: str) -> tuple[str, str]:
        """로그인
        - 사용자 존재 확인
        - 비밀번호 검증
        - 상태 확인 (활성 여부)
        - Access Token + Refresh Token 생성
        - last_login_at 업데이트
        """

    async def refresh_access_token(self, refresh_token: str) -> str:
        """토큰 갱신
        - Refresh Token 검증
        - 토큰 로테이션 (새 Refresh Token 발급)
        - Redis에 이전 토큰 블랙리스트
        """

    async def logout(self, user_id: UUID, token: str) -> None:
        """로그아웃
        - 토큰을 Redis 블랙리스트에 추가
        - TTL: Access Token 만료 시간까지
        """

    async def verify_email(self, user_id: UUID, token: str) -> None:
        """이메일 인증 (선택)"""

    async def reset_password(self, email: str) -> str:
        """비밀번호 재설정
        - 임시 토큰 생성
        - 이메일 발송
        """
```

**의존성**: security.py, User 모델, Redis
**보안 검증**:
- 비밀번호 해싱 (bcrypt)
- 토큰 만료 시간 (15분, 7일)
- 계정 상태 확인

---

#### 3️⃣5️⃣ `app/services/user_service.py`

```python
class UserService:
    async def get_user(self, user_id: UUID) -> User:
        """사용자 조회"""

    async def update_user(self, user_id: UUID, update_data: UserUpdate) -> User:
        """사용자 정보 수정
        - 최소 변경만 수행
        """

    async def get_user_profile(self, user_id: UUID) -> dict:
        """사용자 프로필 (크레딧, 통계 포함)"""

    async def suspend_user(self, user_id: UUID, reason: str) -> None:
        """사용자 정지 (ADMIN)"""

    async def restore_user(self, user_id: UUID, reason: str) -> None:
        """사용자 복구 (ADMIN)"""

    async def list_users(self, page: int, per_page: int) -> tuple[List[User], int]:
        """사용자 목록 (ADMIN, 페이지네이션)"""
```

**의존성**: User 모델, AuditLog
**감사**: 모든 상태 변경 로깅

---

#### 3️⃣6️⃣ `app/services/credit_service.py` (중요도: 🔴 Critical)

**목적**: 크레딧 관리 비즈니스 로직

```python
class CreditService:
    async def get_credit_balance(self, user_id: UUID) -> Credit:
        """크레딧 잔액 조회"""

    async def reserve_credits(self, user_id: UUID, amount: int) -> CreditTransaction:
        """크레딧 예약
        - 잔액 확인 (balance >= amount + reserved)
        - reserved 금액 증가
        - RESERVE 트랜잭션 생성
        - 낙관적 잠금(version) 사용
        """

    async def confirm_credits(self, transaction_id: UUID) -> None:
        """크레딧 확정 (사용)
        - 예약된 금액을 실제 차감
        - 트랜잭션 상태: PENDING → CONFIRMED
        - USAGE 트랜잭션 생성
        """

    async def restore_credits(self, transaction_id: UUID, reason: str) -> None:
        """크레딧 복구
        - 예약된 금액 반환
        - RESTORATION 트랜잭션 생성
        - 실패한 거래의 크레딧 복구
        """

    async def add_credits(self, user_id: UUID, amount: int, reason: str) -> Credit:
        """크레딧 충전
        - 결제 완료 후 호출
        - PURCHASE 트랜잭션 생성
        """

    async def transfer_credits(self, from_user: UUID, to_user: UUID, amount: int) -> None:
        """크레딧 이전 (관리자용, 선택)"""

    async def get_transaction_history(
        self,
        user_id: UUID,
        page: int,
        per_page: int
    ) -> tuple[List[CreditTransaction], int]:
        """거래 내역 조회 (페이지네이션)"""
```

**의존성**: Credit 모델, CreditTransaction 모델, OptimisticLocking
**동시성**:
- 낙관적 잠금 (version 필드)
- SERIALIZABLE isolation for credit transactions
- SELECT...FOR UPDATE for critical sections

**Two-Phase Commit**:
```
1. RESERVE: 크레딧 차감 예약
2. API Call: 외부 API 호출
3. CONFIRM or RELEASE: 결과에 따라 확정 또는 복구
```

---

#### 3️⃣7️⃣ `app/services/video_service.py`

```python
class VideoService:
    async def create_video(
        self,
        user_id: UUID,
        title: str,
        description: Optional[str],
        prompt: str,
        model: str
    ) -> Video:
        """비디오 생성 요청
        1. 크레딧 확인 (reserve_credits 호출)
        2. Video 객체 생성 (상태: PENDING)
        3. 외부 API에 요청 (CeleryTask 또는 직접)
        4. VideoJob 객체 생성
        """

    async def get_video(self, video_id: UUID, user_id: UUID) -> Video:
        """비디오 조회 (자신 또는 ADMIN)"""

    async def list_videos(self, user_id: UUID, page: int, per_page: int):
        """사용자의 비디오 목록"""

    async def poll_video_status(self, video_id: UUID) -> Video:
        """외부 API에서 비디오 상태 폴링
        - JobStatus 확인
        - 완료 시 파일 URL 저장, 크레딧 확정
        - 실패 시 크레딧 복구
        """

    async def delete_video(self, video_id: UUID, user_id: UUID) -> None:
        """비디오 삭제 (soft delete)"""

    async def cleanup_expired_videos(self) -> int:
        """만료된 비디오 정리 (Celery Task)
        - 30일 지난 비디오 삭제
        - 파일 시스템에서도 제거
        """

    async def notify_video_expiry(self) -> int:
        """비디오 만료 알림 (Celery Task, 7일 전)"""
```

**의존성**: Video, VideoJob 모델, CreditService, ExternalAPIs
**비동기 작업**: Celery로 폴링 및 정리

---

#### 3️⃣8️⃣ `app/services/payment_service.py` (중요도: 🔴 Critical)

```python
class PaymentService:
    async def create_payment_intent(self, user_id: UUID, amount: int) -> dict:
        """Stripe PaymentIntent 생성
        - Stripe API 호출
        - Payment 객체 생성 (상태: PENDING)
        """

    async def confirm_payment(self, payment_id: UUID, stripe_charge_id: str) -> None:
        """결제 확정
        1. Payment 상태: PENDING → COMPLETED
        2. CreditService.add_credits() 호출
        3. 크레딧 트랜잭션 링크
        """

    async def handle_stripe_webhook(self, event: dict) -> None:
        """Stripe 웹훅 처리
        - payment_intent.succeeded
        - payment_intent.payment_failed
        """

    async def request_refund(self, payment_id: UUID, reason: str) -> Refund:
        """환불 요청
        - 30일 내 결제 확인
        - Refund 객체 생성 (상태: PENDING)
        - 관리자 승인 대기
        """

    async def approve_refund(self, refund_id: UUID) -> None:
        """환불 승인 (ADMIN)
        1. 환불 정책 확인 (수수료 7%)
        2. Stripe 환불 API 호출
        3. CreditService.add_credits() 호출
        """

    async def reject_refund(self, refund_id: UUID, reason: str) -> None:
        """환불 거절 (ADMIN)"""

    async def list_payments(self, user_id: Optional[UUID], page: int, per_page: int):
        """결제 내역 조회"""

    async def list_refunds(self, page: int, per_page: int):
        """환불 목록 (ADMIN)"""
```

**의존성**: Payment, Refund 모델, CreditService, Stripe API
**보안**:
- 결제 금액 검증
- 환불 정책 (30일 기한, 7% 수수료)
- 환불 상태 추적

---

#### 3️⃣9️⃣ `app/services/admin_service.py`

```python
class AdminService:
    async def get_statistics(self) -> dict:
        """전체 통계
        - 총 사용자 수, 활성 사용자
        - 총 수익, 실패한 비디오
        - 일일/주간/월간 추이
        """

    async def get_audit_logs(
        self,
        action: Optional[str],
        entity_type: Optional[str],
        page: int,
        per_page: int
    ) -> tuple[List[AuditLog], int]:
        """감사 로그 조회"""

    async def get_system_logs(
        self,
        level: Optional[str],
        component: Optional[str],
        page: int,
        per_page: int
    ):
        """시스템 로그 조회"""

    async def export_data(self, entity_type: str, start_date: date, end_date: date) -> bytes:
        """데이터 내보내기 (CSV)
        - 사용자, 거래, 결제 등
        """
```

**의존성**: AuditLog, SystemLog 모델
**권한**: ADMIN만

---

#### 4️⃣0️⃣ `app/services/base_service.py` (선택)

**목적**: 서비스 기본 클래스

```python
class BaseService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def log_audit(
        self,
        action: str,
        entity_type: str,
        entity_id: UUID,
        actor_id: Optional[UUID],
        changes: dict
    ) -> None:
        """감사 로그 기록"""

    async def log_system(
        self,
        level: str,
        component: str,
        message: str,
        data: Optional[dict]
    ) -> None:
        """시스템 로그 기록"""
```

---

### Phase 6-5: API Routers (6개 파일) - API 계층

#### 4️⃣1️⃣ `app/api/__init__.py`

```python
from fastapi import APIRouter
from .v1.auth import router as auth_router
from .v1.users import router as user_router
from .v1.videos import router as video_router
from .v1.credits import router as credit_router
from .v1.payments import router as payment_router
from .v1.admin import router as admin_router

api_router = APIRouter(prefix="/v1")
api_router.include_router(auth_router, prefix="/auth", tags=["auth"])
api_router.include_router(user_router, prefix="/users", tags=["users"])
api_router.include_router(video_router, prefix="/videos", tags=["videos"])
api_router.include_router(credit_router, prefix="/credits", tags=["credits"])
api_router.include_router(payment_router, prefix="/payments", tags=["payments"])
api_router.include_router(admin_router, prefix="/admin", tags=["admin"])
```

---

#### 4️⃣2️⃣ `app/api/v1/auth.py` (중요도: 🔴 Critical)

**엔드포인트**:
```python
router = APIRouter()

@router.post("/register")
async def register(
    request: RegisterRequest,
    db: AsyncSession = Depends(get_db)
) -> RegisterResponse:
    """신규 사용자 등록"""

@router.post("/login")
async def login(
    request: LoginRequest,
    db: AsyncSession = Depends(get_db)
) -> LoginResponse:
    """로그인"""

@router.post("/refresh")
async def refresh_token(
    request: RefreshTokenRequest,
    db: AsyncSession = Depends(get_db)
) -> RefreshTokenResponse:
    """토큰 갱신"""

@router.post("/logout")
async def logout(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> LogoutResponse:
    """로그아웃"""

@router.post("/verify-email")  # 선택
async def verify_email(token: str):
    """이메일 인증"""
```

**의존성**: AuthService
**테스트 포인트**: 토큰 발급, 검증, 갱신

---

#### 4️⃣3️⃣ `app/api/v1/users.py`

```python
@router.get("/me")
async def get_profile(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> dict:
    """현재 사용자 프로필"""

@router.put("/me")
async def update_profile(
    request: UserUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> UserResponse:
    """프로필 수정"""

@router.get("/")  # ADMIN
async def list_users(
    page: int = Query(1),
    per_page: int = Query(20),
    current_admin: User = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db)
) -> dict:
    """사용자 목록"""

@router.post("/{user_id}/suspend")  # ADMIN
async def suspend_user(
    user_id: UUID,
    request: AdminUserSuspend,
    current_admin: User = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db)
) -> None:
    """사용자 정지"""

@router.post("/{user_id}/restore")  # ADMIN
async def restore_user(
    user_id: UUID,
    request: AdminUserRestore,
    current_admin: User = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db)
) -> None:
    """사용자 복구"""
```

---

#### 4️⃣4️⃣ `app/api/v1/videos.py`

```python
@router.post("/")
async def create_video(
    request: VideoCreateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> VideoResponse:
    """비디오 생성 요청"""

@router.get("/{video_id}")
async def get_video(
    video_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> VideoDetailResponse:
    """비디오 상세 조회"""

@router.get("/")
async def list_videos(
    page: int = Query(1),
    per_page: int = Query(20),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> dict:
    """사용자의 비디오 목록"""

@router.delete("/{video_id}")
async def delete_video(
    video_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> None:
    """비디오 삭제"""
```

---

#### 4️⃣5️⃣ `app/api/v1/credits.py`

```python
@router.get("/balance")
async def get_balance(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> CreditResponse:
    """크레딧 잔액"""

@router.get("/history")
async def get_history(
    page: int = Query(1),
    per_page: int = Query(20),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> dict:
    """거래 내역"""

@router.post("/restore")
async def request_restoration(
    request: CreditRestorationRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> CreditRestorationResponse:
    """크레딧 복구 요청"""
```

---

#### 4️⃣6️⃣ `app/api/v1/payments.py`

```python
@router.post("/")
async def create_payment(
    request: PaymentCreateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> dict:
    """결제 의도 생성 (Stripe ClientSecret)"""

@router.get("/history")
async def get_payment_history(
    page: int = Query(1),
    per_page: int = Query(20),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> dict:
    """결제 내역"""

@router.post("/refund")
async def request_refund(
    request: RefundRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> RefundResponse:
    """환불 요청"""

@router.post("/webhook/stripe")
async def stripe_webhook(
    request: Request,
    db: AsyncSession = Depends(get_db)
) -> dict:
    """Stripe 웹훅"""

@router.post("/refund/{refund_id}/approve")  # ADMIN
async def approve_refund(
    refund_id: UUID,
    current_admin: User = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db)
) -> None:
    """환불 승인"""

@router.post("/refund/{refund_id}/reject")  # ADMIN
async def reject_refund(
    refund_id: UUID,
    current_admin: User = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db)
) -> None:
    """환불 거절"""
```

---

#### 4️⃣7️⃣ `app/api/v1/admin.py`

```python
@router.get("/statistics")
async def get_statistics(
    current_admin: User = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db)
) -> dict:
    """전체 통계"""

@router.get("/audit-logs")
async def get_audit_logs(
    action: Optional[str] = None,
    entity_type: Optional[str] = None,
    page: int = Query(1),
    per_page: int = Query(50),
    current_admin: User = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db)
) -> dict:
    """감사 로그"""

@router.get("/system-logs")
async def get_system_logs(
    level: Optional[str] = None,
    component: Optional[str] = None,
    page: int = Query(1),
    per_page: int = Query(50),
    current_admin: User = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db)
) -> dict:
    """시스템 로그"""

@router.get("/payments")  # 페이지네이션
async def list_payments(
    page: int = Query(1),
    per_page: int = Query(50),
    current_admin: User = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db)
) -> dict:
    """모든 결제"""

@router.get("/refunds")  # 페이지네이션
async def list_refunds(
    page: int = Query(1),
    per_page: int = Query(50),
    current_admin: User = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db)
) -> dict:
    """모든 환불"""

@router.post("/export")  # 데이터 내보내기
async def export_data(
    entity_type: str,
    start_date: date,
    end_date: date,
    current_admin: User = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db)
) -> StreamingResponse:
    """CSV 다운로드"""
```

---

### Phase 6-6: External API Integration (5개 파일)

#### 4️⃣8️⃣ `app/integrations/__init__.py`

```python
from .base import BaseVideoProvider
from .veo import VeoProvider
from .sora import SoraProvider
from .stripe import StripeProvider
from .factory import get_video_provider

__all__ = [
    "BaseVideoProvider",
    "VeoProvider",
    "SoraProvider",
    "StripeProvider",
    "get_video_provider"
]
```

---

#### 4️⃣9️⃣ `app/integrations/base.py`

```python
from abc import ABC, abstractmethod

class BaseVideoProvider(ABC):
    """비디오 생성 API 기본 클래스"""

    @abstractmethod
    async def generate_video(
        self,
        prompt: str,
        title: str,
        **kwargs
    ) -> dict:
        """비디오 생성 요청
        return {
            "job_id": "job123",
            "status": "queued",
            "created_at": datetime
        }
        """

    @abstractmethod
    async def poll_status(self, job_id: str) -> dict:
        """상태 폴링
        return {
            "job_id": "job123",
            "status": "completed",  # queued, processing, completed, failed
            "file_url": "https://...",  # completed 시에만
            "error": "..."  # failed 시에만
        }
        """

    @abstractmethod
    async def cancel_job(self, job_id: str) -> None:
        """작업 취소"""
```

---

#### 5️⃣0️⃣ `app/integrations/veo.py`

```python
class VeoProvider(BaseVideoProvider):
    """Google Veo API 통합"""

    def __init__(self, api_key: str):
        self.api_key = api_key
        self.base_url = "https://veo.api.google.com"
        self.timeout = 30

    async def generate_video(self, prompt: str, title: str, **kwargs) -> dict:
        """
        1. HTTP 요청 (POST /videos)
        2. 재시도 로직 (exponential backoff)
        3. 타임아웃 처리 (30초)
        4. 응답 파싱 및 반환
        """

    async def poll_status(self, job_id: str) -> dict:
        """
        1. HTTP 요청 (GET /videos/{job_id})
        2. 상태 변환 (Google → 표준)
        3. 응답 반환
        """

    async def cancel_job(self, job_id: str) -> None:
        """작업 취소"""
```

**재시도 로직**:
```
Max 3회 재시도
Exponential backoff: 2초, 4초, 8초
최대 총 시간: 30초
```

---

#### 5️⃣1️⃣ `app/integrations/sora.py`

```python
class SoraProvider(BaseVideoProvider):
    """OpenAI Sora API 통합"""

    def __init__(self, api_key: str):
        self.api_key = api_key
        self.base_url = "https://api.openai.com/v1"
        self.timeout = 30

    async def generate_video(self, prompt: str, title: str, **kwargs) -> dict:
        """Sora API 호출"""

    async def poll_status(self, job_id: str) -> dict:
        """상태 폴링"""

    async def cancel_job(self, job_id: str) -> None:
        """작업 취소"""
```

---

#### 5️⃣2️⃣ `app/integrations/stripe.py`

```python
class StripeProvider:
    """Stripe 결제 연동"""

    def __init__(self, api_key: str):
        self.api_key = api_key
        # stripe.api_key = api_key

    async def create_payment_intent(self, amount: int, user_id: UUID) -> str:
        """결제 의도 생성
        return client_secret
        """

    async def confirm_payment(self, payment_intent_id: str) -> dict:
        """결제 확인"""

    async def create_refund(self, charge_id: str, amount: Optional[int]) -> str:
        """환불 생성"""

    def verify_webhook_signature(self, payload: bytes, signature: str) -> bool:
        """웹훅 서명 검증"""
```

---

#### 5️⃣3️⃣ `app/integrations/factory.py`

```python
def get_video_provider(model_name: str) -> BaseVideoProvider:
    """모델명으로 제공자 선택

    Args:
        model_name: 'veo' 또는 'sora'

    Returns:
        VeoProvider 또는 SoraProvider

    Raises:
        ValueError: 지원되지 않는 모델
    """
    if model_name == "veo":
        return VeoProvider(api_key=settings.VEO_API_KEY)
    elif model_name == "sora":
        return SoraProvider(api_key=settings.SORA_API_KEY)
    else:
        raise ValueError(f"Unsupported model: {model_name}")
```

---

## 🔧 나머지 구현 세부 사항

### Phase 6-7: Database & Alembic (4개 파일)

#### 5️⃣4️⃣ `migrations/env.py` (Alembic)

**목적**: 데이터베이스 마이그레이션 설정

#### 5️⃣5️⃣ `migrations/versions/001_initial.py`

**목적**: 초기 스키마 생성

---

### Phase 6-8: Docker & Deployment (3개 파일)

#### 5️⃣6️⃣ `Dockerfile`

```dockerfile
FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

#### 5️⃣7️⃣ `docker-compose.yml`

```yaml
version: '3.8'
services:
  api:
    build: .
    ports:
      - "8000:8000"
    depends_on:
      - db
      - redis
    environment:
      - DATABASE_URL=postgresql+asyncpg://user:password@db:5432/veo_db
      - REDIS_URL=redis://redis:6379

  db:
    image: postgres:14
    environment:
      - POSTGRES_USER=user
      - POSTGRES_PASSWORD=password
      - POSTGRES_DB=veo_db
    volumes:
      - postgres_data:/var/lib/postgresql/data

  redis:
    image: redis:7

volumes:
  postgres_data:
```

#### 5️⃣8️⃣ `Makefile`

```makefile
.PHONY: help install test run migrate

help:
	@echo "Available commands:"
	@echo "  make install  - Install dependencies"
	@echo "  make test     - Run tests"
	@echo "  make run      - Run development server"
	@echo "  make migrate  - Run database migrations"

install:
	pip install -r requirements.txt

test:
	pytest --cov=app --cov-report=html

run:
	uvicorn app.main:app --reload

migrate:
	alembic upgrade head
```

---

### Phase 6-9: Celery Tasks (3개 파일)

#### 5️⃣9️⃣ `app/celery_app.py`

```python
from celery import Celery
from app.core.config import settings

celery_app = Celery(
    "veo_server",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND
)

celery_app.conf.update(
    task_serializer='json',
    accept_content=['json'],
    result_serializer='json',
    timezone='UTC'
)
```

#### 6️⃣0️⃣ `app/tasks/video_tasks.py`

```python
from app.celery_app import celery_app
from app.services.video_service import VideoService

@celery_app.task
async def poll_video_completion(video_id: str):
    """외부 API에서 비디오 상태 폴링
    - 5초마다 처음 5분
    - 10초마다 5분 이후
    - 최대 5분 대기
    """

@celery_app.task
async def cleanup_expired_videos():
    """만료된 비디오 정리 (Cron: 매일 자정)"""

@celery_app.task
async def notify_video_expiry():
    """만료 7일 전 사용자 알림"""
```

#### 6️⃣1️⃣ `app/tasks/__init__.py`

---

## 📊 구현 체크리스트

| Phase | 파일 그룹 | 파일 수 | 상태 | 우선순위 |
|-------|----------|--------|------|---------|
| 6-1 | Critical Infrastructure | 15 | ⏳ 준비중 | 🔴 P0 |
| 6-2 | Core Models | 9 | ⏳ 준비중 | 🔴 P1 |
| 6-3 | Schemas | 12 | ⏳ 준비중 | 🟠 P2 |
| 6-4 | Services | 6 | ⏳ 준비중 | 🔴 P1 |
| 6-5 | API Routers | 6 | ⏳ 준비중 | 🟠 P2 |
| 6-6 | Integrations | 5 | ⏳ 준비중 | 🔴 P1 |
| 6-7 | Database | 4 | ⏳ 준비중 | 🟠 P2 |
| 6-8 | Docker | 3 | ⏳ 준비중 | 🟡 P3 |
| 6-9 | Celery | 3 | ⏳ 준비중 | 🟠 P2 |
| 6-10 | Tests | 13 | ✅ 준비됨 | 🔴 P1 |
| | **합계** | **71** | | |

---

## 🔒 보안 검증 체크리스트

### JWT 보안
- [ ] Access Token: 15분 TTL
- [ ] Refresh Token: 7일 TTL
- [ ] HS256 알고리즘
- [ ] Token 로테이션 (refresh 시)
- [ ] Redis 블랙리스트 (logout 시)

### 비밀번호
- [ ] Bcrypt 해싱 (rounds: 12)
- [ ] 비밀번호 요구사항: 최소 8자, 대/소 숫자 특수문자

### 데이터베이스
- [ ] SQL Injection 방지 (ORM 사용)
- [ ] ACID 트랜잭션
- [ ] 낙관적 잠금 (크레딧)
- [ ] 암호화 필요한 필드: 결제 정보

### API
- [ ] CORS 설정
- [ ] Rate Limiting
- [ ] Input Validation (Pydantic)
- [ ] OWASP Top 10 준수

### 외부 API
- [ ] 타임아웃 설정 (30초)
- [ ] 재시도 로직
- [ ] API 키 환경변수 관리

---

## 📝 테스트 연동 가이드

### test-coverage에 전달할 정보

**각 서비스별 테스트 케이스**:
1. `AuthService`: 등록, 로그인, 토큰 갱신, 로그아웃
2. `CreditService`: 예약, 확정, 복구, 동시성
3. `VideoService`: 생성, 폴링, 정리, 만료 알림
4. `PaymentService`: 결제, 환불, 웹훅

**테스트 순서**:
1. 기초 파일 (config, database, security)
2. 모델 (SQLAlchemy ORM)
3. 서비스 (비즈니스 로직)
4. API 라우터 (HTTP 엔드포인트)

---

## 🛡️ security-guardian에 전달할 정보

**SAST 분석 대상**:
1. JWT 구현 (security.py)
2. 비밀번호 해싱 (AuthService)
3. 데이터베이스 쿼리 (SQLAlchemy)
4. 외부 API 호출 (integrations)
5. 에러 응답 (예외처리)

---

## 📌 핵심 구현 원칙

### 1. 단순함 (Simplicity)
- 명확한 함수명, 변수명
- 500줄 이하 파일 제한
- 주석은 "왜"를 설명

### 2. 안전성 (Security-First)
- OWASP Top 10 준수
- 모든 입력값 검증
- 민감 데이터 로깅 금지

### 3. 성능 (Performance)
- 데이터베이스 쿼리 최적화
- N+1 문제 방지
- 외부 API 호출 비동기

### 4. 테스트 가능성 (Testability)
- 의존성 주입
- Mock 객체 지원
- 단위 테스트 우선

### 5. 모니터링 (Observability)
- 구조화된 로깅 (JSON)
- 감사 로그
- 성능 메트릭

---

## 🚀 다음 단계

1. **Phase 6-1 구현**: Critical Infrastructure (15개 파일)
   - modular-builder가 이 단계부터 시작
   - 의존성: 기초 6개 파일 완료

2. **병렬 진행**:
   - test-coverage: Phase 6-1 완료 후 테스트 작성
   - security-guardian: Phase 6-1~2 완료 후 코드 검증

3. **완료 기준**:
   - 71개 파일 모두 구현
   - 95+ 테스트 케이스 통과
   - SAST 이슈 0건

---

**문서 완료**: 2025-12-07
**대상 에이전트**: modular-builder (Phase 6-1부터), test-coverage, security-guardian
**예상 작업 시간**: 3-4주 (토큰 예산 고려)
