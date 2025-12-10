# VEO Server 프로젝트 마스터 로드맵 & 구현 가이드

> **For Claude:** 이 문서는 프로젝트 전체 맥락을 제공합니다. 구현 단계별로는 `subagent-driven-development` 스킬을 사용하세요.

**작성일**: 2025-12-10
**프로젝트**: VEO Server - Video Generation API Platform
**현재 완성도**: 35% (6/14 Phase 완료)
**다음 단계**: Phase 7 (Models 구현) 시작

---

## 📊 Executive Summary

### 프로젝트 현황
VEO Server는 Google Veo, OpenAI Sora 등 비디오 생성 AI를 통합하는 엔터프라이즈급 RESTful API 플랫폼입니다.

| 항목 | 수치 | 상태 |
|------|------|------|
| **구현 코드** | 2,076줄 | ✅ Core + Utils 완료 |
| **테스트** | 96개 케이스, 2,432줄 | ✅ Phase 1-2 완료, 100% PASS |
| **문서** | 33개, 32,000줄 | ✅ 완료 |
| **완료 Phase** | 6/14 (35%) | ✅ Phase 0-6-2 |
| **예상 완료** | 2개월 | 📅 현재 속도 기준 |

### 핵심 통계
- **Core 모듈**: 1,103줄 (100% 완료)
- **Utils 모듈**: 809줄 (100% 완료)
- **Models**: 0줄 (0%, Phase 7에서 ~800줄)
- **Schemas**: 0줄 (0%, Phase 8에서 ~600줄)
- **Services**: 0줄 (0%, Phase 9에서 ~1,400줄)
- **API Routes**: 0줄 (0%, Phase 10에서 ~900줄)

---

## 🗺️ Part 1: 프로젝트 전체 맵

### 1.1 디렉토리 구조 (최종 상태)

```
veo_server/
├── app/                                  # 메인 애플리케이션
│   ├── core/                            # ✅ 완료 (1,103줄)
│   │   ├── __init__.py
│   │   ├── config.py            (137줄) - 환경 설정
│   │   ├── database.py          (90줄)  - SQLAlchemy AsyncIO
│   │   ├── security.py          (238줄) - JWT + bcrypt
│   │   ├── dependencies.py      (168줄) - FastAPI 의존성 주입
│   │   ├── exceptions.py        (267줄) - 26개 커스텀 예외
│   │   ├── logging.py           (93줄)  - 구조화된 로깅
│   │   └── error_handler.py     (110줄) - 글로벌 에러 처리
│   │
│   ├── models/                          # ⏳ Phase 7 (예정: ~800줄)
│   │   ├── __init__.py
│   │   ├── user.py              (~150줄) - User, UserProfile, UserRole
│   │   ├── credit.py            (~120줄) - Credit, CreditTransaction
│   │   ├── video.py             (~180줄) - Video, Template, Generation, Rendering
│   │   ├── payment.py           (~150줄) - Payment, Invoice, Subscription
│   │   └── system.py            (~200줄) - AuditLog, AdminAction, Config, etc.
│   │
│   ├── schemas/                         # ⏳ Phase 8 (예정: ~600줄)
│   │   ├── __init__.py
│   │   ├── auth.py              (~100줄) - 인증 요청/응답
│   │   ├── user.py              (~80줄)  - 사용자 요청/응답
│   │   ├── credit.py            (~70줄)  - 크레딧 요청/응답
│   │   ├── video.py             (~100줄) - 비디오 요청/응답
│   │   ├── payment.py           (~80줄)  - 결제 요청/응답
│   │   ├── admin.py             (~70줄)  - 관리자 요청/응답
│   │   └── common.py            (~100줄) - 공용 스키마 (Pagination, Error, etc.)
│   │
│   ├── services/                        # ⏳ Phase 9 (예정: ~1,400줄)
│   │   ├── __init__.py
│   │   ├── auth_service.py      (~250줄) - 인증/인가 로직
│   │   ├── credit_service.py    (~200줄) - 크레딧 관리 로직
│   │   ├── payment_service.py   (~250줄) - 결제 처리 로직
│   │   ├── video_service.py     (~400줄) - 비디오 생성 로직
│   │   └── admin_service.py     (~300줄) - 관리 기능 로직
│   │
│   ├── api/                             # ⏳ Phase 10 (예정: ~900줄)
│   │   ├── __init__.py
│   │   └── v1/
│   │       ├── __init__.py
│   │       ├── auth.py          (~100줄) - POST /login, /refresh, /logout
│   │       ├── users.py         (~150줄) - GET/POST/PUT/DELETE /users
│   │       ├── credits.py       (~120줄) - GET /balance, POST /purchase
│   │       ├── videos.py        (~200줄) - GET/POST/PUT/DELETE /videos
│   │       ├── payments.py      (~150줄) - GET/POST /payments, /webhook
│   │       └── admin.py         (~180줄) - GET /users, /stats, /config
│   │
│   ├── integrations/                    # ⏳ Phase 11 (예정: ~600줄)
│   │   ├── __init__.py
│   │   ├── google_veo.py       (~150줄) - Google Veo API 클라이언트
│   │   ├── openai_sora.py      (~150줄) - OpenAI Sora API 클라이언트
│   │   └── stripe_client.py    (~150줄) - Stripe 결제 클라이언트
│   │
│   ├── utils/                          # ✅ 완료 (809줄)
│   │   ├── __init__.py          (77줄)
│   │   ├── constants.py         (124줄) - 60개 상수 정의
│   │   ├── validators.py        (169줄) - 6개 검증 함수
│   │   ├── converters.py        (259줄) - 8개 타입 변환 함수
│   │   └── helpers.py           (257줄) - 12개 헬퍼 함수
│   │
│   └── main.py                         # ⏳ Phase 10.5 (예정: ~200줄)
│       # FastAPI 앱 초기화, 라우터 등록, CORS, 미들웨어 설정
│
├── tests/                               # ✅ 2,432줄 (96개 케이스)
│   ├── conftest.py              (450줄) - pytest 설정 + Mock + Fixture
│   ├── unit/                           # 단위 테스트
│   │   └── test_auth_service.py
│   ├── integration/                    # 통합 테스트
│   │   ├── test_auth_flow.py
│   │   ├── test_auth_integration.py
│   │   ├── test_error_handling.py
│   │   └── test_utils_integration.py
│   ├── e2e/                            # E2E 테스트 (Phase 13)
│   │   ├── test_auth_flow_e2e.py
│   │   ├── test_video_generation_e2e.py
│   │   └── test_payment_flow_e2e.py
│   └── [모듈별 단위 테스트들...]
│
├── docs/                               # ✅ 33개, 32,000줄
│   ├── reports/
│   │   ├── PROJECT_DEVELOPMENT_STATUS_ANALYSIS_REPORT.md (최신)
│   │   └── README_ANALYSIS_REPORTS.md
│   ├── plans/
│   │   ├── MASTER_IMPLEMENTATION_ROADMAP.md
│   │   └── PROJECT_MASTER_ROADMAP_AND_IMPLEMENTATION_GUIDE.md (이 파일)
│   └── migrations/
│       └── [DB 마이그레이션 SQL]
│
├── .claude/                           # Claude Code 설정
│   ├── skills/                        # 27개 스킬 설치
│   └── commands/
│
├── pyproject.toml                     # Python 설정
├── pytest.ini                        # pytest 설정
├── requirements.txt                  # 28개 의존성
├── .env.example                      # 환경 변수 템플릿
├── .env.test                         # 테스트 환경
└── CLAUDE.md                         # 개발 규칙
```

### 1.2 시스템 아키텍처

```
┌─────────────────────────────────────────────────────────────┐
│                    FastAPI Application                      │
│                      (main.py)                              │
├─────────────────────────────────────────────────────────────┤
│                    API Layer (v1)                           │
│  [Auth] [Users] [Credits] [Videos] [Payments] [Admin]       │
├─────────────────────────────────────────────────────────────┤
│                  Business Logic Layer                        │
│  [AuthService] [CreditService] [VideoService]              │
│  [PaymentService] [AdminService]                           │
├─────────────────────────────────────────────────────────────┤
│              Data Validation & Serialization                │
│              [Pydantic Schemas]                            │
├─────────────────────────────────────────────────────────────┤
│                  Data Layer (ORM)                           │
│    [SQLAlchemy Models] + [PostgreSQL Database]             │
├─────────────────────────────────────────────────────────────┤
│              Core Infrastructure                            │
│  [Config] [Database] [Security] [Logging] [Exceptions]     │
│  [Dependencies] [ErrorHandler]                             │
├─────────────────────────────────────────────────────────────┤
│              Utilities & Helpers                            │
│  [Constants] [Validators] [Converters] [Helpers]           │
├─────────────────────────────────────────────────────────────┤
│          External Integrations                             │
│  [Google Veo] [OpenAI Sora] [Stripe] [Redis/Cache]        │
└─────────────────────────────────────────────────────────────┘
```

---

## 📋 Part 2: 현재 개발된 내용 (✅ Complete)

### 2.1 Core 모듈 (1,103줄, 100% 완료)

#### exceptions.py (267줄)
- 26개 커스텀 예외 클래스 정의
- 기본 예외: `VeoException`
- HTTP 예외: `BadRequestException`, `UnauthorizedException`, etc.
- 비즈니스 예외: `InsufficientCreditException`, `PaymentFailedException`, etc.

#### security.py (238줄)
- JWT 토큰 생성/검증 (`create_access_token`, `decode_access_token`)
- 비밀번호 해싱/검증 (`hash_password`, `verify_password`)
- Refresh token 지원
- HS256 알고리즘, 15분 만료 설정

#### config.py (137줄)
- Pydantic 기반 환경 설정
- 18개 주요 설정 항목
- DATABASE_URL, REDIS_URL 자동 구성

#### database.py (90줄)
- SQLAlchemy AsyncIO 엔진 초기화
- 비동기 세션 팩토리 생성
- get_db() 의존성 함수

#### dependencies.py (168줄)
- `get_current_user()` - 인증된 사용자 조회
- `get_current_admin()` - 관리자 권한 확인
- FastAPI Depends 기반 의존성 주입

#### logging.py (93줄)
- structlog 기반 구조화된 JSON 로깅
- 로그 레벨 설정 (DEBUG, INFO, WARNING, ERROR)

#### error_handler.py (110줄)
- 글로벌 예외 처리 미들웨어
- VeoException, HTTPException, RequestValidationError 핸들링
- 일관된 에러 응답 포맷

### 2.2 Utils 모듈 (809줄, 100% 완료)

#### constants.py (124줄)
- 60개 전역 상수
- `USER_ROLES` (USER, ADMIN, MODERATOR)
- `VIDEO_MODELS` (GOOGLE_VEO, OPENAI_SORA)
- `VIDEO_RESOLUTIONS`, `VIDEO_DURATIONS`, `PAYMENT_STATUS` 등

#### validators.py (169줄)
- `validate_email()` - 이메일 형식 검증
- `validate_password()` - 비밀번호 강도 검증
- `validate_credit_amount()`, `validate_video_duration()`, 등

#### converters.py (259줄)
- `to_uuid()`, `to_int()`, `to_float()`, `to_bool()`
- `to_datetime()`, `to_date()`
- `datetime_to_timestamp()`, `timestamp_to_datetime()`

#### helpers.py (257줄)
- `generate_uuid()`, `generate_transaction_id()`
- `hash_value()` (SHA256)
- `deep_merge_dicts()`, `chunk_list()`, `get_nested_value()`
- `retry_on_exception()`, `timer_decorator()`

### 2.3 테스트 (96개 케이스, 2,432줄)

#### conftest.py (450줄)
- pytest 설정 (asyncio, TestClient, event loop)
- Mock 객체 (Google Veo, OpenAI, Stripe, Email)
- Fixture (테스트 사용자, 테스트 DB)

#### Phase 1: 기본 테스트 (52개 케이스)
- Core 모듈 초기화 테스트
- JWT/bcrypt 테스트
- 예외 클래스 테스트
- 의존성 주입 테스트

#### Phase 6-2: 고급 테스트 (44개 케이스)
- Utils 모듈 상세 테스트
- 통합 테스트 (인증, 에러 처리)

**상태**: 100% PASS, 코드 커버리지 55.90%

### 2.4 문서 (33개, 32,000줄)

| 카테고리 | 파일 수 | 내용 |
|---------|--------|------|
| 설계 문서 | 11개 | 아키텍처, DB, API, 보안 설계 |
| 구현 문서 | 7개 | 구현 가이드, 테스트 명세 |
| 계획 문서 | 5개 | 로드맵, Phase별 계획 |
| 보고서 | 4개 | 완료 보고서, 현황 분석 |
| 기타 | 6개 | 테스트 가이드, 아카이브 |

---

## 🚀 Part 3: 향후 개발 내용 (14개 Phase, 2개월 예상)

### 3.1 전체 Phase 일정

```
✅ Phase 0:   아키텍처 설계 (완료)
✅ Phase 1:   Core 인프라 구현 (완료)
✅ Phase 2:   Utils 레이어 구현 (완료)
✅ Phase 3:   데이터베이스 설계 (완료)
✅ Phase 4:   테스트 인프라 구축 (완료)
✅ Phase 5:   기본 테스트 작성 (완료)
✅ Phase 6-1: 기본 테스트 실행 (완료)
✅ Phase 6-2: 고급 테스트 실행 (완료)

⏳ Phase 7:   Models 구현 (예상 5-7일)
⏳ Phase 8:   Schemas 구현 (예상 5-7일)
⏳ Phase 9:   Services 구현 (예상 10-12일)
⏳ Phase 10:  API Routes 구현 (예상 5-7일)
⏳ Phase 11:  외부 API 통합 (예상 3-5일)
📋 Phase 12:  통합 테스트 (예상 3-5일)
📋 Phase 13:  E2E 테스트 (예상 2-3일)
📋 Phase 14:  배포 준비 (예상 1-2일)

예상 완료: 2개월 (약 37-51일)
```

### 3.2 향후 개발 규모 추정

| Phase | 작업 | 라인 수 | 테스트 | 난이도 | 소요 시간 |
|-------|------|--------|--------|--------|----------|
| **7** | Models (20개) | ~800 | 20개 | ⭐⭐ | 5-7일 |
| **8** | Schemas (30개) | ~600 | 15개 | ⭐⭐ | 5-7일 |
| **9** | Services (5개) | ~1,400 | 25개 | ⭐⭐⭐ | 10-12일 |
| **10** | API Routes (30+) | ~900 | 20개 | ⭐⭐⭐ | 5-7일 |
| **10.5** | main.py | ~200 | 5개 | ⭐ | 1일 |
| **11** | 외부 API 통합 | ~600 | 15개 | ⭐⭐⭐ | 3-5일 |
| **12** | 통합 테스트 | ~500 | 30개 | ⭐⭐ | 3-5일 |
| **13** | E2E 테스트 | ~300 | 12개 | ⭐⭐ | 2-3일 |
| **14** | 배포 준비 | ~300 | 0개 | ⭐ | 1-2일 |
| **합계** | | ~5,700 | 142개 | | 37-51일 |

**총 구현 코드**: 2,076 + 5,700 = **7,776줄**
**총 테스트 코드**: 2,432 + 500 = **2,932줄**
**총 라인 수**: **10,708줄**

---

## 📝 Part 4: Phase 7 상세 구현 계획 (Models)

> **다음 단계에서 `subagent-driven-development` 스킬로 순차 실행**

### Phase 7 개요

**목표**: SQLAlchemy ORM 모델 20개 구현
**예상 기간**: 5-7일
**예상 라인**: ~800줄
**테스트**: 20개 케이스
**난이도**: ⭐⭐ (중간)

### 7.1 구현 모델 목록

#### Group A: 사용자 관리 (5개 모델)
1. **User** - 사용자 계정
   - 필드: id (UUID), email, password_hash, created_at, updated_at, is_active
   - 관계: UserProfile (1:1), UserRole (1:M), Credit (1:1)

2. **UserProfile** - 사용자 프로필
   - 필드: id, user_id, name, phone, avatar_url, company
   - 관계: User (M:1)

3. **Role** - 역할 정의
   - 필드: id, name (USER, ADMIN, MODERATOR), permissions (JSON)
   - 관계: UserRole (1:M)

4. **UserRole** - 사용자 역할 (다대다)
   - 필드: user_id, role_id, assigned_at
   - 관계: User, Role

5. **AuditLog** - 감사 로그
   - 필드: id, user_id, action, resource_type, resource_id, changes (JSON), timestamp

#### Group B: 크레딧 관리 (2개 모델)
6. **Credit** - 사용자 크레딧 잔액
   - 필드: id, user_id, available_credits, reserved_credits, total_spent
   - 관계: User (M:1), CreditTransaction (1:M)

7. **CreditTransaction** - 크레딧 거래 기록
   - 필드: id, credit_id, amount, type (PURCHASE, USAGE, REFUND), reference_id, timestamp

#### Group C: 비디오 관리 (4개 모델)
8. **VideoTemplate** - 비디오 템플릿
   - 필드: id, name, description, thumbnail_url, is_public
   - 관계: Video (1:M)

9. **Video** - 생성된 비디오
   - 필드: id, user_id, template_id, title, prompt, duration, resolution, model
   - 관계: User, Template, VideoGeneration (1:1), VideoRendering (1:M)

10. **VideoGeneration** - 비디오 생성 작업
    - 필드: id, video_id, status (PENDING, PROCESSING, SUCCESS, FAILED)
    - 관계: Video (1:1)

11. **VideoRendering** - 렌더링 상태
    - 필드: id, video_id, format, status, progress, output_url

#### Group D: 결제 관리 (4개 모델)
12. **PaymentMethod** - 결제 수단
    - 필드: id, user_id, provider (STRIPE), provider_id, is_default, created_at

13. **Payment** - 결제 기록
    - 필드: id, user_id, amount, currency (USD), status (PENDING, COMPLETED, FAILED, REFUNDED)
    - 관계: User, PaymentMethod, Invoice (1:1)

14. **Invoice** - 송장
    - 필드: id, payment_id, invoice_number, total_amount, tax, created_at

15. **Subscription** - 구독 정보
    - 필드: id, user_id, plan_type (FREE, PRO, ENTERPRISE), status, current_period_end

#### Group E: 시스템 관리 (5개 모델)
16. **AdminAction** - 관리자 작업
    - 필드: id, admin_id, action_type, target_resource, target_id, reason

17. **APIKey** - API 키 관리
    - 필드: id, user_id, key_hash, name, is_active, last_used_at, created_at

18. **WebhookEvent** - 웹훅 이벤트
    - 필드: id, event_type, payload (JSON), status (PENDING, SENT, FAILED), retries

19. **SystemConfig** - 시스템 설정
    - 필드: id, key (unique), value (JSON), description, updated_at

20. **FeatureFlag** - 기능 플래그
    - 필드: id, name (unique), enabled, description, created_at

### 7.2 구현 순서 (5단계)

#### Step 1: 기본 모델 작성 (사용자 모듈)
- User, UserProfile, Role, UserRole 모델 작성
- 기본 필드, 관계 정의
- 테스트 작성
- 예상: 1-2일

#### Step 2: 심화 모델 작성 (크레딧 + 비디오)
- Credit, CreditTransaction, Video, VideoTemplate, VideoGeneration 모델
- 예상: 2일

#### Step 3: 결제 모델 작성
- PaymentMethod, Payment, Invoice, Subscription 모델
- 예상: 1-2일

#### Step 4: 시스템 모델 작성
- AdminAction, APIKey, WebhookEvent, SystemConfig, FeatureFlag
- AuditLog, VideoRendering
- 예상: 1-2일

#### Step 5: 데이터베이스 마이그레이션
- Alembic을 사용한 마이그레이션 스크립트 생성
- 로컬 데이터베이스에서 마이그레이션 테스트
- 예상: 1일

### 7.3 각 Model 상세 구현 예시

#### User Model (약 60줄)

**파일**: `app/models/user.py`

```python
from datetime import datetime
from sqlalchemy import Column, String, Boolean, DateTime, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
import uuid

from app.core.database import Base


class User(Base):
    """사용자 계정 모델"""
    __tablename__ = "users"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email = Column(String(255), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)

    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at = Column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)
    is_active = Column(Boolean, nullable=False, default=True)

    # 관계
    profile = relationship("UserProfile", uselist=False, back_populates="user", cascade="all, delete-orphan")
    roles = relationship("UserRole", back_populates="user", cascade="all, delete-orphan")
    credits = relationship("Credit", uselist=False, back_populates="user", cascade="all, delete-orphan")
    videos = relationship("Video", back_populates="user", cascade="all, delete-orphan")
    payments = relationship("Payment", back_populates="user", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<User(id={self.id}, email={self.email})>"
```

#### Video Model (약 80줄)

**파일**: `app/models/video.py`

```python
from datetime import datetime
from sqlalchemy import Column, String, Text, Integer, ForeignKey, DateTime, Enum
from sqlalchemy.dialects.postgresql import UUID, JSON
from sqlalchemy.orm import relationship
import uuid
import enum

from app.core.database import Base
from app.utils.constants import VIDEO_MODELS, VIDEO_RESOLUTIONS, VIDEO_DURATIONS


class VideoStatus(str, enum.Enum):
    """비디오 상태 열거형"""
    DRAFT = "draft"
    QUEUED = "queued"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class Video(Base):
    """생성된 비디오 모델"""
    __tablename__ = "videos"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    template_id = Column(UUID(as_uuid=True), ForeignKey("video_templates.id"), nullable=True)

    title = Column(String(255), nullable=False)
    prompt = Column(Text, nullable=False)

    duration = Column(Integer, nullable=False)  # 초 단위
    resolution = Column(String(50), nullable=False)  # "1080p", "720p", etc.
    model = Column(String(50), nullable=False)  # "GOOGLE_VEO", "OPENAI_SORA"

    status = Column(Enum(VideoStatus), nullable=False, default=VideoStatus.DRAFT)
    metadata = Column(JSON, nullable=True)

    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at = Column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)

    # 관계
    user = relationship("User", back_populates="videos")
    template = relationship("VideoTemplate", back_populates="videos")
    generation = relationship("VideoGeneration", uselist=False, back_populates="video", cascade="all, delete-orphan")
    renderings = relationship("VideoRendering", back_populates="video", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Video(id={self.id}, title={self.title}, status={self.status})>"
```

#### Payment Model (약 70줄)

```python
from datetime import datetime
from sqlalchemy import Column, String, Float, Integer, ForeignKey, DateTime, Enum
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
import uuid
import enum

from app.core.database import Base


class PaymentStatus(str, enum.Enum):
    """결제 상태"""
    PENDING = "pending"
    COMPLETED = "completed"
    FAILED = "failed"
    REFUNDED = "refunded"


class Payment(Base):
    """결제 기록 모델"""
    __tablename__ = "payments"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    payment_method_id = Column(UUID(as_uuid=True), ForeignKey("payment_methods.id"), nullable=True)

    amount = Column(Float, nullable=False)  # 금액
    currency = Column(String(3), nullable=False, default="USD")
    status = Column(Enum(PaymentStatus), nullable=False, default=PaymentStatus.PENDING)

    stripe_payment_intent_id = Column(String(255), unique=True, nullable=True)

    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at = Column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)

    # 관계
    user = relationship("User", back_populates="payments")
    payment_method = relationship("PaymentMethod", back_populates="payments")
    invoice = relationship("Invoice", uselist=False, back_populates="payment", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Payment(id={self.id}, user_id={self.user_id}, amount={self.amount})>"
```

### 7.4 테스트 예시

**파일**: `tests/test_models_user.py`

```python
import pytest
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.user import User
from app.core.security import hash_password


@pytest.mark.asyncio
async def test_user_creation(db_session: AsyncSession):
    """사용자 생성 테스트"""
    user = User(
        email="test@example.com",
        password_hash=hash_password("SecurePassword123!"),
        is_active=True
    )

    db_session.add(user)
    await db_session.commit()

    # 생성된 사용자 확인
    assert user.id is not None
    assert user.email == "test@example.com"
    assert user.created_at is not None
    assert isinstance(user.created_at, datetime)


@pytest.mark.asyncio
async def test_user_uniqueness(db_session: AsyncSession):
    """사용자 이메일 유니크 제약 테스트"""
    user1 = User(
        email="duplicate@example.com",
        password_hash=hash_password("Pass123!")
    )
    user2 = User(
        email="duplicate@example.com",  # 중복 이메일
        password_hash=hash_password("Pass456!")
    )

    db_session.add(user1)
    await db_session.commit()

    db_session.add(user2)
    with pytest.raises(Exception):  # IntegrityError 발생
        await db_session.commit()


@pytest.mark.asyncio
async def test_user_relationship(db_session: AsyncSession):
    """사용자 - 프로필 관계 테스트"""
    from app.models.user import UserProfile

    user = User(
        email="with_profile@example.com",
        password_hash=hash_password("Pass123!")
    )
    profile = UserProfile(
        name="John Doe",
        phone="01012345678"
    )

    user.profile = profile
    db_session.add(user)
    await db_session.commit()

    # 관계 확인
    assert user.profile is not None
    assert user.profile.name == "John Doe"
```

### 7.5 DB 마이그레이션 (Alembic)

**명령어**:
```bash
# 마이그레이션 스크립트 생성 (자동)
alembic revision --autogenerate -m "Add user models"

# 마이그레이션 적용
alembic upgrade head

# 마이그레이션 상태 확인
alembic current
```

**생성될 마이그레이션 파일**: `alembic/versions/20251210_add_user_models.py`

---

## 📊 Part 5: 전체 구현 로드맵 (Phase 8-14)

### Phase 8: Schemas 구현 (5-7일)

**목표**: Pydantic 요청/응답 스키마 30개
**라인**: ~600줄
**테스트**: 15개

**주요 스키마**:
- `AuthRequest` / `AuthResponse`
- `UserCreate` / `UserUpdate` / `UserResponse`
- `CreditPurchaseRequest` / `CreditResponse`
- `VideoGenerationRequest` / `VideoResponse`
- `PaymentRequest` / `PaymentResponse`
- `PaginationRequest` / `PaginationResponse`
- `ErrorResponse`

**예시 파일**: `app/schemas/auth.py`

```python
from pydantic import BaseModel, EmailStr, Field
from typing import Optional
from datetime import datetime


class LoginRequest(BaseModel):
    """로그인 요청"""
    email: EmailStr = Field(..., description="사용자 이메일")
    password: str = Field(..., min_length=8, description="비밀번호")

    class Config:
        schema_extra = {
            "example": {
                "email": "user@example.com",
                "password": "SecurePassword123!"
            }
        }


class LoginResponse(BaseModel):
    """로그인 응답"""
    access_token: str = Field(..., description="액세스 토큰")
    refresh_token: str = Field(..., description="리프레시 토큰")
    token_type: str = Field(default="bearer", description="토큰 타입")
    expires_in: int = Field(default=900, description="만료 시간 (초)")

    class Config:
        schema_extra = {
            "example": {
                "access_token": "eyJ0eXAiOiJKV1QiLCJhbGc...",
                "refresh_token": "eyJ0eXAiOiJKV1QiLCJhbGc...",
                "token_type": "bearer",
                "expires_in": 900
            }
        }
```

---

### Phase 9: Services 구현 (10-12일)

**목표**: 비즈니스 로직 서비스 5개
**라인**: ~1,400줄
**테스트**: 25개

**5개 서비스**:
1. **AuthService** (~250줄): 로그인, 로그아웃, 토큰 갱신
2. **CreditService** (~200줄): 크레딧 구매, 사용, 조회
3. **PaymentService** (~250줄): 결제 처리, 환불, Stripe 통합
4. **VideoService** (~400줄): 비디오 생성, 조회, 삭제, 상태 추적
5. **AdminService** (~300줄): 사용자 관리, 통계, 시스템 설정

**예시**: `app/services/auth_service.py`

```python
from typing import Optional, Dict, Any
from datetime import timedelta
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models.user import User
from app.schemas.auth import LoginRequest, LoginResponse
from app.core.security import verify_password, create_access_token
from app.core.exceptions import UnauthorizedException


class AuthService:
    """인증 서비스"""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def login(self, request: LoginRequest) -> LoginResponse:
        """사용자 로그인"""
        # 사용자 조회
        stmt = select(User).where(User.email == request.email)
        result = await self.db.execute(stmt)
        user = result.scalar_one_or_none()

        # 사용자 확인
        if not user or not verify_password(request.password, user.password_hash):
            raise UnauthorizedException("Invalid email or password")

        # 액세스 토큰 생성
        access_token = await create_access_token(
            data={"sub": user.email, "role": "user"}
        )

        # 리프레시 토큰 생성
        refresh_token = await create_access_token(
            data={"sub": user.email, "type": "refresh"},
            expires_delta=timedelta(days=7)
        )

        return LoginResponse(
            access_token=access_token,
            refresh_token=refresh_token
        )
```

---

### Phase 10: API Routes 구현 (5-7일)

**목표**: 6개 라우터, 30+ 엔드포인트
**라인**: ~900줄
**테스트**: 20개

**6개 라우터**:
1. **auth.py**: `/login`, `/refresh`, `/logout` (3개)
2. **users.py**: `/users`, `/users/{id}` CRUD (5개)
3. **credits.py**: `/credits/balance`, `/credits/purchase`, `/credits/transactions` (3개)
4. **videos.py**: `/videos` CRUD + `/videos/{id}/generate` (6개)
5. **payments.py**: `/payments` CRUD + `/payments/{id}/status` + `/webhook` (5개)
6. **admin.py**: `/admin/users`, `/admin/stats`, `/admin/config` (3개)

**예시**: `app/api/v1/auth.py`

```python
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.schemas.auth import LoginRequest, LoginResponse, RefreshTokenRequest
from app.services.auth_service import AuthService

router = APIRouter(prefix="/api/v1/auth", tags=["authentication"])


@router.post("/login", response_model=LoginResponse)
async def login(
    request: LoginRequest,
    db: AsyncSession = Depends(get_db)
) -> LoginResponse:
    """
    사용자 로그인

    - **email**: 사용자 이메일
    - **password**: 비밀번호

    Returns:
    - **access_token**: JWT 액세스 토큰
    - **refresh_token**: 리프레시 토큰
    """
    service = AuthService(db)
    return await service.login(request)


@router.post("/refresh", response_model=LoginResponse)
async def refresh_token(
    request: RefreshTokenRequest,
    db: AsyncSession = Depends(get_db)
) -> LoginResponse:
    """리프레시 토큰으로 새 액세스 토큰 발급"""
    service = AuthService(db)
    return await service.refresh(request.refresh_token)


@router.post("/logout")
async def logout(
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """로그아웃"""
    service = AuthService(db)
    await service.logout(current_user)
    return {"message": "Successfully logged out"}
```

---

### Phase 10.5: main.py (1일)

**목표**: FastAPI 애플리케이션 진입점
**라인**: ~200줄

**파일**: `app/main.py`

```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import logging

from app.core.config import settings
from app.core.error_handler import setup_error_handlers
from app.api.v1 import auth, users, credits, videos, payments, admin

# 로거 설정
logger = logging.getLogger(__name__)

# FastAPI 앱 생성
app = FastAPI(
    title="VEO Server",
    description="Video Generation API Platform",
    version="1.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json"
)

# CORS 설정
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins.split(","),
    allow_credentials=settings.cors_allow_credentials,
    allow_methods=["*"],
    allow_headers=["*"]
)

# 에러 핸들러 등록
setup_error_handlers(app)

# 라우터 등록
app.include_router(auth.router)
app.include_router(users.router)
app.include_router(credits.router)
app.include_router(videos.router)
app.include_router(payments.router)
app.include_router(admin.router)


# 헬스 체크
@app.get("/health")
async def health_check():
    """헬스 체크 엔드포인트"""
    return {
        "status": "healthy",
        "version": "1.0.0"
    }


# 애플리케이션 시작 이벤트
@app.on_event("startup")
async def startup():
    """애플리케이션 시작"""
    logger.info("VEO Server starting...")


# 애플리케이션 종료 이벤트
@app.on_event("shutdown")
async def shutdown():
    """애플리케이션 종료"""
    logger.info("VEO Server shutting down...")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug
    )
```

---

### Phase 11: 외부 API 통합 (3-5일)

**목표**: 3개 외부 API 클라이언트
**라인**: ~600줄
**테스트**: 15개

**3개 클라이언트**:
1. **GoogleVeoClient** (~150줄): Google Veo API 호출
2. **OpenAISoraClient** (~150줄): OpenAI Sora API 호출
3. **StripeClient** (~150줄): Stripe 결제 처리

**예시**: `app/integrations/google_veo.py`

```python
import httpx
import logging
from typing import Optional, Dict, Any
from datetime import datetime

from app.core.config import settings
from app.core.exceptions import ExternalAPIException

logger = logging.getLogger(__name__)


class GoogleVeoClient:
    """Google Veo API 클라이언트"""

    def __init__(self):
        self.api_key = settings.google_veo_api_key
        self.base_url = settings.google_veo_base_url
        self.client = httpx.AsyncClient(timeout=30.0)

    async def generate_video(
        self,
        prompt: str,
        duration: int,
        resolution: str
    ) -> Dict[str, Any]:
        """비디오 생성 요청"""
        try:
            url = f"{self.base_url}/videos/generate"
            payload = {
                "prompt": prompt,
                "duration": duration,
                "resolution": resolution
            }
            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json"
            }

            response = await self.client.post(url, json=payload, headers=headers)
            response.raise_for_status()

            return response.json()

        except httpx.HTTPError as e:
            logger.error(f"Google Veo API error: {e}")
            raise ExternalAPIException(f"Failed to generate video: {str(e)}")

    async def get_video_status(self, generation_id: str) -> Dict[str, Any]:
        """비디오 생성 상태 조회"""
        try:
            url = f"{self.base_url}/videos/{generation_id}/status"
            headers = {
                "Authorization": f"Bearer {self.api_key}"
            }

            response = await self.client.get(url, headers=headers)
            response.raise_for_status()

            return response.json()

        except httpx.HTTPError as e:
            logger.error(f"Google Veo API error: {e}")
            raise ExternalAPIException(f"Failed to get video status: {str(e)}")
```

---

### Phase 12: 통합 테스트 (3-5일)

**목표**: 30+ 통합 테스트
**라인**: ~500줄
**난이도**: ⭐⭐

**테스트 범위**:
- 엔드포인트 통합 테스트 (각 라우터별)
- 서비스 통합 테스트 (DB + 외부 API)
- 에러 시나리오

---

### Phase 13: E2E 테스트 (2-3일)

**목표**: 12+ E2E 테스트
**라인**: ~300줄
**테스트 케이스**:
- 사용자 회원가입 → 로그인 → 크레딧 구매 → 비디오 생성
- 비디오 생성 → 렌더링 → 다운로드
- 결제 플로우 → 크레딧 증가 확인
- 관리자 작업 플로우

---

### Phase 14: 배포 준비 (1-2일)

**목표**: Docker, CI/CD, 배포 자동화
**라인**: ~300줄

**작업 항목**:
1. **Dockerfile** 작성
2. **docker-compose.yml** 작성
3. **GitHub Actions** CI/CD 파이프라인
4. **.env.production** 설정
5. **배포 가이드** 문서화

---

## ✅ Part 6: 다음 단계 (즉시 실행)

### 6.1 현재 상태 확인
```bash
# 1. 기존 96개 테스트 실행
pytest tests/ -v --cov=app --cov-report=html

# 2. 커버리지 보고서 확인
open htmlcov/index.html

# 3. Git 상태 확인
git status
git log --oneline -10
```

### 6.2 Phase 7 시작 (Models 구현)

**다음 문서**:
- 이 마스터 문서를 기반으로 `subagent-driven-development` 스킬 사용
- Phase 7 전용 상세 계획 문서 작성
- 20개 모델 순차 구현

**예상 일정**:
- Step 1-5: 5-7일
- 이후: Phase 8 (Schemas) → Phase 9 (Services) → Phase 10 (API)

---

## 🎯 최종 체크리스트

- [ ] 이 마스터 문서 읽음 (완료)
- [ ] CLAUDE.md 규칙 재확인 (완료)
- [ ] Phase 7 계획 이해
- [ ] 다음: `subagent-driven-development` 스킬로 Phase 7 시작

---

**이제 이 마스터 문서를 기반으로 작업을 시작하세요!**
