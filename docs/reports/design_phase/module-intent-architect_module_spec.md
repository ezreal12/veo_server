# Video Generation API Server - 모듈 상세 설계 명세

**Document Version**: 1.0
**Created**: 2025-11-26
**Author**: module-intent-architect (Claude Sonnet 4.5)
**Project**: veo_server (Google Veo, OpenAI Sora Integration)
**Based on**:
- zen-architect Architecture Design (v1.0)
- database-architect DB Design (v1.0)
- api-contract-designer API Specification (v1.0)

---

## 목차

1. [Executive Summary](#executive-summary)
2. [5개 핵심 모듈 상세 명세](#5개-핵심-모듈-상세-명세)
3. [모듈 간 의존성 관계](#모듈-간-의존성-관계)
4. [모듈 내 계층 구조](#모듈-내-계층-구조)
5. [모듈 간 통신 패턴](#모듈-간-통신-패턴)
6. [에러 처리 전략](#에러-처리-전략)
7. [확장성 분석](#확장성-분석)
8. [구현 순서](#구현-순서)
9. [테스트 전략](#테스트-전략)
10. [모듈별 파일 구조](#모듈별-파일-구조)

---

## Executive Summary

본 문서는 zen-architect가 제시한 **5개 핵심 모듈**을 실제 구현 수준에서 상세히 정의합니다.

**설계 원칙**:
- **단순성**: 각 모듈은 명확한 책임을 가짐 (Single Responsibility)
- **명확한 경계**: 모듈 간 의존성 최소화, 순환 의존성 제거
- **느슨한 결합**: 모듈 간 통신은 제한된 인터페이스를 통해서만
- **높은 응집도**: 관련된 기능은 같은 모듈에 집중
- **확장 가능**: 새로운 AI 서비스/기능 추가 시 영향도 최소화

**5개 모듈 요약**:

| 모듈명 | 주요 책임 | 제공 인터페이스 | 의존 대상 |
|--------|----------|-----------------|----------|
| **Auth** | 인증, 인가, 토큰 관리 | JWT 발급/검증, 권한 체크 | Users 테이블, 보안 라이브러리 |
| **Video** | 비디오 생성 조율, 외부 API 호출 | 생성 요청, 상태 조회, 결과 반환 | Credit, VideoJobs 테이블, API Integrations |
| **Credit** | 크레딧 잔액/거래 관리 | 잔액 조회, 차감, 충전, 거래 내역 | Credits, Transactions 테이블 |
| **Payment** | 결제 처리, 크레딧 충전 | 결제 요청, 이력 조회, 환불 처리 | Payment Gateway, Payments 테이블, Credit 모듈 |
| **Admin** | 회원/크레딧/결제 관리 | 회원 CRUD, 크레딧 조정, 결제 관리 | Users, Credits, Payments 테이블, AuditLogs |

---

## 5개 핵심 모듈 상세 명세

### 1. Authentication Module (auth)

#### 1.1 모듈 개요

**목적**: 사용자 인증, 인가, 토큰 관리
**범위**: 회원가입, 로그인, 로그아웃, 토큰 갱신, 권한 검증
**범위 외**: 회원 관리(Admin), 결제(Payment), 비디오 생성(Video)

#### 1.2 책임 (Responsibilities)

**Primary Responsibilities**:
1. **회원가입**: 이메일 중복 확인, 비밀번호 해싱, 사용자 생성, 초기 크레딧 할당
2. **로그인**: 인증 정보 검증, JWT 토큰 발급 (Access + Refresh)
3. **로그아웃**: 토큰 무효화 (Redis 블랙리스트)
4. **토큰 갱신**: Refresh Token으로 새 Access Token 발급
5. **권한 검증**: 요청 토큰 검증, 사용자 정보 추출

**Secondary Responsibilities**:
- 비밀번호 정책 검증 (최소 8자, 특수문자 포함)
- 이메일 형식 검증
- Rate limiting (로그인 시도)

#### 1.3 제공 인터페이스 (Public API)

```python
class AuthService:
    # 회원가입
    async def signup(email: str, password: str, name: str) -> SignupResponse

    # 로그인
    async def login(email: str, password: str) -> LoginResponse

    # 로그아웃
    async def logout(user_id: UUID, refresh_token: str) -> LogoutResponse

    # 토큰 갱신
    async def refresh_token(refresh_token: str) -> RefreshResponse

    # 토큰 검증
    async def verify_token(token: str) -> TokenPayload

    # 권한 확인
    async def check_permission(user_id: UUID, required_role: str) -> bool
```

#### 1.4 내부 의존성

**직접 의존**:
- `Users` DB 테이블 (사용자 저장소)
- `bcrypt` 라이브러리 (비밀번호 해싱)
- `PyJWT` 라이브러리 (JWT 생성/검증)
- `Redis` (토큰 블랙리스트, 세션)

**간접 의존** (다른 모듈 호출):
- 없음 (완전 독립)

#### 1.5 데이터 구조

**주요 엔티티**:
```sql
-- Users 테이블 (DB에서 읽음)
Users:
  - id (UUID)
  - email (string, unique)
  - password_hash (string)
  - role (enum: user, admin)
  - status (enum: active, suspended, deleted)
  - created_at, updated_at
```

**In-Memory 구조**:
```python
# JWT Payload
class TokenPayload:
    user_id: UUID
    email: str
    role: str
    exp: int
    iat: int

# 회원가입 요청
class SignupRequest:
    email: str
    password: str
    name: str

# 회원가입 응답
class SignupResponse:
    user: User
    tokens: {access_token, refresh_token, token_type, expires_in}
```

#### 1.6 에러 처리

**경계 에러** (Auth 모듈이 처리):
- `InvalidCredentials` (401): 잘못된 이메일/비밀번호
- `UserAlreadyExists` (409): 이미 가입된 이메일
- `InvalidToken` (401): 유효하지 않은/만료된 토큰
- `ValidationError` (422): 비밀번호 정책 위반

**전파 에러**:
- DB 연결 에러 → Router에서 500으로 반환

#### 1.7 주요 설계 결정

| 결정 | 이유 | Trade-off |
|------|------|-----------|
| JWT (stateless) | 수평 확장 용이, 마이크로서비스 친화적 | Redis 의존성 추가 (블랙리스트) |
| Access + Refresh 토큰 분리 | 보안 강화 (Access 토큰 짧은 유효기간) | 클라이언트 복잡도 증가 |
| bcrypt 해싱 | 업계 표준, 강력한 보안 | 느린 해싱 (보안과 성능 트레이드) |
| 세션은 Redis (메모리) | 빠른 조회, 임시 데이터 | 서버 재시작 시 세션 손실 (허용 가능) |

---

### 2. Video Generation Module (video)

#### 2.1 모듈 개요

**목적**: 비디오 생성 요청 조율, 외부 API 호출, 결과 추적
**범위**: 비디오 생성 요청, 상태 조회, 결과 반환, 에러 처리
**범위 외**: 크레딧 차감(Credit), 외부 API 구현 상세(별도 레이어)

#### 2.2 책임 (Responsibilities)

**Primary Responsibilities**:
1. **비디오 생성 요청**: 요청 검증, 크레딧 확인, 외부 API 호출, DB 저장
2. **상태 추적**: 외부 API 상태 폴링, DB 업데이트
3. **결과 반환**: 생성된 비디오 URL 제공
4. **에러 복구**: API 실패 시 크레딧 복원, 작업 상태 업데이트

**Secondary Responsibilities**:
- 프롬프트 길이/형식 검증
- 모델 가용성 확인
- 비디오 메타데이터 저장
- 생성 시간 예측

#### 2.3 제공 인터페이스

```python
class VideoService:
    # 비디오 생성 요청
    async def request_generation(
        user_id: UUID,
        prompt: str,
        model: str,
        duration: int = 5,
        resolution: str = "1080p"
    ) -> GenerationResponse

    # 작업 상태 조회
    async def get_job_status(job_id: UUID, user_id: UUID) -> JobStatusResponse

    # 사용자의 비디오 목록
    async def list_videos(user_id: UUID, page: int = 1) -> PaginatedResponse

    # 비디오 결과 조회
    async def get_result(job_id: UUID, user_id: UUID) -> ResultResponse

    # 상태 동기화 (폴링 또는 웹훅에서 호출)
    async def sync_job_status(job_id: UUID) -> None
```

#### 2.4 내부 의존성

**직접 의존**:
- `VideoJobs` DB 테이블 (작업 저장소)
- `ApiModels` DB 테이블 (모델 메타데이터)
- `CreditService` (크레딧 차감, 복원)
- `VideoProviders` (Google Veo, OpenAI Sora 통합)
- `httpx` (외부 API HTTP 호출)
- `Redis` (작업 캐시)

**간접 의존**:
- `AuthService` (사용자 검증은 Router에서 처리)

#### 2.5 데이터 구조

**주요 엔티티**:
```sql
-- VideoJobs 테이블
VideoJobs:
  - id (UUID, PK)
  - user_id (UUID, FK)
  - model_id (UUID, FK)
  - prompt (text)
  - status (enum: pending, processing, completed, failed)
  - estimated_credits (integer)
  - actual_credits_used (integer, nullable)
  - external_job_id (string, nullable) -- API 제공자 ID
  - output_url (string, nullable)
  - error_code (string, nullable)
  - created_at, started_at, completed_at
```

**작업 상태 시스템**:
```
pending → processing → completed
   ↑                      ↓
   └─── failed ←──────────┘
        (with error_code)
```

#### 2.6 외부 API 통합

**통합 레이어 아키텍처**:
```python
# 공통 인터페이스
class BaseVideoProvider(ABC):
    async def generate_video(prompt: str, model: str, **kwargs) -> JobResponse
    async def get_status(job_id: str) -> StatusResponse
    async def cancel_job(job_id: str) -> None

# 구현체들
class GoogleVeoProvider(BaseVideoProvider):
    # Google Veo API 호출

class OpenAISoraProvider(BaseVideoProvider):
    # OpenAI Sora API 호출

# 팩토리 패턴
class VideoProviderFactory:
    @staticmethod
    def get_provider(model: str) -> BaseVideoProvider:
        if model.startswith("veo"):
            return GoogleVeoProvider(api_key=settings.GOOGLE_VEO_API_KEY)
        elif model.startswith("sora"):
            return OpenAISoraProvider(api_key=settings.OPENAI_API_KEY)
```

#### 2.7 에러 처리

**경계 에러** (Video 모듈 처리):
- `InvalidModel` (400): 지원하지 않는 모델
- `ValidationError` (422): 프롬프트 길이 초과
- `InsufficientCredits` (402): 크레딧 부족 (CreditService에서)
- `ExternalAPIError` (500): 외부 API 실패 (재시도 후)
- `VideoGenerationFailed` (500): 최종 실패

**에러 복구 메커니즘**:
```
1. API 호출 실패 (Timeout/Network)
   → 지수 백오프로 3회 재시도
   → 계속 실패 → 크레딧 복원 → 상태를 'failed'로 설정

2. 부분 지급 (크레딧 차감 후 API 실패)
   → VideoService 내에서 트랜잭션 처리
   → 크레딧 자동 복원 (CreditService.restore)

3. 생성 완료 후 메타데이터 저장 실패
   → API 결과는 임시 저장 (Redis)
   → 재시도: 10초마다 5회
```

#### 2.8 주요 설계 결정

| 결정 | 이유 | Trade-off |
|------|------|-----------|
| 폴링 방식 | 구현 단순, 초기 단계 적합 | 실시간성 낮음, API 호출 증가 |
| 공통 인터페이스 + 팩토리 | 새 모델 추가 용이 | 약간의 추상화 오버헤드 |
| 지수 백오프 재시도 | 외부 API 일시적 오류 대응 | 최대 지연 시간 증가 |
| 작업별 크레딧 사전 차감 | 잔액 부족 시 즉시 거부 | 실패 시 환불 로직 필요 |

---

### 3. Credit Management Module (credit)

#### 3.1 모듈 개요

**목적**: 사용자 크레딧 잔액 관리, 거래 추적
**범위**: 잔액 조회, 차감, 충전, 거래 내역 조회
**범위 외**: 결제 처리(Payment), 환불 정책(Payment)

#### 3.2 책임 (Responsibilities)

**Primary Responsibilities**:
1. **잔액 조회**: 사용자의 현재 크레딧 반환
2. **크레딧 차감**: 비디오 생성 시 크레딧 차감 (원자성 보장)
3. **크레딧 충전**: 결제 완료 시 크레딧 추가
4. **거래 추적**: 모든 크레딧 변동 기록 (감시 용도)
5. **잔액 복원**: 작업 실패 시 차감된 크레딧 반환

**Secondary Responsibilities**:
- 동시성 제어 (같은 사용자의 동시 요청)
- 거래 내역 페이지네이션

#### 3.3 제공 인터페이스

```python
class CreditService:
    # 크레딧 조회
    async def get_balance(user_id: UUID) -> BalanceResponse

    # 크레딧 차감
    async def deduct_credit(
        user_id: UUID,
        amount: int,
        reference_id: str,  # job_id
        reference_type: str  # "video_job"
    ) -> TransactionResponse

    # 크레딧 복원
    async def restore_credit(
        user_id: UUID,
        amount: int,
        original_transaction_id: UUID,
        reason: str
    ) -> TransactionResponse

    # 크레딧 충전 (Payment에서 호출)
    async def add_credit(
        user_id: UUID,
        amount: int,
        reference_id: str,  # payment_id
        reference_type: str  # "payment"
    ) -> TransactionResponse

    # 거래 내역 조회
    async def list_transactions(
        user_id: UUID,
        page: int = 1,
        transaction_type: str = "all"
    ) -> PaginatedTransactionResponse
```

#### 3.4 내부 의존성

**직접 의존**:
- `Credits` DB 테이블 (잔액)
- `Transactions` DB 테이블 (거래 기록)
- PostgreSQL 트랜잭션 제어

**간접 의존**:
- 없음 (다른 모듈이 이 모듈을 호출함)

#### 3.5 데이터 구조

**주요 엔티티**:
```sql
-- Credits 테이블 (잔액, 1:1 관계)
Credits:
  - id (UUID, PK)
  - user_id (UUID, PK, FK) -- UNIQUE
  - total_balance (bigint) -- 총 잔액
  - available_balance (bigint) -- 사용 가능
  - reserved_balance (bigint) -- 예약됨 (진행 중 작업)
  - created_at, updated_at
  - CHECK: total_balance = available_balance + reserved_balance

-- Transactions 테이블 (거래 기록, 불변)
Transactions:
  - id (UUID, PK)
  - user_id (UUID, FK)
  - transaction_type (enum: purchase, use, refund, adjustment)
  - amount (bigint) -- 양수
  - previous_balance (bigint)
  - new_balance (bigint)
  - reference_id (string) -- job_id, payment_id
  - reference_type (string) -- video_job, payment, admin_adjustment
  - created_at (TIMESTAMPTZ, immutable)
```

#### 3.6 동시성 제어

**문제**: 같은 사용자의 동시 크레딧 차감 요청
```
User A가 크레딧 100을 가진 상태
동시 요청 1: 비디오 생성 (50 차감)
동시 요청 2: 비디오 생성 (50 차감)
→ 위험: 둘 다 성공하면 -50 상태 (오버드래프트)
```

**해결책: 명시적 행 잠금**:
```python
async def deduct_credit(user_id: UUID, amount: int, ...):
    async with db.transaction(isolation_level="SERIALIZABLE"):
        # 1. 행 잠금 (SELECT FOR UPDATE)
        credit = await db.query(
            "SELECT * FROM credits WHERE user_id = ? FOR UPDATE",
            user_id
        )

        # 2. 잔액 확인
        if credit.available_balance < amount:
            raise InsufficientCreditError()

        # 3. 차감 (원자적)
        new_balance = credit.available_balance - amount
        await db.update_credits(user_id, available_balance=new_balance)

        # 4. 거래 기록
        await db.insert_transaction(
            user_id=user_id,
            amount=amount,
            previous_balance=credit.available_balance,
            new_balance=new_balance,
            ...
        )

        return transaction
```

**PostgreSQL 설정**:
```sql
-- 트랜잭션 격리 레벨
SET TRANSACTION ISOLATION LEVEL SERIALIZABLE;

-- 타임아웃 설정
SET lock_timeout = '5 seconds';
SET statement_timeout = '30 seconds';
```

#### 3.7 에러 처리

**경계 에러** (Credit 모듈 처리):
- `InsufficientCreditError` (402): 크레딧 부족
- `TransactionNotFound` (404): 거래 기록 없음
- `OperationConflict` (409): 동시성 이슈 (타임아웃)

**전파 에러**:
- DB 에러 → 상위 모듈에서 500으로 반환

#### 3.8 주요 설계 결정

| 결정 | 이유 | Trade-off |
|------|------|-----------|
| SERIALIZABLE 격리 레벨 | 동시성 안전 보장 | 성능 저하 가능 (그러나 크레딧은 핫데이터 아님) |
| available + reserved 구분 | 진행 중 작업의 크레딧 보호 | 복잡도 증가 |
| Transactions 불변 | 감시/규정 준수, 충돌 감지 | 삭제 불가 (저장공간 증가) |
| 센트 단위 저장 (정수) | 부동소수점 연산 오차 방지 | 클라이언트에서 환전 필요 |

---

### 4. Payment Module (payment)

#### 4.1 모듈 개요

**목적**: 결제 처리, 크레딧 충전
**범위**: 결제 요청, 결제 이력 조회, 환불 처리
**범위 외**: 크레딧 관리(Credit), 환율 설정(관리자가 설정)

#### 4.2 책임 (Responsibilities)

**Primary Responsibilities**:
1. **결제 요청**: 결제 게이트웨이 호출, 결제 기록 생성
2. **결제 완료**: Webhook 수신, 크레딧 충전, 거래 기록
3. **결제 취소**: 환불 처리, 크레딧 차감
4. **이력 조회**: 사용자의 결제 내역 반환

**Secondary Responsibilities**:
- 환율 적용 (USD → Credits)
- 결제 상태 추적
- 환불 가능 여부 검증

#### 4.3 제공 인터페이스

```python
class PaymentService:
    # 결제 요청
    async def request_payment(
        user_id: UUID,
        amount: float,  # USD
        payment_method: str,  # "card", "paypal"
        payment_details: dict
    ) -> PaymentInitResponse

    # 결제 완료 처리 (Webhook)
    async def handle_webhook(
        provider: str,  # "stripe", "paypal"
        webhook_data: dict
    ) -> None

    # 결제 취소
    async def cancel_payment(
        user_id: UUID,
        payment_id: UUID,
        reason: str
    ) -> CancelResponse

    # 결제 이력 조회
    async def list_payments(
        user_id: UUID,
        page: int = 1,
        status: str = "all"
    ) -> PaginatedPaymentResponse
```

#### 4.4 내부 의존성

**직接 의존**:
- `Payments` DB 테이블
- `PaymentGateway` (Stripe, PayPal 등)
- `CreditService` (크레딧 충전)
- `httpx` (웹훅 리토라이)

**간접 의존**:
- `AuthService` (사용자 검증은 Router에서)

#### 4.5 데이터 구조

**주요 엔티티**:
```sql
-- Payments 테이블
Payments:
  - id (UUID, PK)
  - user_id (UUID, FK)
  - amount_cents (bigint) -- USD를 센트로
  - currency (varchar) -- "USD"
  - status (enum: pending, processing, completed, failed, refunded, cancelled)
  - external_payment_id (string) -- stripe_id, paypal_id
  - payment_gateway (string) -- "stripe", "paypal"
  - credits_purchased (bigint)
  - created_at, processed_at, completed_at
```

**결제 상태 흐름**:
```
pending → processing → completed
   ↓                       ↓
   ├─ failed ─────────────┘
   └─ cancelled

completed → refunded (취소 시)
```

#### 4.6 결제 흐름 상세

**흐름 1: 결제 초기화**:
```python
1. request_payment(user_id, amount) 호출
2. Payments 레코드 생성 (status='pending')
3. 결제 게이트웨이에 요청 (Stripe API)
4. 클라이언트에게 결제 URL 반환
5. 클라이언트가 결제 페이지에서 결제 완료
```

**흐름 2: Webhook 수신**:
```python
1. 결제 게이트웨이에서 webhook 호출
   POST /v1/payments/webhook {
     "event": "payment.succeeded",
     "payment_id": "stripe_pi_123",
     "amount": 1000  // cents
   }

2. handle_webhook() 호출
   2-1. 결제 검증 (서명 확인)
   2-2. Payments.status = 'completed'로 업데이트
   2-3. CreditService.add_credit() 호출
   2-4. Transactions 레코드 생성
   2-5. 성공 응답 (200)

3. Webhook 재시도
   - 만약 응답 실패 → 게이트웨이가 재시도 (최대 5회)
```

**흐름 3: 환불**:
```python
1. cancel_payment(payment_id, reason) 호출
2. 조건 확인:
   - 결제 완료 후 24시간 이내
   - 상태가 'completed'
3. 환불 요청:
   - Stripe.refund(external_payment_id)
3. 크레딧 복원:
   - CreditService.restore_credit(user_id, credits_purchased)
4. 상태 업데이트:
   - Payments.status = 'refunded'
```

#### 4.7 에러 처리

**경계 에러** (Payment 모듈 처리):
- `PaymentFailed` (402): 결제 게이트웨이 거부
- `ValidationError` (422): 금액 유효성 (최소 $5)
- `CancellationNotAllowed` (400): 24시간 경과
- `PaymentNotFound` (404): 결제 기록 없음

**에러 복구**:
```python
# 1. Webhook 처리 중 실패
if handle_webhook() raises Exception:
    # 게이트웨이가 재시도 (최대 5회, 지수 백오프)

# 2. 크레딧 충전 실패 (CreditService 오류)
if add_credit() fails:
    # 결제 상태는 'pending'으로 유지
    # Admin이 수동 조사
    # 로그: payment_id, user_id, error_details

# 3. 환불 실패
if refund() fails:
    # 상태를 'refund_failed'로 설정
    # Admin 개입 필요
```

#### 4.8 주요 설계 결정

| 결정 | 이유 | Trade-off |
|------|------|-----------|
| 외부 결제 게이트웨이 | PCI-DSS 준수, 보안 | 의존성 추가, API 호출 비용 |
| Webhook 비동기 처리 | 게이트웨이 응답 시간 단축 | 재시도 로직 복잡 |
| 24시간 환불 제한 | 사기 방지, 운영 단순화 | 사용자 불편 |
| USD → Credits 환율 | 유연성, 수익 조정 가능 | 환율 변동 관리 필요 |

---

### 5. Admin Module (admin)

#### 5.1 모듈 개요

**목적**: 관리자 전용 사용자/결제/크레딧 관리
**범위**: 회원 CRUD, 크레딧 직접 조정, 결제 내역 조회
**범위 외**: 시스템 설정(별도 관리자 패널)

#### 5.2 책임 (Responsibilities)

**Primary Responsibilities**:
1. **회원 관리**: 조회, 정보 수정, 상태 변경 (활성/중단/삭제)
2. **크레딧 조정**: 직접 크레딧 추가/차감 (환불, 보상용)
3. **결제 관리**: 전체 결제 내역 조회, 환불 처리
4. **감시 로깅**: 모든 관리 작업 기록

**Secondary Responsibilities**:
- 사용자 통계 (비디오 생성 수, 총 지출 등)
- 필터링/검색 (이메일, 역할 등)
- 페이지네이션

#### 5.3 제공 인터페이스

```python
class AdminService:
    # 회원 목록
    async def list_users(
        page: int = 1,
        role: str = "all",
        search: str = ""
    ) -> PaginatedUserResponse

    # 회원 상세
    async def get_user_detail(user_id: UUID) -> UserDetailResponse

    # 회원 정보 수정
    async def update_user(
        user_id: UUID,
        name: str = None,
        role: str = None,
        status: str = None
    ) -> UserResponse

    # 회원 삭제
    async def delete_user(user_id: UUID) -> None

    # 크레딧 조정
    async def adjust_credits(
        user_id: UUID,
        amount: int,
        operation: str,  # "add", "deduct"
        reason: str
    ) -> AdjustmentResponse

    # 결제 목록 (전체)
    async def list_all_payments(
        page: int = 1,
        status: str = "all",
        user_id: UUID = None
    ) -> PaginatedPaymentResponse

    # 결제 환불 처리
    async def refund_payment(
        payment_id: UUID,
        reason: str
    ) -> RefundResponse
```

#### 5.4 내부 의존성

**직접 의존**:
- `Users` DB 테이블 (회원)
- `Credits` DB 테이블 (크레딧)
- `Payments` DB 테이블 (결제)
- `AuditLogs` DB 테이블 (감시 로깅)
- `CreditService` (크레딧 조정)
- `PaymentService` (환불 처리)

**간접 의존**:
- `AuthService` (Admin 권한 검증은 Router에서)

#### 5.5 데이터 구조

**주요 엔티티**:
```sql
-- AuditLogs 테이블 (이미 DB에 정의됨)
AuditLogs:
  - id (BIGSERIAL, PK)
  - actor_id (UUID) -- Admin 사용자
  - action (varchar) -- "update_user", "adjust_credits", "refund_payment"
  - resource_type (varchar) -- "user", "credit", "payment"
  - resource_id (varchar)
  - old_values (jsonb) -- 변경 전
  - new_values (jsonb) -- 변경 후
  - created_at (TIMESTAMPTZ)
```

**응답 구조**:
```python
class UserDetailResponse:
    user: {id, email, name, role, status, created_at, last_login}
    credits: {balance, reserved, available, total_charged, total_spent}
    stats: {
        total_videos: int,
        total_payments: int,
        total_payment_amount: float,
        video_breakdown: {model_name: count}  # 모델별 생성 건수
    }
```

#### 5.6 감시 로깅

**기록 대상**:
```python
# 1. 회원 정보 수정
AUDIT.log({
    action: "update_user",
    actor_id: admin_user_id,
    resource_id: user_id,
    old_values: {role: "user", status: "active"},
    new_values: {role: "admin", status: "active"}
})

# 2. 크레딧 조정
AUDIT.log({
    action: "adjust_credits",
    actor_id: admin_user_id,
    resource_id: user_id,
    old_values: {balance: 1000},
    new_values: {balance: 1500},
    reason: "Customer compensation"
})

# 3. 결제 환불
AUDIT.log({
    action: "refund_payment",
    actor_id: admin_user_id,
    resource_id: payment_id,
    old_values: {status: "completed"},
    new_values: {status: "refunded"},
    reason: "Fraudulent transaction"
})
```

#### 5.7 보안 고려사항

**접근 제어**:
```python
# Router에서 수행 (Admin 모듈은 신뢰)
async def list_users(user: User = Depends(get_current_user)):
    if user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin required")
    return admin_service.list_users()
```

**감사 흔적**:
- 모든 관리 작업은 AuditLogs에 기록
- old_values, new_values 저장 (어떤 것이 변경되었는지 추적)

**IP 화이트리스트** (선택적):
```python
# 설정: ADMIN_IP_WHITELIST = ["192.168.1.0/24", ...]
# Router에서 클라이언트 IP 확인
```

#### 5.8 에러 처리

**경계 에러** (Admin 모듈 처리):
- `UserNotFound` (404): 사용자 없음
- `PaymentNotFound` (404): 결제 없음
- `DeletionNotAllowed` (409): 진행 중 작업 존재 (삭제 불가)
- `RefundNotAllowed` (400): 24시간 경과 등

**특수 에러**:
```python
# 크레딧 차감 시 불충분
if operation == "deduct" and current_balance < amount:
    raise InsufficientCreditError(
        message="Cannot deduct credits: insufficient balance",
        current_balance=current_balance,
        required_amount=amount
    )
```

#### 5.9 주요 설계 결정

| 결정 | 이유 | Trade-off |
|------|------|-----------|
| 별도 모듈로 분리 | 권한 관리 명확화, 기능 집중 | 코드 중복 가능성 (공통 로직 추출 필요) |
| AuditLogs 기록 필수 | 규정 준수, 감사 추적 | 로그 저장공간 증가 |
| 크레딧 직접 조정 | 운영 유연성 (환불, 보상) | 데이터 정합성 위험 (조정 이유 기록 필수) |

---

## 모듈 간 의존성 관계

### 2.1 의존성 그래프 (Dependency Graph)

```
                    ┌─────────────┐
                    │  Router     │
                    │  (FastAPI)  │
                    └──────┬──────┘
                           │
        ┌──────────────────┼──────────────────┐
        │                  │                  │
        ▼                  ▼                  ▼
    ┌────────────┐    ┌─────────┐    ┌──────────────┐
    │ AuthRouter │    │VideoRouter  │PaymentRouter  │
    └────────────┘    └─────────┘    └──────────────┘
        │                  │                  │
        │                  │                  │
        ▼                  ▼                  ▼
    ┌──────────────┐  ┌──────────────┐  ┌──────────────┐
    │ AuthService  │  │VideoService  │  │PaymentService│
    └──────────────┘  └───────┬──────┘  └───────┬──────┘
                               │                 │
                               ▼                 ▼
                            ┌────────────────────────┐
                            │  CreditService        │
                            │  (의존성 집중점)      │
                            └────────────────────────┘

    AdminRouter → AdminService
                  ├─→ Users/Credits/Payments 테이블
                  ├─→ CreditService
                  └─→ PaymentService
```

### 2.2 의존성 매트릭스

| 의존자 | 의존 대상 | 호출 이유 | 호출 빈도 |
|--------|----------|----------|----------|
| VideoService | CreditService | 크레딧 확인/차감/복원 | 매 생성 요청 |
| PaymentService | CreditService | 크레딧 충전 | 결제 완료 시 |
| AdminService | CreditService | 크레딧 조정 | 관리자 요청 시 |
| AdminService | PaymentService | 결제 환불 | 관리자 요청 시 |
| **역방향 의존 없음** | - | - | - |

### 2.3 순환 의존성 분석

**확인 결과**: ✅ 순환 의존성 없음

- Auth → ❌ 다른 모듈에 의존하지 않음 (독립)
- Video → Credit (한 방향)
- Credit → ❌ 다른 모듈에 의존하지 않음
- Payment → Credit (한 방향)
- Admin → Credit, Payment (한 방향)

**결론**: 모듈 간 의존성이 단방향이므로 순환 의존성 제거 불필요

### 2.4 의존성 강도 분석

| 의존성 | 강도 | 설명 |
|--------|------|------|
| Video → Credit | **높음** | 매 생성 요청마다 호출, 트랜잭션 포함 |
| Payment → Credit | **중간** | 결제 완료 시만 호출, 비동기 가능 |
| Admin → Credit/Payment | **낮음** | 관리자 수동 작업 시만, 빈도 낮음 |
| Video → VideoProviders | **높음** | 매번 외부 API 호출 |
| Auth → (없음) | **독립** | 다른 모듈 호출 안 함 |

---

## 모듈 내 계층 구조

### 3.1 계층 아키텍처 개요

각 모듈은 다음 3계층으로 구성:

```
┌─────────────────────────┐
│   API Layer (Router)    │  ← HTTP 요청/응답
├─────────────────────────┤
│  Service Layer          │  ← 비즈니스 로직
├─────────────────────────┤
│  Data Layer (Repository)│  ← DB 접근
└─────────────────────────┘
```

### 3.2 Authentication Module 계층 구조

```
AuthRouter
├── POST /auth/signup
├── POST /auth/login
├── POST /auth/logout
└── POST /auth/refresh

    ↓

AuthService
├── signup(email, password, name)
│   ├── validate_email()
│   ├── hash_password(password)
│   ├── create_user(email, password_hash)
│   ├── assign_initial_credits(user_id)
│   └── issue_tokens(user_id)
│
├── login(email, password)
│   ├── find_user_by_email(email)
│   ├── verify_password(password, hash)
│   └── issue_tokens(user_id)
│
├── logout(user_id, refresh_token)
│   └── blacklist_token(refresh_token)
│
├── refresh_token(refresh_token)
│   ├── verify_token(refresh_token)
│   └── issue_new_access_token(user_id)
│
└── verify_token(token) → TokenPayload

    ↓

UserRepository (Data Layer)
├── find_by_email(email): User
├── find_by_id(user_id): User
├── create(email, password_hash, ...): User
└── update(user_id, fields): User

Database
└── Users, Redis (토큰 블랙리스트)
```

**계층 책임**:
- **Router**: 요청 검증, 응답 형식화
- **Service**: 비즈니스 로직, 트랜잭션 관리
- **Repository**: 단순 CRUD, ORM 호출

### 3.3 Video Module 계층 구조

```
VideoRouter
├── POST /videos/generate
├── GET /videos/{job_id}
├── GET /videos/{job_id}/result
└── GET /videos

    ↓

VideoService
├── request_generation(...)
│   ├── validate_prompt(prompt)
│   ├── check_model_availability(model)
│   ├── estimate_cost(model, duration, resolution)
│   ├── deduct_credit(...) [CreditService 호출]
│   ├── call_provider(model, prompt)
│   └── create_job_record(...)
│
├── get_job_status(job_id, user_id)
│   ├── check_ownership(job_id, user_id)
│   └── fetch_job_status(...)
│
├── sync_job_status(job_id)
│   ├── get_external_status(job_id)
│   ├── update_job_record(...)
│   └── on_completion: copy_to_cdn(...)
│
└── get_result(job_id, user_id) → ResultResponse

    ↓

VideoJobRepository
├── create(user_id, model_id, ...): VideoJob
├── find_by_id(job_id): VideoJob
├── update_status(job_id, status, ...): void
├── list_by_user(user_id, page): [VideoJob]
└── find_by_external_id(external_id): VideoJob

VideoProviderFactory
├── get_provider(model: str): BaseVideoProvider
└── call_generate(provider, prompt, ...): {generation_id, status}

Database
└── VideoJobs, ApiModels
```

### 3.4 Credit Module 계층 구조

```
CreditRouter
├── GET /credits/balance
└── GET /credits/transactions

    ↓

CreditService
├── get_balance(user_id) → {balance, available, reserved}
│
├── deduct_credit(user_id, amount, reference_id)
│   ├── acquire_lock(user_id) [행 잠금]
│   ├── check_sufficient_balance(...)
│   ├── update_balance(...) [원자적]
│   └── record_transaction(...)
│
├── restore_credit(user_id, amount, original_txn_id)
│   └── [deduct와 동일한 잠금 + 거래 기록]
│
├── add_credit(user_id, amount, reference_id)
│   └── [deduct와 동일한 구조]
│
└── list_transactions(user_id, page, type)

    ↓

CreditRepository
├── get_credit(user_id): Credit
├── update_balance(user_id, new_balance): void
└── create_transaction(...): Transaction

TransactionRepository
├── create(user_id, type, amount, ...): Transaction
└── find_by_user(user_id, page): [Transaction]

Database
└── Credits, Transactions (트랜잭션 제어)
```

### 3.5 Payment Module 계층 구조

```
PaymentRouter
├── POST /payments/charge
├── POST /payments/webhook
├── GET /payments/history
└── POST /payments/cancel

    ↓

PaymentService
├── request_payment(user_id, amount, ...)
│   ├── validate_amount(amount)
│   ├── create_payment_record(status='pending')
│   ├── call_payment_gateway(...)
│   └── return payment_url
│
├── handle_webhook(provider, webhook_data)
│   ├── verify_signature(webhook_data) [보안]
│   ├── find_payment_by_external_id(...)
│   ├── update_payment_status(status='completed')
│   ├── add_credit(...) [CreditService 호출]
│   └── record_transaction(...)
│
├── cancel_payment(user_id, payment_id, reason)
│   ├── check_cancellation_eligible(...)
│   ├── refund_via_gateway(...)
│   ├── restore_credit(...) [CreditService 호출]
│   └── update_payment_status(status='refunded')
│
└── list_payments(user_id, page, status)

    ↓

PaymentRepository
├── create(user_id, amount, ...): Payment
├── find_by_id(payment_id): Payment
├── find_by_external_id(external_id): Payment
├── update_status(payment_id, status): void
└── list_by_user(user_id, page): [Payment]

PaymentGateway (외부 서비스 래퍼)
├── request_charge(...): ChargeResponse
├── verify_webhook_signature(...): bool
└── refund(...): RefundResponse

Database
└── Payments
```

### 3.6 Admin Module 계층 구조

```
AdminRouter
├── GET /admin/users
├── GET /admin/users/{id}
├── PATCH /admin/users/{id}
├── DELETE /admin/users/{id}
├── POST /admin/credits/adjust
├── GET /admin/payments
└── POST /admin/payments/{id}/refund

    ↓

AdminService
├── list_users(page, role, search)
│   └── fetch_users_with_stats(...)
│
├── get_user_detail(user_id)
│   ├── fetch_user(...)
│   ├── fetch_credits(...)
│   ├── fetch_stats(...)
│   └── fetch_recent_activity(...)
│
├── update_user(user_id, fields)
│   ├── validate_role(role)
│   ├── update_user_record(...)
│   └── audit_log(action='update_user', ...)
│
├── delete_user(user_id)
│   ├── check_no_pending_jobs(user_id)
│   ├── soft_delete(user_id)
│   └── audit_log(action='delete_user', ...)
│
├── adjust_credits(user_id, amount, operation, reason)
│   ├── adjust_credit(...) [CreditService 호출]
│   ├── audit_log(action='adjust_credits', ...)
│
├── list_all_payments(page, status, user_id)
│
└── refund_payment(payment_id, reason)
    ├── cancel_payment(...) [PaymentService 호출]
    └── audit_log(action='refund_payment', ...)

    ↓

UserRepository, CreditRepository, PaymentRepository

AuditLogRepository
└── create(actor_id, action, resource_type, old_values, new_values)

Database
└── Users, Credits, Payments, AuditLogs
```

---

## 모듈 간 통신 패턴

### 4.1 동기 호출 (Synchronous Call)

#### 패턴 1: VideoService → CreditService

```python
# VideoService.request_generation()

async def request_generation(self, user_id, prompt, model, ...):
    # 1. 크레딧 비용 계산
    estimated_cost = self.estimate_cost(model, duration, resolution)

    # 2. CreditService 호출 (동기)
    try:
        deduction = await credit_service.deduct_credit(
            user_id=user_id,
            amount=estimated_cost,
            reference_id=None,  # job_id는 아직 없음
            reference_type="video_job"
        )
    except InsufficientCreditError as e:
        # 즉시 사용자에게 반환 (402 Payment Required)
        raise

    # 3. 외부 API 호출 (크레딧 차감 후)
    try:
        result = await provider.generate_video(prompt, model)
    except Exception as e:
        # API 실패 → 크레딧 복원
        await credit_service.restore_credit(
            user_id=user_id,
            amount=estimated_cost,
            original_transaction_id=deduction.id,
            reason=f"API failure: {str(e)}"
        )
        raise VideoGenerationFailedError()

    # 4. DB에 작업 저장
    job = await video_repo.create(
        user_id=user_id,
        model_id=model_id,
        prompt=prompt,
        estimated_credits=estimated_cost,
        external_job_id=result.generation_id,
        ...
    )

    # 5. 거래 ID 업데이트
    await credit_service.link_transaction_to_job(
        transaction_id=deduction.id,
        job_id=job.id
    )

    return GenerationResponse(job_id=job.id, ...)
```

**호출 시점**: 비디오 생성 요청 시
**블로킹**: 예 (API 호출 대기)
**트랜잭션**: PostgreSQL 트랜잭션으로 보호

#### 패턴 2: PaymentService → CreditService

```python
# PaymentService.handle_webhook()

async def handle_webhook(self, provider, webhook_data):
    # 1. 서명 검증
    if not verify_signature(webhook_data):
        raise UnauthorizedError()

    # 2. 결제 기록 조회
    payment = await payment_repo.find_by_external_id(
        webhook_data['external_payment_id']
    )

    # 3. 크레딧 충전 (동기)
    try:
        credit_transaction = await credit_service.add_credit(
            user_id=payment.user_id,
            amount=payment.credits_purchased,
            reference_id=payment.id,
            reference_type="payment"
        )
    except Exception as e:
        # 크레딧 충전 실패
        # → 결제는 성공했으나 크레딧 미충전
        # → Admin 개입 필요
        await payment_repo.update_status(
            payment.id,
            status='completed_pending_credits'  # 특수 상태
        )
        logger.error(f"Payment {payment.id}: credit add failed: {e}")
        raise

    # 4. 결제 상태 업데이트
    await payment_repo.update_status(payment.id, status='completed')

    return {"status": "success"}
```

**호출 시점**: Webhook 수신 시
**블로킹**: 예 (트랜잭션 완료 대기)
**재시도**: Webhook 재시도는 게이트웨이에서 담당

#### 패턴 3: AdminService → CreditService/PaymentService

```python
# AdminService.adjust_credits()

async def adjust_credits(self, user_id, amount, operation, reason, admin_id):
    # 1. 권한 확인 (Router에서 이미 수행)

    # 2. 크레딧 조정
    if operation == "add":
        txn = await credit_service.add_credit(
            user_id=user_id,
            amount=amount,
            reference_id=None,
            reference_type="admin_adjustment"
        )
    elif operation == "deduct":
        txn = await credit_service.deduct_credit(
            user_id=user_id,
            amount=amount,
            reference_id=None,
            reference_type="admin_adjustment"
        )

    # 3. 감시 로깅
    await audit_repo.create(
        actor_id=admin_id,
        action="adjust_credits",
        resource_type="credit",
        resource_id=user_id,
        old_values={"balance": old_balance},
        new_values={"balance": new_balance},
        extra_data={"reason": reason}
    )

    return AdjustmentResponse(...)
```

**호출 시점**: 관리자 요청 시
**빈도**: 낮음 (관리자 수동 작업)
**감시**: 모든 조정은 AuditLogs에 기록

### 4.2 비동기 호출 (Asynchronous Processing)

#### 패턴: VideoService 상태 동기화 (폴링)

```python
# 백그라운드 작업 (별도 스레드/태스크)

async def poll_video_status():
    """매 10초마다 처리 중인 모든 작업의 상태 확인"""
    while True:
        try:
            # 1. 처리 중인 작업 조회
            jobs = await video_repo.find_by_status('processing')

            for job in jobs:
                # 2. 외부 API에서 상태 조회
                try:
                    external_status = await provider.get_status(
                        job.external_job_id
                    )
                except Exception as e:
                    logger.warn(f"Status check failed for {job.id}: {e}")
                    continue

                # 3. 상태 업데이트
                if external_status.status == 'completed':
                    await video_repo.update(job.id, {
                        'status': 'completed',
                        'output_url': external_status.video_url,
                        'completed_at': now()
                    })
                    # 캐시 무효화
                    await redis.delete(f"job:{job.id}:status")

                elif external_status.status == 'failed':
                    await video_repo.update(job.id, {
                        'status': 'failed',
                        'error_code': external_status.error_code,
                        'completed_at': now()
                    })
                    # 크레딧 복원
                    await credit_service.restore_credit(
                        user_id=job.user_id,
                        amount=job.estimated_credits,
                        reason='Video generation failed'
                    )

        except Exception as e:
            logger.error(f"Polling error: {e}")

        await asyncio.sleep(10)  # 10초 대기
```

**호출 시점**: 백그라운드 태스크 (지속)
**블로킹**: 아니오 (비동기)
**에러 처리**: 재시도 로직 포함

### 4.3 이벤트 기반 통신 (향후)

```python
# 현재: Polling 방식
# 향후: Event-driven (Redis Pub/Sub 또는 메시지 큐)

# 예시 (구현 아님):
# VideoService가 완료 이벤트 발행
# → CreditService가 구독하여 최종 차감
# → 느슨한 결합, 확장성 향상
```

---

## 에러 처리 전략

### 5.1 에러 계층

```
┌─────────────────────────┐
│  Router Layer (API)     │ ← HTTP 상태 코드 결정
│  예: 401, 402, 422, 500 │
└────────────┬────────────┘
             │
┌────────────▼────────────┐
│  Service Layer (비즈니스)  │ ← 커스텀 예외 정의
│  예: InsufficientCredit  │
└────────────┬────────────┘
             │
┌────────────▼────────────┐
│  Data Layer (DB/External)│ ← DB/API 에러 포착
│  예: ConnectionError    │
└─────────────────────────┘
```

### 5.2 모듈별 에러 경계

#### Auth Module 에러

```python
# app/core/exceptions.py
class AuthException(BaseException):
    pass

class InvalidCredentialsError(AuthException):
    http_status = 401
    error_code = "INVALID_CREDENTIALS"
    message = "Invalid email or password"

class UserAlreadyExistsError(AuthException):
    http_status = 409
    error_code = "USER_ALREADY_EXISTS"
    message = "User with this email already exists"

class TokenExpiredError(AuthException):
    http_status = 401
    error_code = "TOKEN_EXPIRED"
    message = "Token has expired"

class PasswordValidationError(AuthException):
    http_status = 422
    error_code = "VALIDATION_ERROR"
    message = "Password must be at least 8 characters"

# Router에서 처리
@router.post("/auth/login")
async def login(req: LoginRequest):
    try:
        result = await auth_service.login(req.email, req.password)
        return result
    except InvalidCredentialsError as e:
        raise HTTPException(status_code=401, detail=e.message)
    except Exception as e:
        logger.error(f"Login error: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")
```

#### Video Module 에러

```python
class VideoException(BaseException):
    pass

class InvalidModelError(VideoException):
    http_status = 400
    error_code = "INVALID_MODEL"
    message = "Model not supported"

class ValidationError(VideoException):
    http_status = 422
    error_code = "VALIDATION_ERROR"
    message = "Request validation failed"

class ExternalAPIError(VideoException):
    http_status = 503
    error_code = "SERVICE_UNAVAILABLE"
    message = "External API temporarily unavailable"

    def __init__(self, provider: str, original_error: str):
        self.message = f"External API error ({provider}): {original_error}"

class VideoGenerationFailedError(VideoException):
    http_status = 500
    error_code = "VIDEO_GENERATION_FAILED"
    message = "Video generation failed"
```

#### Credit Module 에러

```python
class CreditException(BaseException):
    pass

class InsufficientCreditError(CreditException):
    http_status = 402  # Payment Required
    error_code = "INSUFFICIENT_CREDITS"
    message = "Insufficient credit balance"

    def __init__(self, required: int, available: int):
        self.message = f"Required: {required}, Available: {available}"
        self.details = {"required": required, "available": available}

class TransactionNotFoundError(CreditException):
    http_status = 404
    error_code = "NOT_FOUND"

class OperationConflictError(CreditException):
    http_status = 409
    error_code = "OPERATION_CONFLICT"
    message = "Concurrent operation detected, please retry"
```

#### Payment Module 에러

```python
class PaymentException(BaseException):
    pass

class PaymentFailedError(PaymentException):
    http_status = 402
    error_code = "PAYMENT_FAILED"
    message = "Payment declined by issuer"

    def __init__(self, decline_code: str = None):
        self.details = {"decline_code": decline_code}

class CancellationNotAllowedError(PaymentException):
    http_status = 400
    error_code = "CANCELLATION_NOT_ALLOWED"
    message = "Cannot cancel payment after 24 hours"
```

### 5.3 에러 전파 및 복구

#### 시나리오 1: 비디오 생성 중 크레딧 부족

```
VideoRouter.request_generation()
  → VideoService.request_generation()
     → CreditService.deduct_credit()
        → InsufficientCreditError
     (catch) ← 에러 전파
  (catch) ← 에러 처리
→ VideoRouter에서 HTTPException(402)로 변환
→ 클라이언트: {"error": "INSUFFICIENT_CREDITS", "available": 50, "required": 100}
```

#### 시나리오 2: 외부 API 실패 후 크레딧 복원

```
VideoService.request_generation()
  1. deduct_credit(100) ✓
  2. provider.generate_video() → TimeoutError
  3. (catch) restore_credit(100) ✓
  4. raise ExternalAPIError()
→ RouterError 처리
→ 사용자에게 500 반환
→ AuditLog: 크레딧 복원 기록
```

#### 시나리오 3: 결제 완료 후 크레딧 충전 실패

```
PaymentService.handle_webhook()
  1. verify_signature() ✓
  2. add_credit(1000) → DatabaseError
  3. (catch) update_payment(status='completed_pending_credits')
  4. logger.error() → 모니터링 시스템
→ Webhook 200 응답 (멱등성)
→ Admin: 수동으로 크레딧 충전 또는 환불 결정
```

### 5.4 전역 에러 핸들러

```python
# app/core/error_handler.py

@app.exception_handler(CustomException)
async def custom_exception_handler(request: Request, exc: CustomException):
    return JSONResponse(
        status_code=exc.http_status,
        content={
            "status": "error",
            "error": {
                "code": exc.error_code,
                "message": exc.message,
                "details": getattr(exc, 'details', None)
            },
            "meta": {
                "timestamp": datetime.utcnow().isoformat(),
                "request_id": request.headers.get("X-Request-ID")
            }
        }
    )

@app.exception_handler(Exception)
async def generic_exception_handler(request: Request, exc: Exception):
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={
            "status": "error",
            "error": {
                "code": "INTERNAL_ERROR",
                "message": "Internal server error"
            },
            "meta": {
                "timestamp": datetime.utcnow().isoformat(),
                "request_id": request.headers.get("X-Request-ID")
            }
        }
    )
```

---

## 확장성 분석

### 6.1 시나리오: 새로운 AI 모델 추가 (Anthropic Claude Video)

**영향도 분석**:

| 모듈 | 영향도 | 수정 사항 | 난이도 |
|------|--------|---------|--------|
| Auth | ❌ 없음 | - | - |
| Video | 🟡 낮음 | Provider 구현체 추가 | 낮음 |
| Credit | ❌ 없음 | - | - |
| Payment | ❌ 없음 | - | - |
| Admin | ❌ 없음 | - | - |
| DB | ❌ 없음 | ApiModels에 INSERT | 낮음 |

**구현 절차**:

```python
# 1. DB에 모델 추가
INSERT INTO api_models (provider, model_name, base_credits_per_minute)
VALUES ('anthropic', 'claude-video-1', 600);

# 2. Provider 구현체 추가
class AnthropicVideoProvider(BaseVideoProvider):
    async def generate_video(self, prompt: str, model: str, **kwargs):
        # Anthropic API 호출
        response = await self.client.video.generate(
            prompt=prompt,
            duration=kwargs.get('duration', 5)
        )
        return JobResponse(generation_id=response.id, ...)

    async def get_status(self, job_id: str):
        # 상태 조회
        ...

# 3. Factory에 등록
class VideoProviderFactory:
    @staticmethod
    def get_provider(model: str) -> BaseVideoProvider:
        if model.startswith("veo"):
            return GoogleVeoProvider(...)
        elif model.startswith("sora"):
            return OpenAISoraProvider(...)
        elif model.startswith("claude"):
            return AnthropicVideoProvider(...)  # ← 새로 추가
```

**영향도**: 매우 낮음 (Open/Closed Principle 준수)

### 6.2 시나리오: 프리미엄 사용자 도입 (Tier System)

**영향도 분석**:

| 모듈 | 영향도 | 수정 사항 | 난이도 |
|------|--------|---------|--------|
| Auth | 🟡 중간 | 회원가입 시 tier 설정 | 중간 |
| Video | 🟡 중간 | tier별 모델 접근 제한 | 중간 |
| Credit | ❌ 없음 | - | - |
| Payment | 🟡 중간 | tier별 환율 설정 | 중간 |
| Admin | 🟡 중간 | tier 관리 기능 추가 | 낮음 |
| DB | 🟡 중간 | users.tier 컬럼, api_models.min_tier | 낮음 |

**구현 절차**:

```sql
-- 1. 스키마 확장
ALTER TABLE users ADD COLUMN tier VARCHAR(20) DEFAULT 'free';
-- 'free', 'pro', 'premium'

ALTER TABLE api_models ADD COLUMN min_tier VARCHAR(20) DEFAULT 'free';
-- tier별 접근 제한

-- 2. Payment 서비스에서 tier별 환율 적용
credits_to_add = amount_usd * 100 * get_exchange_rate(user.tier)
-- free: 1.0, pro: 1.2, premium: 1.5

-- 3. VideoService에서 tier 확인
if user.tier < api_model.min_tier:
    raise ForbiddenError("Upgrade tier to use this model")
```

**영향도**: 중간 (여러 모듈 영향)

### 6.3 시나리오: 팀/조직 기능 추가

**영향도 분석**:

| 모듈 | 영향도 | 수정 사항 | 난이도 |
|------|--------|---------|--------|
| Auth | 🔴 높음 | 조직 선택 로직 추가 | 높음 |
| Video | 🟡 중간 | 조직 크레딧 풀 지원 | 높음 |
| Credit | 🔴 높음 | 조직/개인 크레딧 분리 | 높음 |
| Payment | 🟡 중간 | 조직 결제 수단 관리 | 중간 |
| Admin | 🟡 중간 | 조직 관리 기능 | 중간 |
| DB | 🔴 높음 | 새 테이블 (Organizations, OrganizationMembers) | 높음 |

**결론**: 이 기능은 현재 아키텍처에 큰 변경 필요

### 6.4 확장성 평가 요약

| 확장 시나리오 | 난이도 | 영향도 | 추천 |
|-------------|--------|--------|------|
| 새로운 AI 모델 | 낮음 | 낮음 | ✅ 권장 (1-2시간) |
| 결제 게이트웨이 추가 | 낮음 | 낮음 | ✅ 권장 (Stripe, PayPal 동시) |
| 프리미엄 Tier | 중간 | 중간 | ✅ 권장 (1-2일) |
| 비동기 작업 큐 (Celery) | 높음 | 높음 | 🔶 선택적 (트래픽 증가 시) |
| 팀/조직 기능 | 높음 | 높음 | ❌ 향후 (MSA 전환 후) |

---

## 구현 순서

### 7.1 의존성 기반 구현 순서

```
1. Core Infrastructure (공통)
   └─ Config, Logging, Error Handler, Database Connection

2. Auth Module (독립)
   └─ 다른 모듈이 인증 검증 필요

3. Credit Module (독립, Video/Payment 기초)
   └─ Video와 Payment가 이 모듈에 의존

4. Video Module
   └─ CreditService 호출

5. Payment Module
   └─ CreditService 호출

6. Admin Module (의존성 수집)
   └─ 다른 모듈들의 기능 집계
```

### 7.2 상세 일정 (참고용, 팀 규모에 따라 조정)

| Phase | 모듈 | 예상 소요 | 테스트 |
|-------|------|---------|--------|
| **1** | Auth | 3일 | 1일 |
| **2** | Credit | 3일 | 1.5일 |
| **3** | Video | 5일 | 2일 |
| **4** | Payment | 3일 | 1.5일 |
| **5** | Admin | 2일 | 1일 |
| **6** | 통합 테스트 | - | 2일 |
| **Total** | - | **17일** | **9일** |

### 7.3 마일스톤

**Milestone 1: 기초 인프라** (3일)
- Config, Logging, Error Handler, DB 연결
- JWT 유틸리티

**Milestone 2: 인증 시스템** (4일)
- Auth Module 구현 + 테스트
- 사용자 회원가입/로그인

**Milestone 3: 크레딧 시스템** (4.5일)
- Credit Module 구현 + 테스트
- 동시성 제어 검증

**Milestone 4: 비디오 생성** (7일)
- Video Module 구현
- Provider 통합 (Google Veo, OpenAI Sora)
- 상태 폴링 구현

**Milestone 5: 결제 시스템** (4.5일)
- Payment Module 구현
- 게이트웨이 통합 (Stripe)
- Webhook 처리

**Milestone 6: 관리 기능** (3일)
- Admin Module 구현
- AuditLog 기록

**Milestone 7: 통합 & QA** (2일)
- E2E 테스트
- 성능 베이스라인 측정

---

## 테스트 전략

### 8.1 테스트 피라미드

```
        ┌──────────────┐
        │     E2E      │  10%  (2-3개 주요 시나리오)
        └──────────────┘
      ┌──────────────────┐
      │  Integration     │  30%  (각 모듈 간 통신)
      └──────────────────┘
   ┌──────────────────────┐
   │      Unit Tests      │  60%  (Service 로직)
   └──────────────────────┘
```

### 8.2 모듈별 테스트 전략

#### Auth Module 테스트

**Unit Tests** (Service 로직):
```python
# tests/unit/test_auth_service.py

class TestAuthService:
    async def test_signup_success(self):
        # 정상 회원가입
        result = await auth_service.signup("test@example.com", "SecurePass123!", "Test User")
        assert result.user.email == "test@example.com"
        assert result.tokens.access_token is not None

    async def test_signup_duplicate_email(self):
        # 중복 이메일
        await auth_service.signup("test@example.com", ...)
        with pytest.raises(UserAlreadyExistsError):
            await auth_service.signup("test@example.com", ...)

    async def test_login_invalid_password(self):
        # 잘못된 비밀번호
        await auth_service.signup("test@example.com", "CorrectPass123!", ...)
        with pytest.raises(InvalidCredentialsError):
            await auth_service.login("test@example.com", "WrongPassword!")

    async def test_token_verification(self):
        # 토큰 검증
        result = await auth_service.signup(...)
        payload = await auth_service.verify_token(result.tokens.access_token)
        assert payload.user_id is not None
        assert payload.role == "user"

    async def test_password_validation(self):
        # 비밀번호 정책
        with pytest.raises(PasswordValidationError):
            await auth_service.signup("test@example.com", "short", ...)  # < 8자
```

**Integration Tests**:
```python
# tests/integration/test_auth_router.py

class TestAuthRouter:
    async def test_signup_endpoint(self, client):
        # 실제 HTTP 요청
        response = client.post("/v1/auth/signup", json={
            "email": "test@example.com",
            "password": "SecurePass123!",
            "name": "Test User"
        })
        assert response.status_code == 201
        assert response.json()["data"]["tokens"]["access_token"]

    async def test_login_endpoint(self, client, user):
        response = client.post("/v1/auth/login", json={
            "email": user.email,
            "password": "CorrectPassword123!"
        })
        assert response.status_code == 200
```

#### Video Module 테스트

**Unit Tests**:
```python
class TestVideoService:
    async def test_request_generation_insufficient_credits(self):
        # 크레딧 부족
        user = await create_test_user(credits=50)
        with pytest.raises(InsufficientCreditError):
            await video_service.request_generation(
                user_id=user.id,
                prompt="...",
                model="google-veo-2",
                duration=5,
                # estimated_cost: 100
            )

    async def test_request_generation_api_failure_restores_credits(self):
        # API 실패 시 크레딧 복원
        user = await create_test_user(credits=1000)
        initial_balance = 1000

        # Mock provider를 실패하도록 설정
        with patch.object(GoogleVeoProvider, 'generate_video', side_effect=TimeoutError()):
            with pytest.raises(VideoGenerationFailedError):
                await video_service.request_generation(user.id, "...", "google-veo-2")

        # 크레딧이 복원되어야 함
        balance = await credit_service.get_balance(user.id)
        assert balance.available == initial_balance
```

**Integration Tests**:
```python
class TestVideoRouter:
    async def test_generate_video_workflow(self, client, user_token, mock_provider):
        # 1. 비디오 생성 요청
        response = client.post(
            "/v1/videos/generate",
            headers={"Authorization": f"Bearer {user_token}"},
            json={
                "prompt": "A serene sunset",
                "model": "google-veo-2",
                "duration": 5
            }
        )
        assert response.status_code == 202
        job_id = response.json()["data"]["job_id"]

        # 2. 상태 조회 (processing)
        response = client.get(f"/v1/videos/{job_id}", headers=...)
        assert response.json()["data"]["status"] == "processing"

        # 3. 완료 시뮬레이션
        await simulate_job_completion(job_id)

        # 4. 상태 조회 (completed)
        response = client.get(f"/v1/videos/{job_id}", headers=...)
        assert response.json()["data"]["status"] == "completed"
        assert response.json()["data"]["video_url"]
```

#### Credit Module 테스트

**동시성 테스트**:
```python
class TestCreditServiceConcurrency:
    async def test_concurrent_deductions(self):
        # 동시 크레딧 차감 (Race condition 테스트)
        user = await create_test_user(credits=1000)

        # 동시에 500씩 2번 차감 요청
        tasks = [
            credit_service.deduct_credit(user.id, 500, "job1", "video_job"),
            credit_service.deduct_credit(user.id, 500, "job2", "video_job"),
        ]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        # 하나는 성공, 하나는 실패해야 함
        assert sum(1 for r in results if isinstance(r, InsufficientCreditError)) == 1

        # 최종 잔액 확인
        balance = await credit_service.get_balance(user.id)
        assert balance.available == 500  # 하나만 차감됨
```

#### Payment Module 테스트

**Webhook 테스트**:
```python
class TestPaymentWebhook:
    async def test_webhook_success_adds_credits(self):
        # Webhook 수신 후 크레딧 충전
        user = await create_test_user(credits=0)
        initial_balance = await credit_service.get_balance(user.id)

        # Webhook 시뮬레이션
        await payment_service.handle_webhook(
            provider="stripe",
            webhook_data={
                "event": "payment.succeeded",
                "external_payment_id": "stripe_pi_123",
                "amount_cents": 1000,
                "user_id": user.id
            }
        )

        # 크레딧 증가 확인
        new_balance = await credit_service.get_balance(user.id)
        assert new_balance.available > initial_balance.available
```

#### Admin Module 테스트

**권한 테스트**:
```python
class TestAdminSecurity:
    async def test_non_admin_cannot_access_admin_endpoints(self, client, user_token):
        # 일반 사용자는 Admin API 접근 불가
        response = client.get(
            "/v1/admin/users",
            headers={"Authorization": f"Bearer {user_token}"}
        )
        assert response.status_code == 403
        assert response.json()["error"]["code"] == "FORBIDDEN"

    async def test_admin_can_adjust_credits(self, client, admin_token, user):
        response = client.post(
            "/v1/admin/credits/adjust",
            headers={"Authorization": f"Bearer {admin_token}"},
            json={
                "user_id": user.id,
                "amount": 100,
                "type": "add",
                "reason": "Compensation"
            }
        )
        assert response.status_code == 200

        # AuditLog 확인
        logs = await audit_repo.find_by_action("adjust_credits")
        assert len(logs) > 0
```

### 8.3 E2E 테스트 시나리오

**시나리오 1: 완전한 비디오 생성 흐름**

```python
class TestE2EVoiceGeneration:
    async def test_complete_workflow(self):
        # 1. 회원가입
        user = await auth_service.signup("user@example.com", "SecurePass123!", "Test")

        # 2. 초기 크레딧 확인 (회원가입 시 할당)
        balance = await credit_service.get_balance(user.id)
        assert balance.available > 0

        # 3. 비디오 생성 요청
        result = await video_service.request_generation(
            user_id=user.id,
            prompt="Beautiful sunset",
            model="google-veo-2"
        )
        assert result.status == "pending"

        # 4. 크레딧 차감 확인
        new_balance = await credit_service.get_balance(user.id)
        assert new_balance.available < balance.available

        # 5. 작업 상태 조회
        status = await video_service.get_job_status(result.job_id, user.id)
        assert status.status in ["pending", "processing"]

        # 6. 작업 완료 시뮬레이션
        await mock_provider.complete_job(result.external_job_id)
        await video_service.sync_job_status(result.job_id)

        # 7. 최종 상태 확인
        final_status = await video_service.get_job_status(result.job_id, user.id)
        assert final_status.status == "completed"
        assert final_status.video_url is not None
```

**시나리오 2: 결제 및 크레딧 충전**

```python
class TestE2EPaymentFlow:
    async def test_payment_and_credit_recharge(self):
        # 1. 사용자 생성
        user = await auth_service.signup(...)

        # 2. 크레딧 부족 상태까지 사용
        for i in range(10):
            await video_service.request_generation(...)  # 크레딧 소진

        final_balance = await credit_service.get_balance(user.id)
        assert final_balance.available < 100

        # 3. 결제 요청
        payment = await payment_service.request_payment(
            user_id=user.id,
            amount=10.0,
            payment_method="card"
        )
        assert payment.status == "pending"

        # 4. Webhook 시뮬레이션 (결제 완료)
        await payment_service.handle_webhook(
            provider="stripe",
            webhook_data={"payment_id": payment.id, "status": "success"}
        )

        # 5. 크레딧 충전 확인
        new_balance = await credit_service.get_balance(user.id)
        assert new_balance.available == final_balance.available + 1000  # $10 = 1000 credits
```

### 8.4 테스트 도구 및 설정

```python
# tests/conftest.py

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession

@pytest.fixture
async def db_session():
    """테스트용 DB 세션"""
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with AsyncSession(engine) as session:
        yield session

@pytest.fixture
async def client(db_session):
    """테스트용 HTTP 클라이언트"""
    from app.main import app
    async with AsyncClient(app=app, base_url="http://test") as client:
        yield client

@pytest.fixture
async def user():
    """테스트용 사용자"""
    return await create_test_user(email="test@example.com")

@pytest.fixture
async def user_token(user):
    """테스트용 JWT 토큰"""
    return await auth_service.issue_tokens(user.id)

@pytest.fixture
def mock_provider():
    """외부 API 모킹"""
    with patch('app.video.integrations.GoogleVeoProvider') as mock:
        provider = AsyncMock()
        provider.generate_video.return_value = {
            "generation_id": "test_123",
            "status": "processing"
        }
        mock.return_value = provider
        yield provider
```

---

## 모듈별 파일 구조

### 9.1 프로젝트 구조

```
veo_server/
├── app/
│   ├── __init__.py
│   ├── main.py                          # FastAPI 진입점
│   │
│   ├── core/
│   │   ├── __init__.py
│   │   ├── config.py                    # 환경 설정
│   │   ├── database.py                  # DB 연결
│   │   ├── security.py                  # JWT, 비밀번호 해싱
│   │   ├── logging.py                   # 로깅 설정
│   │   ├── exceptions.py                # 커스텀 예외
│   │   ├── error_handler.py             # 전역 에러 핸들러
│   │   └── dependencies.py              # FastAPI 의존성
│   │
│   ├── modules/
│   │   │
│   │   ├── auth/
│   │   │   ├── __init__.py
│   │   │   ├── router.py                # API 엔드포인트
│   │   │   ├── service.py               # 비즈니스 로직
│   │   │   ├── schemas.py               # Pydantic 모델
│   │   │   └── repository.py            # DB 접근
│   │   │
│   │   ├── video/
│   │   │   ├── __init__.py
│   │   │   ├── router.py
│   │   │   ├── service.py
│   │   │   ├── schemas.py
│   │   │   ├── repository.py
│   │   │   ├── integrations/
│   │   │   │   ├── __init__.py
│   │   │   │   ├── base.py              # BaseVideoProvider
│   │   │   │   ├── google_veo.py        # Google Veo
│   │   │   │   ├── openai_sora.py       # OpenAI Sora
│   │   │   │   └── factory.py           # Provider Factory
│   │   │   └── tasks.py                 # 백그라운드 폴링
│   │   │
│   │   ├── credit/
│   │   │   ├── __init__.py
│   │   │   ├── router.py
│   │   │   ├── service.py
│   │   │   ├── schemas.py
│   │   │   └── repository.py
│   │   │
│   │   ├── payment/
│   │   │   ├── __init__.py
│   │   │   ├── router.py
│   │   │   ├── service.py
│   │   │   ├── schemas.py
│   │   │   ├── repository.py
│   │   │   └── gateway.py               # 결제 게이트웨이
│   │   │
│   │   └── admin/
│   │       ├── __init__.py
│   │       ├── router.py
│   │       ├── service.py
│   │       ├── schemas.py
│   │       ├── repository.py
│   │       └── audit.py                 # AuditLog
│   │
│   ├── models/
│   │   ├── __init__.py
│   │   ├── user.py                      # User ORM 모델
│   │   ├── video_job.py                 # VideoJob ORM
│   │   ├── credit.py                    # Credit ORM
│   │   ├── payment.py                   # Payment ORM
│   │   ├── transaction.py               # Transaction ORM
│   │   ├── audit_log.py                 # AuditLog ORM
│   │   └── api_model.py                 # ApiModel ORM
│   │
│   ├── schemas/
│   │   ├── __init__.py
│   │   ├── auth.py
│   │   ├── video.py
│   │   ├── credit.py
│   │   ├── payment.py
│   │   └── common.py                    # 공통 스키마
│   │
│   └── utils/
│       ├── __init__.py
│       ├── retry.py                     # 재시도 로직
│       ├── validators.py                # 검증 함수
│       └── helpers.py                   # 헬퍼 함수
│
├── tests/
│   ├── conftest.py                      # pytest 설정
│   ├── unit/
│   │   ├── test_auth_service.py
│   │   ├── test_video_service.py
│   │   ├── test_credit_service.py
│   │   ├── test_payment_service.py
│   │   └── test_admin_service.py
│   ├── integration/
│   │   ├── test_auth_router.py
│   │   ├── test_video_router.py
│   │   ├── test_credit_router.py
│   │   ├── test_payment_router.py
│   │   └── test_admin_router.py
│   └── e2e/
│       ├── test_video_generation_workflow.py
│       └── test_payment_workflow.py
│
├── docs/
│   └── reports/
│       └── design_phase/
│           ├── zen-architect_architecture_design.md
│           ├── database-architect_db_design.md
│           ├── api-contract-designer_api_spec.md
│           └── module-intent-architect_module_spec.md ← 본 문서
│
├── alembic/                             # DB 마이그레이션
│   └── versions/
│
├── .env.example
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
└── README.md
```

### 9.2 모듈별 핵심 파일

#### Auth Module

```
auth/
├── __init__.py
├── router.py (70줄)
│   ├── @router.post("/signup")
│   ├── @router.post("/login")
│   ├── @router.post("/logout")
│   └── @router.post("/refresh")
├── service.py (200줄)
│   ├── AuthService 클래스
│   ├── signup(), login(), logout(), refresh_token(), verify_token()
│   └── 비즈니스 로직
├── schemas.py (50줄)
│   ├── SignupRequest, LoginRequest
│   ├── TokenResponse, TokenPayload
│   └── User 응답 모델
└── repository.py (80줄)
    ├── UserRepository 클래스
    └── DB 접근 메서드
```

#### Video Module

```
video/
├── __init__.py
├── router.py (100줄)
│   ├── @router.post("/generate")
│   ├── @router.get("/{job_id}")
│   ├── @router.get("/{job_id}/result")
│   └── @router.get("/") 목록
├── service.py (300줄)
│   ├── VideoService 클래스
│   ├── request_generation(), get_job_status(), sync_job_status()
│   └── 복잡한 비즈니스 로직
├── schemas.py (80줄)
├── repository.py (120줄)
├── tasks.py (100줄)
│   └── poll_video_status() 백그라운드 작업
└── integrations/
    ├── base.py (50줄)
    │   └── BaseVideoProvider ABC
    ├── google_veo.py (150줄)
    ├── openai_sora.py (150줄)
    └── factory.py (40줄)
```

각 파일은 **600줄 이내** 유지하여 가독성과 유지보수성 확보.

---

## 결론 및 다음 단계

### 10.1 모듈 설계 검증 체크리스트

- ✅ **명확한 경계**: 각 모듈의 책임이 명확하게 정의됨
- ✅ **느슨한 결합**: 모듈 간 의존성이 최소화되고 한 방향
- ✅ **높은 응집도**: 관련 기능이 같은 모듈에 집중
- ✅ **순환 의존성 없음**: 모든 의존성이 DAG(방향성 비순환 그래프)
- ✅ **확장 가능**: 새로운 AI 모델 추가 시 최소 변경
- ✅ **테스트 가능**: 각 모듈이 독립적으로 테스트 가능

### 10.2 다음 단계

1. **코드 구현 시작**
   - modular-builder 에이전트가 실제 구현 진행
   - 각 모듈을 순서대로 구현 (Auth → Credit → Video → Payment → Admin)

2. **API 문서화**
   - OpenAPI 스키마 생성
   - Swagger UI로 API 확인

3. **보안 검토**
   - security-guardian 에이전트가 취약점 분석
   - OWASP Top 10 대응 확인

4. **성능 최적화** (필요 시)
   - performance-optimizer 에이전트
   - DB 인덱스, 캐싱 전략 검토

5. **배포 준비**
   - Docker 이미지 생성
   - CI/CD 파이프라인 설정

---

**작성자**: module-intent-architect
**최종 수정**: 2025-11-26
**상태**: 설계 완료

다음 에이전트: **modular-builder** (실제 구현)
