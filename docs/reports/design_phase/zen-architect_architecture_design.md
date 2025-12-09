# Video Generation API Server - System Architecture Design

**Document Version**: 1.0
**Created**: 2025-11-26
**Author**: zen-architect (Claude Sonnet 4.5)
**Project**: veo_server (Google Veo, OpenAI Sora Integration)

---

## Executive Summary

이 문서는 Google Veo, OpenAI Sora 등 비디오 생성 API를 연동한 RESTful API 서버의 전체 시스템 아키텍처를 정의합니다.

**핵심 설계 원칙**: 단순성, 명확성, 유지보수성
**아키텍처 선택**: Modular Monolith (단일 저장소 기반 모듈화된 구조)

---

## 1. Architecture Decision: Monolith vs Microservices

### 선택: **Modular Monolith**

#### 결정 근거

**Modular Monolith 선택 이유:**
1. **단순성**: 프로젝트 초기 단계에서 복잡한 MSA 인프라 불필요
2. **개발 속도**: 서비스 간 네트워크 통신, 분산 트랜잭션 등의 오버헤드 제거
3. **배포 단순화**: 단일 배포 단위로 운영 복잡도 최소화
4. **디버깅 용이성**: 단일 프로세스 내에서 전체 플로우 추적 가능
5. **명확한 모듈 경계**: 향후 MSA 전환 가능하도록 설계

**MSA가 필요하지 않은 이유:**
- 초기 트래픽 규모 예측 불가 (과도한 최적화 방지)
- 각 도메인(인증, 비디오 생성, 결제)이 독립적으로 스케일될 필요성 낮음
- 외부 API 호출이 병목이므로 서비스 분리가 성능 개선으로 이어지지 않음
- 작은 팀에서 MSA 운영 부담이 개발 속도 저하 유발

**향후 MSA 전환 고려사항:**
- 비디오 생성 요청이 초당 100건 이상 지속 시
- 특정 모듈(예: 비디오 생성)이 전체 시스템 안정성에 영향 시
- 독립 배포 주기가 필요한 경우

---

## 2. System Architecture Overview

### 2.1 High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                         Client Layer                             │
│  (Web App, Mobile App, Third-party Integrations)                │
└─────────────────────────────┬───────────────────────────────────┘
                              │ HTTPS
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                      API Gateway / Load Balancer                 │
│                    (Nginx, Rate Limiting, SSL)                   │
└─────────────────────────────┬───────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                     FastAPI Application Server                   │
│                                                                  │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │                   API Layer (Routers)                    │   │
│  │  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐  │   │
│  │  │  Auth    │ │  Video   │ │  Credit  │ │  Admin   │  │   │
│  │  │  Router  │ │  Router  │ │  Router  │ │  Router  │  │   │
│  │  └────┬─────┘ └────┬─────┘ └────┬─────┘ └────┬─────┘  │   │
│  └───────┼────────────┼────────────┼────────────┼─────────┘   │
│          │            │            │            │              │
│  ┌───────▼────────────▼────────────▼────────────▼─────────┐   │
│  │                  Service Layer                          │   │
│  │  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐  │   │
│  │  │  Auth    │ │  Video   │ │  Credit  │ │  Payment │  │   │
│  │  │ Service  │ │ Service  │ │ Service  │ │ Service  │  │   │
│  │  └────┬─────┘ └────┬─────┘ └────┬─────┘ └────┬─────┘  │   │
│  └───────┼────────────┼────────────┼────────────┼─────────┘   │
│          │            │            │            │              │
│  ┌───────▼────────────▼────────────▼────────────▼─────────┐   │
│  │                  Data Layer                             │   │
│  │  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐  │   │
│  │  │  User    │ │  Video   │ │  Credit  │ │ Payment  │  │   │
│  │  │  Model   │ │  Model   │ │  Model   │ │  Model   │  │   │
│  │  └──────────┘ └──────────┘ └──────────┘ └──────────┘  │   │
│  └──────────────────────────┬──────────────────────────────┘   │
│                             │                                   │
│  ┌──────────────────────────▼──────────────────────────────┐   │
│  │              Core Infrastructure Layer                   │   │
│  │  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐  │   │
│  │  │  Logging │ │  Auth    │ │  Config  │ │  Error   │  │   │
│  │  │  Module  │ │  Module  │ │  Module  │ │  Handler │  │   │
│  │  └──────────┘ └──────────┘ └──────────┘ └──────────┘  │   │
│  └──────────────────────────────────────────────────────────┘   │
└─────────────────────────────┬───────────────────────────────────┘
                              │
        ┌─────────────────────┼─────────────────────┐
        │                     │                     │
        ▼                     ▼                     ▼
┌──────────────┐    ┌──────────────┐    ┌──────────────┐
│  PostgreSQL  │    │ External APIs│    │    Redis     │
│   Database   │    │ (Veo, Sora)  │    │  (Session,   │
│              │    │              │    │   Cache)     │
└──────────────┘    └──────────────┘    └──────────────┘
```

### 2.2 Architecture Layers

#### Layer 1: API Layer (Routers)
- **책임**: HTTP 요청 수신, 입력 검증, 응답 반환
- **구성요소**:
  - `AuthRouter`: 회원가입, 로그인, 로그아웃
  - `VideoRouter`: 비디오 생성 요청, 상태 조회, 히스토리
  - `CreditRouter`: 크레딧 조회, 사용 내역
  - `AdminRouter`: 회원 관리, 크레딧 관리, 결제 관리
- **원칙**: 비즈니스 로직 포함 금지, Service Layer 호출만

#### Layer 2: Service Layer (Business Logic)
- **책임**: 비즈니스 로직 실행, 트랜잭션 관리, 외부 API 호출
- **구성요소**:
  - `AuthService`: JWT 발급, 인증/인가, 세션 관리
  - `VideoService`: 외부 API 호출, 크레딧 차감, 결과 저장
  - `CreditService`: 크레딧 잔액 관리, 사용/충전 로직
  - `PaymentService`: 결제 게이트웨이 연동, 크레딧 충전
- **원칙**: 단일 책임, 높은 응집도, 낮은 결합도

#### Layer 3: Data Layer (Models & Repositories)
- **책임**: 데이터베이스 CRUD, ORM 모델 정의
- **구성요소**:
  - SQLAlchemy ORM 모델
  - Repository 패턴 (선택적 적용)
- **원칙**: 데이터 접근 로직만 포함

#### Layer 4: Core Infrastructure Layer
- **책임**: 공통 기능 제공 (로깅, 인증, 설정, 에러 처리)
- **구성요소**:
  - `LoggingModule`: 중앙 집중식 로깅
  - `AuthModule`: JWT 검증, 권한 체크
  - `ConfigModule`: 환경 변수 관리
  - `ErrorHandler`: 전역 예외 처리

---

## 3. Core Modules & Responsibilities

### 3.1 Authentication Module

**책임**:
- 사용자 회원가입/로그인/로그아웃
- JWT 토큰 발급 및 검증
- 비밀번호 해싱 (bcrypt)
- 세션 관리 (Redis)

**주요 컴포넌트**:
```
auth/
├── router.py           # API 엔드포인트
├── service.py          # 인증 비즈니스 로직
├── schemas.py          # Pydantic 스키마
├── models.py           # User 모델
└── dependencies.py     # get_current_user 의존성
```

**보안 고려사항**:
- 비밀번호: bcrypt 해싱 (cost factor 12)
- JWT: HS256 알고리즘, 액세스 토큰 15분, 리프레시 토큰 7일
- 세션: Redis 저장, 로그아웃 시 블랙리스트 처리
- Rate Limiting: IP당 로그인 시도 제한 (5회/분)

### 3.2 Video Generation Module

**책임**:
- 비디오 생성 요청 처리
- 외부 API (Google Veo, OpenAI Sora) 호출
- 크레딧 차감
- 생성 상태 추적 및 결과 저장

**주요 컴포넌트**:
```
video/
├── router.py           # API 엔드포인트
├── service.py          # 비디오 생성 로직
├── schemas.py          # 요청/응답 스키마
├── models.py           # Video 모델
├── integrations/
│   ├── base.py         # 공통 인터페이스
│   ├── google_veo.py   # Google Veo 연동
│   └── openai_sora.py  # OpenAI Sora 연동
└── tasks.py            # 비동기 작업 (선택적)
```

**데이터 플로우**:
1. 사용자 요청 수신 (프롬프트, 모델 선택)
2. 크레딧 잔액 확인 (CreditService)
3. 크레딧 차감 (트랜잭션)
4. 외부 API 호출 (Veo/Sora)
5. 생성 상태 저장 (DB)
6. 결과 URL 반환 또는 Polling 엔드포인트 제공

**외부 API 통합 전략**:
- **공통 인터페이스**: `BaseVideoProvider` 추상 클래스
- **팩토리 패턴**: 모델명으로 Provider 인스턴스 생성
- **재시도 로직**: Exponential backoff (최대 3회)
- **타임아웃**: 외부 API 호출 최대 60초
- **에러 처리**: API 에러 시 크레딧 복원

### 3.3 Credit Management Module

**책임**:
- 크레딧 잔액 조회
- 크레딧 차감/충전
- 사용 내역 추적

**주요 컴포넌트**:
```
credit/
├── router.py           # API 엔드포인트
├── service.py          # 크레딧 관리 로직
├── schemas.py          # 스키마
├── models.py           # Credit, Transaction 모델
└── constants.py        # 크레딧 단가 정의
```

**트랜잭션 관리**:
- 크레딧 차감 시 DB 트랜잭션 사용
- 외부 API 실패 시 롤백 (Compensating Transaction)
- 동시성 제어: Optimistic Locking (version 컬럼)

### 3.4 Payment Module

**책임**:
- 결제 게이트웨이 연동
- 크레딧 충전
- 결제 내역 저장

**주요 컴포넌트**:
```
payment/
├── router.py           # API 엔드포인트
├── service.py          # 결제 처리 로직
├── schemas.py          # 스키마
├── models.py           # Payment 모델
└── gateway.py          # 결제 게이트웨이 연동
```

**결제 플로우**:
1. 충전 요청 (금액, 결제 수단)
2. 결제 게이트웨이 호출
3. 결제 성공 시 크레딧 충전
4. 결제 내역 저장 (DB)
5. Webhook 처리 (결제 완료 알림)

### 3.5 Admin Module

**책임**:
- 관리자 전용 기능
- 회원 관리 (목록, 상세, 비활성화)
- 크레딧 수동 조정
- 결제 내역 조회

**주요 컴포넌트**:
```
admin/
├── router.py           # API 엔드포인트 (관리자 전용)
├── service.py          # 관리 로직
├── schemas.py          # 스키마
└── permissions.py      # 권한 체크
```

**보안**:
- 관리자 권한 체크 (JWT payload의 role 필드)
- IP 화이트리스트 (선택적)
- 모든 관리 작업 로깅 (audit log)

---

## 4. Module Communication

### 4.1 Communication Pattern

**동기 호출 (Synchronous)**:
- Service 간 직접 메서드 호출
- 예: `VideoService` → `CreditService.deduct_credit()`
- 트랜잭션 관리: SQLAlchemy Session

**비동기 처리 (선택적)**:
- 긴 작업(비디오 생성 대기)은 Celery + Redis (향후 고려)
- 현재는 폴링 방식으로 충분 (복잡도 최소화)

### 4.2 Inter-Module Dependencies

```
┌─────────────┐
│ VideoService│
└──────┬──────┘
       │
       ├──────────► CreditService.deduct_credit()
       │
       └──────────► VideoProvider (External API)

┌─────────────┐
│PaymentService│
└──────┬───────┘
       │
       └──────────► CreditService.add_credit()
```

**원칙**:
- Service는 다른 Service를 의존할 수 있음 (의존성 주입)
- Router는 Service만 호출 (다른 Router 호출 금지)
- 순환 의존성 방지

---

## 5. Data Flow

### 5.1 Video Generation Request Flow

```
[Client]
    │
    │ POST /api/v1/video/generate
    │ { "prompt": "...", "model": "veo-2" }
    │
    ▼
[API Layer: VideoRouter]
    │
    │ 1. 요청 검증 (Pydantic)
    │ 2. 인증 확인 (get_current_user)
    │
    ▼
[Service Layer: VideoService]
    │
    │ 3. 크레딧 잔액 확인
    ├────► CreditService.get_balance(user_id)
    │
    │ 4. 크레딧 차감 (트랜잭션 시작)
    ├────► CreditService.deduct_credit(user_id, amount)
    │
    │ 5. 외부 API 호출
    ├────► GoogleVeoProvider.generate_video(prompt)
    │      │
    │      ├─ Success → 생성 ID 반환
    │      └─ Failure → 크레딧 복원 (롤백)
    │
    │ 6. DB 저장 (트랜잭션 커밋)
    └────► Video.create(user_id, generation_id, status="processing")
    │
    ▼
[Response]
    {
      "video_id": "uuid",
      "status": "processing",
      "poll_url": "/api/v1/video/{video_id}/status"
    }
```

### 5.2 Credit Purchase Flow

```
[Client]
    │ POST /api/v1/payment/charge
    │ { "amount": 10000, "method": "card" }
    │
    ▼
[PaymentService]
    │
    │ 1. 결제 게이트웨이 호출
    ├────► PaymentGateway.request_payment(amount, method)
    │      │
    │      └─ 결제 URL 반환
    │
    │ 2. 사용자 리다이렉트 (결제 페이지)
    │
    │ [User completes payment]
    │
    │ 3. Webhook 수신 (POST /api/v1/payment/webhook)
    │
    ▼
[PaymentService.handle_webhook]
    │
    │ 4. 결제 검증
    │ 5. DB 트랜잭션 시작
    ├────► Payment.create(user_id, amount, status="success")
    │
    │ 6. 크레딧 충전
    ├────► CreditService.add_credit(user_id, credit_amount)
    │
    │ 7. 트랜잭션 커밋
    │
    ▼
[Response]
    { "status": "success", "new_balance": 15000 }
```

---

## 6. External API Integration Strategy

### 6.1 Common Interface

```python
# app/video/integrations/base.py
from abc import ABC, abstractmethod
from typing import Dict, Any

class BaseVideoProvider(ABC):
    @abstractmethod
    async def generate_video(
        self,
        prompt: str,
        model: str,
        **kwargs
    ) -> Dict[str, Any]:
        """
        비디오 생성 요청

        Returns:
            {
                "generation_id": str,
                "status": "processing" | "completed" | "failed",
                "video_url": str (if completed)
            }
        """
        pass

    @abstractmethod
    async def get_status(self, generation_id: str) -> Dict[str, Any]:
        """생성 상태 조회"""
        pass
```

### 6.2 Provider Implementations

```python
# app/video/integrations/google_veo.py
class GoogleVeoProvider(BaseVideoProvider):
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.base_url = "https://api.google.com/veo/v1"

    async def generate_video(self, prompt: str, model: str, **kwargs):
        # Google Veo API 호출 로직
        pass

# app/video/integrations/openai_sora.py
class OpenAISoraProvider(BaseVideoProvider):
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.base_url = "https://api.openai.com/v1/video"

    async def generate_video(self, prompt: str, model: str, **kwargs):
        # OpenAI Sora API 호출 로직
        pass
```

### 6.3 Provider Factory

```python
# app/video/integrations/factory.py
def get_video_provider(model: str) -> BaseVideoProvider:
    if model.startswith("veo"):
        return GoogleVeoProvider(api_key=settings.GOOGLE_VEO_API_KEY)
    elif model.startswith("sora"):
        return OpenAISoraProvider(api_key=settings.OPENAI_API_KEY)
    else:
        raise ValueError(f"Unsupported model: {model}")
```

### 6.4 Retry & Error Handling

```python
# app/core/retry.py
import asyncio
from functools import wraps

def retry_with_backoff(max_retries=3, base_delay=1):
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            for attempt in range(max_retries):
                try:
                    return await func(*args, **kwargs)
                except Exception as e:
                    if attempt == max_retries - 1:
                        raise
                    delay = base_delay * (2 ** attempt)
                    await asyncio.sleep(delay)
        return wrapper
    return decorator
```

---

## 7. Security Architecture

### 7.1 Authentication & Authorization

**인증 (Authentication)**:
- JWT 기반 토큰 인증
- Access Token: 15분 유효, HTTP-Only Cookie 또는 Authorization 헤더
- Refresh Token: 7일 유효, HTTP-Only Cookie (Secure)

**인가 (Authorization)**:
- Role-Based Access Control (RBAC)
- Roles: `user`, `admin`
- Admin 엔드포인트는 `admin` 역할만 접근 가능

```python
# app/core/auth/dependencies.py
from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer

security = HTTPBearer()

async def get_current_user(token: str = Depends(security)) -> User:
    payload = verify_jwt(token.credentials)
    user = await get_user_by_id(payload["sub"])
    if not user:
        raise HTTPException(status_code=401, detail="Invalid token")
    return user

async def require_admin(user: User = Depends(get_current_user)) -> User:
    if user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    return user
```

### 7.2 Data Protection

**민감 데이터 암호화**:
- 비밀번호: bcrypt 해싱 (저장 전)
- API 키: 환경 변수 저장, DB 미저장 원칙
- PII (개인정보): 최소 수집 원칙

**데이터베이스 보안**:
- PostgreSQL SSL 연결
- 최소 권한 원칙 (DB 사용자 권한)
- 백업 암호화

### 7.3 API Security

**Rate Limiting**:
- IP 기반: 일반 엔드포인트 100req/min
- 사용자 기반: 비디오 생성 10req/hour
- Redis로 카운터 관리

**Input Validation**:
- Pydantic 스키마로 타입 검증
- SQL Injection 방지 (ORM 사용)
- XSS 방지 (응답 이스케이핑)

**CORS**:
- 허용 도메인 화이트리스트
- Credentials 포함 요청 허용 (쿠키)

---

## 8. Error Handling & Logging Architecture

### 8.1 Error Handling Strategy

**에러 계층**:
1. **Router Layer**: HTTP 에러 (400, 401, 403, 404, 500)
2. **Service Layer**: 비즈니스 로직 에러 (커스텀 예외)
3. **External API Layer**: 외부 API 에러 (재시도 후 실패 처리)

**커스텀 예외**:
```python
# app/core/exceptions.py
class BusinessException(Exception):
    def __init__(self, message: str, code: str):
        self.message = message
        self.code = code

class InsufficientCreditError(BusinessException):
    def __init__(self):
        super().__init__("Insufficient credit balance", "INSUFFICIENT_CREDIT")

class ExternalAPIError(BusinessException):
    def __init__(self, provider: str, message: str):
        super().__init__(
            f"External API error ({provider}): {message}",
            "EXTERNAL_API_ERROR"
        )
```

**전역 예외 핸들러**:
```python
# app/core/error_handler.py
from fastapi import Request
from fastapi.responses import JSONResponse

@app.exception_handler(BusinessException)
async def business_exception_handler(request: Request, exc: BusinessException):
    return JSONResponse(
        status_code=400,
        content={"error": exc.code, "message": exc.message}
    )

@app.exception_handler(Exception)
async def generic_exception_handler(request: Request, exc: Exception):
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={"error": "INTERNAL_ERROR", "message": "Internal server error"}
    )
```

### 8.2 Logging Architecture

**로깅 레벨**:
- **DEBUG**: 개발 환경 상세 로그
- **INFO**: 일반 작업 로그 (API 호출, 크레딧 차감)
- **WARNING**: 비정상이지만 복구 가능한 상황
- **ERROR**: 에러 발생 (스택 트레이스 포함)
- **CRITICAL**: 시스템 장애

**로깅 구조**:
```python
# app/core/logging.py
import logging
import structlog

def setup_logging():
    structlog.configure(
        processors=[
            structlog.stdlib.add_log_level,
            structlog.stdlib.add_logger_name,
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.StackInfoRenderer(),
            structlog.processors.format_exc_info,
            structlog.processors.JSONRenderer()
        ],
        logger_factory=structlog.stdlib.LoggerFactory(),
        cache_logger_on_first_use=True,
    )

logger = structlog.get_logger()
```

**로깅 대상**:
- 모든 API 요청/응답 (경로, 메서드, 상태 코드, 소요 시간)
- 크레딧 차감/충전
- 외부 API 호출 (요청/응답)
- 에러 발생 (스택 트레이스)
- 관리자 작업 (audit log)

**로그 저장**:
- 파일: `/var/log/veo_server/app.log` (로테이션: 일일, 최대 30일)
- 외부 서비스: 향후 ELK Stack 또는 CloudWatch 연동 고려

---

## 9. Scalability & Performance

### 9.1 Horizontal Scaling

**현재 구조**:
- Stateless API 서버 (세션은 Redis)
- Load Balancer (Nginx) 뒤에 여러 인스턴스 배포 가능

**스케일링 전략**:
1. **트래픽 증가 시**: API 서버 인스턴스 증가
2. **DB 병목 시**: 읽기 복제본 (Read Replica) 추가
3. **외부 API 병목 시**: 비동기 큐 도입 (Celery + Redis)

### 9.2 Caching Strategy

**캐싱 대상**:
- 사용자 세션 (Redis, TTL 15분)
- 크레딧 잔액 (Redis, TTL 1분, Write-through)
- 비디오 생성 상태 (Redis, TTL 1시간)

**캐시 무효화**:
- 크레딧 차감/충전 시 즉시 무효화
- 비디오 생성 완료 시 상태 캐시 삭제

### 9.3 Database Optimization

**인덱스**:
- `users.email` (unique)
- `videos.user_id, created_at` (사용자별 비디오 조회)
- `credits.user_id` (사용자 크레딧 조회)
- `transactions.user_id, created_at` (사용 내역 조회)

**Connection Pooling**:
- SQLAlchemy: max 20 connections, overflow 10

---

## 10. Database Schema Design

### 10.1 Core Tables

```sql
-- 사용자
CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email VARCHAR(255) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    role VARCHAR(20) DEFAULT 'user',
    is_active BOOLEAN DEFAULT true,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 크레딧
CREATE TABLE credits (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id),
    balance INTEGER NOT NULL DEFAULT 0,
    version INTEGER NOT NULL DEFAULT 0,  -- Optimistic locking
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(user_id)
);

-- 크레딧 트랜잭션
CREATE TABLE credit_transactions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id),
    amount INTEGER NOT NULL,  -- 양수: 충전, 음수: 차감
    type VARCHAR(20) NOT NULL,  -- 'charge', 'deduct', 'refund'
    description TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_user_created (user_id, created_at)
);

-- 비디오 생성 기록
CREATE TABLE videos (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id),
    prompt TEXT NOT NULL,
    model VARCHAR(50) NOT NULL,
    generation_id VARCHAR(255),  -- 외부 API 생성 ID
    status VARCHAR(20) NOT NULL,  -- 'processing', 'completed', 'failed'
    video_url TEXT,
    error_message TEXT,
    credit_cost INTEGER NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    completed_at TIMESTAMP,
    INDEX idx_user_created (user_id, created_at)
);

-- 결제
CREATE TABLE payments (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id),
    amount INTEGER NOT NULL,
    status VARCHAR(20) NOT NULL,  -- 'pending', 'success', 'failed'
    payment_method VARCHAR(50),
    transaction_id VARCHAR(255),  -- 결제 게이트웨이 ID
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    completed_at TIMESTAMP,
    INDEX idx_user_created (user_id, created_at)
);
```

### 10.2 Relationships

```
users (1) ──────< (N) credits
users (1) ──────< (N) credit_transactions
users (1) ──────< (N) videos
users (1) ──────< (N) payments
```

---

## 11. Deployment Strategy

### 11.1 Environment Configuration

**환경 구분**:
1. **Development**: 로컬 개발 환경
2. **Staging**: 프로덕션 복제 환경 (테스트용)
3. **Production**: 실제 서비스 환경

**환경 변수 관리**:
- `.env` 파일 (개발)
- AWS Parameter Store 또는 Secrets Manager (스테이징/프로덕션)

### 11.2 Deployment Architecture

```
┌─────────────────────────────────────────────────────────┐
│                    Load Balancer (Nginx)                 │
│                  SSL Termination, Rate Limiting          │
└────────────────────┬────────────────────────────────────┘
                     │
        ┌────────────┼────────────┐
        │            │            │
        ▼            ▼            ▼
   ┌────────┐   ┌────────┐   ┌────────┐
   │ App    │   │ App    │   │ App    │
   │ Server │   │ Server │   │ Server │
   │   #1   │   │   #2   │   │   #3   │
   └────┬───┘   └────┬───┘   └────┬───┘
        │            │            │
        └────────────┼────────────┘
                     │
        ┌────────────┼────────────┐
        │            │            │
        ▼            ▼            ▼
   ┌────────┐   ┌────────┐   ┌────────┐
   │ Postgres│  │  Redis │   │External│
   │   DB   │   │ Cache  │   │  APIs  │
   └────────┘   └────────┘   └────────┘
```

### 11.3 CI/CD Pipeline

**개발 프로세스**:
1. 코드 작성 → Git Push
2. CI: 린트, 테스트 실행
3. CD: Docker 이미지 빌드
4. 스테이징 환경 배포 → 통합 테스트
5. 프로덕션 배포 (수동 승인)

**Blue-Green Deployment**:
- 무중단 배포
- 롤백 용이성

---

## 12. Monitoring & Observability

### 12.1 Health Check

```python
# app/api/health.py
@router.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "version": "1.0.0"
    }

@router.get("/health/db")
async def db_health():
    try:
        # DB 연결 확인
        await db.execute("SELECT 1")
        return {"status": "healthy"}
    except Exception as e:
        return {"status": "unhealthy", "error": str(e)}
```

### 12.2 Metrics

**수집 메트릭**:
- API 응답 시간 (percentile: p50, p95, p99)
- 요청 처리량 (RPS)
- 에러율 (4xx, 5xx)
- 크레딧 차감/충전 건수
- 외부 API 호출 성공/실패율

**모니터링 도구** (향후):
- Prometheus + Grafana
- CloudWatch (AWS 사용 시)

---

## 13. Testing Strategy

### 13.1 Test Pyramid

```
        ┌──────────┐
        │    E2E   │  10%
        └──────────┘
      ┌──────────────┐
      │ Integration  │  30%
      └──────────────┘
   ┌──────────────────┐
   │      Unit        │  60%
   └──────────────────┘
```

**Unit Tests** (60%):
- Service 로직 테스트
- Mocking: 외부 의존성 (DB, API)

**Integration Tests** (30%):
- API 엔드포인트 테스트 (TestClient)
- DB 연동 테스트 (In-memory SQLite 또는 Docker PostgreSQL)

**E2E Tests** (10%):
- 실제 시나리오 (회원가입 → 로그인 → 비디오 생성)

### 13.2 Test Tools

- **pytest**: 테스트 프레임워크
- **pytest-asyncio**: 비동기 테스트
- **httpx**: API 클라이언트 테스트
- **factory_boy**: 테스트 데이터 생성

---

## 14. API Specification

### 14.1 Versioning

- URL 기반: `/api/v1/...`
- 하위 호환성 유지 원칙

### 14.2 Core Endpoints

**Authentication**:
```
POST   /api/v1/auth/signup        # 회원가입
POST   /api/v1/auth/login         # 로그인
POST   /api/v1/auth/logout        # 로그아웃
POST   /api/v1/auth/refresh       # 토큰 갱신
```

**Video Generation**:
```
POST   /api/v1/video/generate     # 비디오 생성 요청
GET    /api/v1/video/{id}         # 비디오 상세 조회
GET    /api/v1/video/{id}/status  # 생성 상태 조회
GET    /api/v1/video              # 비디오 목록 (페이지네이션)
```

**Credit Management**:
```
GET    /api/v1/credit             # 크레딧 잔액 조회
GET    /api/v1/credit/transactions # 사용 내역 (페이지네이션)
```

**Payment**:
```
POST   /api/v1/payment/charge     # 충전 요청
POST   /api/v1/payment/webhook    # 결제 완료 Webhook
GET    /api/v1/payment/history    # 결제 내역
```

**Admin**:
```
GET    /api/v1/admin/users        # 회원 목록
GET    /api/v1/admin/users/{id}   # 회원 상세
PATCH  /api/v1/admin/users/{id}   # 회원 정보 수정
POST   /api/v1/admin/credits      # 크레딧 수동 조정
GET    /api/v1/admin/payments     # 결제 내역 (전체)
```

---

## 15. Project Structure

```
veo_server/
├── app/
│   ├── main.py                    # FastAPI 앱 진입점
│   ├── api/
│   │   ├── v1/
│   │   │   ├── __init__.py
│   │   │   ├── auth.py            # 인증 라우터
│   │   │   ├── video.py           # 비디오 라우터
│   │   │   ├── credit.py          # 크레딧 라우터
│   │   │   ├── payment.py         # 결제 라우터
│   │   │   └── admin.py           # 관리 라우터
│   │   └── health.py              # Health check
│   ├── core/
│   │   ├── config.py              # 설정 관리
│   │   ├── security.py            # JWT, 비밀번호 해싱
│   │   ├── database.py            # DB 연결
│   │   ├── logging.py             # 로깅 설정
│   │   ├── exceptions.py          # 커스텀 예외
│   │   ├── error_handler.py       # 전역 에러 핸들러
│   │   └── dependencies.py        # 공통 의존성
│   ├── models/
│   │   ├── __init__.py
│   │   ├── user.py                # User 모델
│   │   ├── credit.py              # Credit 모델
│   │   ├── video.py               # Video 모델
│   │   └── payment.py             # Payment 모델
│   ├── schemas/
│   │   ├── __init__.py
│   │   ├── auth.py                # 인증 스키마
│   │   ├── video.py               # 비디오 스키마
│   │   ├── credit.py              # 크레딧 스키마
│   │   └── payment.py             # 결제 스키마
│   ├── services/
│   │   ├── __init__.py
│   │   ├── auth_service.py        # 인증 서비스
│   │   ├── video_service.py       # 비디오 서비스
│   │   ├── credit_service.py      # 크레딧 서비스
│   │   └── payment_service.py     # 결제 서비스
│   ├── integrations/
│   │   ├── __init__.py
│   │   ├── base.py                # 공통 인터페이스
│   │   ├── google_veo.py          # Google Veo 연동
│   │   ├── openai_sora.py         # OpenAI Sora 연동
│   │   └── factory.py             # Provider 팩토리
│   └── utils/
│       ├── __init__.py
│       ├── retry.py               # 재시도 로직
│       └── validators.py          # 커스텀 검증
├── tests/
│   ├── unit/
│   ├── integration/
│   └── e2e/
├── alembic/                       # DB 마이그레이션
│   └── versions/
├── docs/
│   └── reports/
├── .env.example
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
└── README.md
```

---

## 16. Technology Stack Details

### 16.1 Backend Framework

**FastAPI**:
- 선택 이유: 고성능, 자동 API 문서 (OpenAPI), Pydantic 통합
- 비동기 처리 지원 (async/await)

### 16.2 Database

**PostgreSQL**:
- 선택 이유: ACID 트랜잭션, 안정성, 풍부한 생태계
- ORM: SQLAlchemy (비동기 지원)

### 16.3 Cache & Session

**Redis**:
- 세션 저장 (JWT 블랙리스트)
- 캐싱 (크레딧 잔액, 비디오 상태)
- Rate Limiting 카운터

### 16.4 External Libraries

```
# requirements.txt
fastapi==0.104.1
uvicorn[standard]==0.24.0
sqlalchemy[asyncio]==2.0.23
asyncpg==0.29.0
pydantic==2.5.0
pydantic-settings==2.1.0
python-jose[cryptography]==3.3.0
passlib[bcrypt]==1.7.4
python-multipart==0.0.6
redis==5.0.1
httpx==0.25.1
structlog==23.2.0
alembic==1.12.1
pytest==7.4.3
pytest-asyncio==0.21.1
```

---

## 17. Security Considerations

### 17.1 OWASP Top 10 대응

1. **Injection**: SQLAlchemy ORM 사용 (파라미터화된 쿼리)
2. **Broken Authentication**: JWT + 강력한 비밀번호 정책
3. **Sensitive Data Exposure**: HTTPS 강제, 비밀번호 해싱
4. **XML External Entities**: JSON만 사용 (XML 미사용)
5. **Broken Access Control**: RBAC, 권한 체크
6. **Security Misconfiguration**: 환경 변수 관리, 기본값 변경
7. **XSS**: Pydantic 검증, 응답 이스케이핑
8. **Insecure Deserialization**: JSON만 사용
9. **Components with Known Vulnerabilities**: 의존성 정기 업데이트
10. **Insufficient Logging**: 중앙 집중식 로깅

### 17.2 Admin Security

- IP 화이트리스트 (선택적)
- 2FA (향후 고려)
- 모든 관리 작업 로깅
- 관리자 역할 최소 권한 원칙

---

## 18. Performance Targets

### 18.1 API Response Time

- **인증**: < 200ms (p95)
- **크레딧 조회**: < 100ms (p95, 캐시 히트 시)
- **비디오 생성 요청**: < 500ms (p95, 외부 API 호출 제외)
- **비디오 목록 조회**: < 300ms (p95, 페이지네이션 적용)

### 18.2 Throughput

- **일반 API**: 1000 RPS (인스턴스당)
- **비디오 생성**: 100 RPS (외부 API 제약)

### 18.3 Availability

- **SLA**: 99.9% (월 43분 다운타임 허용)
- **Health Check**: 10초마다

---

## 19. Future Enhancements

### 19.1 Phase 2 Features

- Webhook 알림 (비디오 생성 완료 시)
- 비디오 편집 기능 (자르기, 필터)
- 사용자 프로필 관리
- 2FA 인증

### 19.2 Phase 3 Features

- 비동기 작업 큐 (Celery + Redis)
- GraphQL API (선택적)
- WebSocket 실시간 알림
- 다국어 지원 (i18n)

### 19.3 MSA 전환 시나리오

**전환 조건 충족 시**:
1. **Video Service** 분리 (가장 리소스 소비가 큼)
2. **Payment Service** 분리 (독립 배포 필요)
3. **Auth Service** 분리 (공통 인증 서비스)

**전환 시 고려사항**:
- Service Mesh (Istio, Linkerd)
- API Gateway (Kong, AWS API Gateway)
- 분산 트랜잭션 (Saga 패턴)
- 서비스 간 통신 (gRPC)

---

## 20. Decision Records

### DR-001: Modular Monolith vs MSA

**결정**: Modular Monolith
**근거**: 프로젝트 초기 단계, 복잡도 최소화, 빠른 개발
**Trade-off**: 향후 MSA 전환 시 마이그레이션 비용 발생

### DR-002: PostgreSQL vs MongoDB

**결정**: PostgreSQL
**근거**: 트랜잭션 필수 (크레딧 차감), ACID 보장 필요
**Trade-off**: 스키마 변경 시 마이그레이션 필요

### DR-003: Synchronous vs Asynchronous Video Generation

**결정**: Synchronous (폴링 방식)
**근거**: 초기 단계에서 복잡도 최소화, 비동기 큐 불필요
**Trade-off**: 향후 트래픽 증가 시 비동기 큐 도입 필요

### DR-004: JWT vs Session-Based Auth

**결정**: JWT (+ Redis 블랙리스트)
**근거**: Stateless, 수평 확장 용이
**Trade-off**: 토큰 무효화 시 Redis 의존성 발생

### DR-005: Direct API Call vs Message Queue

**결정**: Direct API Call
**근거**: 초기 단계, 메시지 큐 인프라 불필요
**Trade-off**: 외부 API 장애 시 동기 처리로 인한 타임아웃 발생 가능

---

## 21. Risk Assessment

### 21.1 Technical Risks

| 리스크 | 영향도 | 발생 확률 | 완화 전략 |
|--------|--------|----------|----------|
| 외부 API 장애 | High | Medium | 재시도 로직, 에러 메시지 명확화, 크레딧 복원 |
| DB 병목 | Medium | Low | Connection Pooling, 읽기 복제본 |
| 동시성 이슈 (크레딧) | High | Medium | Optimistic Locking, 트랜잭션 격리 레벨 |
| 보안 취약점 | High | Low | OWASP 대응, 정기 보안 감사 |

### 21.2 Business Risks

| 리스크 | 영향도 | 발생 확률 | 완화 전략 |
|--------|--------|----------|----------|
| 외부 API 비용 급증 | High | Medium | 사용량 모니터링, 크레딧 단가 조정 |
| 결제 게이트웨이 장애 | Medium | Low | Webhook 재시도, 수동 처리 프로세스 |

---

## 22. Conclusion

본 아키텍처는 **단순성, 명확성, 유지보수성**을 최우선으로 설계되었습니다.

**핵심 설계 결정**:
1. **Modular Monolith**: 초기 개발 속도와 운영 단순성 확보
2. **명확한 계층 구조**: API → Service → Data Layer로 책임 분리
3. **외부 API 통합 전략**: 공통 인터페이스 + 팩토리 패턴
4. **보안 우선**: JWT + RBAC + 입력 검증
5. **확장 가능 설계**: 향후 MSA 전환 가능하도록 모듈 경계 명확화

**다음 단계**:
- **database-architect**: 상세 DB 스키마 및 인덱스 설계
- **api-contract-designer**: OpenAPI 스펙 작성
- **security-guardian**: 보안 취약점 분석
- **modular-builder**: 실제 구현 착수

---

## Appendix A: Glossary

- **JWT**: JSON Web Token
- **RBAC**: Role-Based Access Control
- **ORM**: Object-Relational Mapping
- **MSA**: Microservice Architecture
- **CRUD**: Create, Read, Update, Delete
- **ACID**: Atomicity, Consistency, Isolation, Durability
- **SLA**: Service Level Agreement
- **RPS**: Requests Per Second

---

## Appendix B: References

- FastAPI Documentation: https://fastapi.tiangolo.com
- SQLAlchemy Async: https://docs.sqlalchemy.org/en/20/orm/extensions/asyncio.html
- OWASP Top 10: https://owasp.org/www-project-top-ten/
- 12 Factor App: https://12factor.net

---

**문서 종료**

이 아키텍처 설계를 바탕으로 다음 에이전트들이 구체적인 구현을 진행할 수 있습니다.
