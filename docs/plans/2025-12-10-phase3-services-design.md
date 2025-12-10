# Phase 3: Services 레이어 설계

**설계 승인일**: 2025-12-10
**설계 상태**: ✅ APPROVED
**구현 대상**: 4개 서비스 (AuthService, CreditService, VideoService, PaymentService)

---

## 📐 아키텍처 개요

### 디렉토리 구조
```
app/services/
├── __init__.py              (4개 서비스 export)
├── auth.py                  (AuthService - JWT 통합)
├── credit.py                (CreditService - 동시성 제어)
├── video.py                 (VideoService - 비디오 생성/관리)
└── payment.py               (PaymentService - Stripe 통합)
```

### 핵심 설계 결정

| 결정 사항 | 선택 | 근거 |
|----------|------|------|
| **서비스 개수** | 4개 (Admin 제외) | 사용자 관점 기능만 구현 |
| **의존성 주입** | FastAPI Depends | AsyncSession 테스트 용이 |
| **동시성 제어** | Pessimistic Locking | 안전성 우선 (SELECT FOR UPDATE) |
| **Stripe 재시도** | 즉시 예외 반환 | 단순 에러 처리 |
| **비동기** | async/await | FastAPI 고성능 활용 |

---

## 🔧 공통 패턴

### 서비스 기본 구조
```python
from sqlalchemy.ext.asyncio import AsyncSession
from app.schemas import ...
from app.models import ...

class AuthService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def register(self, req: UserSignupRequest) -> UserResponse:
        """회원가입 비즈니스 로직"""
        pass

    async def login(self, req: UserLoginRequest) -> TokenResponse:
        """로그인 비즈니스 로직"""
        pass
```

### 공통 특징
- **생성자**: `db: AsyncSession` 의존성 주입
- **메서드**: 모두 `async def`
- **예외**: 커스텀 예외 (ValidationError, ConflictError, PaymentError)
- **반환값**: Pydantic 스키마 또는 List[Pydantic]
- **트랜잭션**: `async with db.begin()` 사용

---

## 🔐 AuthService

### 책임
- 사용자 회원가입 (이메일 중복 검사, 비밀번호 해싱)
- 로그인 (비밀번호 검증, JWT 토큰 생성)
- 토큰 검증 및 갱신
- 로그아웃 (토큰 블랙리스트)

### 주요 메서드
```python
async def register(self, req: UserSignupRequest) -> UserResponse
async def login(self, req: UserLoginRequest) -> TokenResponse
async def verify_token(self, token: str) -> dict
async def refresh_token(self, refresh_token: str) -> TokenResponse
async def logout(self, user_id: UUID) -> None
```

### 검증 규칙
- 이메일 중복 검사 (DB 조회)
- 비밀번호 최소 8자 (스키마 검증)
- 토큰 만료 검사 (JWT 디코딩)

### 예외
- `UserAlreadyExistsError`: 이메일 중복
- `InvalidCredentialsError`: 잘못된 비밀번호
- `TokenExpiredError`: 토큰 만료
- `InvalidTokenError`: 잘못된 토큰

---

## 💳 CreditService

### 책임
- 크레딧 잔액 조회
- 크레딧 차감 (Pessimistic Locking)
- 크레딧 환불
- 거래 기록 조회

### 주요 메서드
```python
async def get_balance(self, user_id: UUID) -> CreditResponse
async def deduct_credits(self, user_id: UUID, amount: int) -> CreditResponse
async def refund_credits(self, user_id: UUID, amount: int) -> CreditResponse
async def get_transactions(self, user_id: UUID, page: int, limit: int) -> CreditHistoryResponse
```

### 동시성 처리
**Pessimistic Locking**:
```python
async with db.begin():
    # SELECT ... FOR UPDATE (행 락)
    credit = await db.execute(
        select(Credit)
        .where(Credit.user_id == user_id)
        .with_for_update()
    )
    credit = credit.scalar_one()

    # 크레딧 검증 및 차감
    if credit.current_balance < amount:
        raise InsufficientCreditsError()

    credit.current_balance -= amount
    await db.flush()
```

### 예외
- `InsufficientCreditsError`: 잔액 부족
- `CreditNotFoundError`: 사용자 크레딧 없음

---

## 🎥 VideoService

### 책임
- 비디오 생성 요청 (credit 차감)
- 비디오 상태 조회
- 비디오 목록 조회 (페이지네이션)
- 비디오 삭제/취소

### 주요 메서드
```python
async def create_video(self, user_id: UUID, req: VideoCreateRequest) -> VideoResponse
async def get_video(self, user_id: UUID, video_id: UUID) -> VideoResponse
async def list_videos(self, user_id: UUID, page: int, limit: int) -> VideoListResponse
async def cancel_video(self, user_id: UUID, video_id: UUID) -> None
```

### 워크플로우 (비디오 생성)
1. 입력 검증 (title, prompt 길이 등)
2. 크레딧 차감 (`CreditService.deduct_credits`)
3. 비디오 레코드 생성 (status=pending)
4. (향후) 외부 API 호출 (Stripe VEO, OpenAI Sora)

### 예외
- `InsufficientCreditsError`: 크레딧 부족 (CreditService에서 전파)
- `VideoNotFoundError`: 비디오 없음
- `InvalidVideoStateError`: 잘못된 상태 전환

---

## 💰 PaymentService

### 책임
- 결제 생성 (Stripe API 호출)
- 결제 상태 조회
- 환급 요청 처리

### 주요 메서드
```python
async def create_payment(self, user_id: UUID, req: PaymentCreateRequest) -> PaymentResponse
async def get_payment(self, user_id: UUID, payment_id: UUID) -> PaymentResponse
async def list_payments(self, user_id: UUID, page: int, limit: int) -> PaginatedPaymentResponse
async def request_refund(self, user_id: UUID, req: RefundRequestCreate) -> RefundRequestResponse
```

### Stripe 통합
```python
import stripe

async def create_payment(self, user_id: UUID, req: PaymentCreateRequest) -> PaymentResponse:
    try:
        # Stripe PaymentIntent 생성
        intent = stripe.PaymentIntent.create(
            amount=int(req.amount_usd * 100),  # cents
            currency='usd',
            metadata={'user_id': str(user_id)}
        )

        # DB에 Payment 레코드 생성
        payment = Payment(
            user_id=user_id,
            amount_usd=req.amount_usd,
            stripe_payment_intent_id=intent.id,
            status=PaymentStatus.pending
        )
        self.db.add(payment)
        await self.db.flush()

        return PaymentResponse.model_validate(payment)
    except stripe.error.StripeError as e:
        # 즉시 예외 반환 (자동 재시도 없음)
        raise PaymentError(str(e))
```

### 예외
- `PaymentError`: Stripe API 오류 (즉시 반환)
- `PaymentNotFoundError`: 결제 없음
- `RefundError`: 환급 불가능 상태

---

## 📊 의존성 그래프

```
Routes (FastAPI endpoints)
    ↓ (Depends(get_db))
Services (business logic)
    ↓ (await db.execute(...))
SQLAlchemy Models (ORM)
    ↓
Database (AsyncSession → PostgreSQL)
```

### 테스트 시 Mock 전략
```python
# conftest.py에서 AsyncSession mock
@pytest.fixture
async def mock_db():
    db = AsyncMock(spec=AsyncSession)
    yield db

# 테스트
async def test_login(mock_db):
    service = AuthService(mock_db)
    mock_db.execute.return_value.scalar_one.return_value = user_obj
    result = await service.login(LoginRequest(...))
    assert result.token_type == "bearer"
```

---

## 🧪 테스트 전략

### 각 서비스별 테스트
- **AuthService**: 8-10개 테스트 (register, login, token validation)
- **CreditService**: 8-10개 테스트 (balance, deduct, refund)
- **VideoService**: 10-12개 테스트 (create, list, cancel)
- **PaymentService**: 8-10개 테스트 (create, refund)

### 총 테스트: ~40개

### 테스트 유형
- **유효한 입력**: 정상 케이스
- **검증 오류**: 필드 검증 실패
- **경계 케이스**: 잔액 0, 빈 목록, 만료된 토큰 등
- **예외 처리**: 예외 발생 후 올바른 메시지 반환

---

## 📝 구현 예시

### AuthService 예시
```python
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models import User, UserCredentials
from app.schemas import UserSignupRequest, UserLoginRequest, TokenResponse
from app.core.security import hash_password, verify_password, create_jwt_token
from app.core.exceptions import UserAlreadyExistsError, InvalidCredentialsError

class AuthService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def register(self, req: UserSignupRequest) -> UserResponse:
        # 1. 이메일 중복 검사
        result = await self.db.execute(
            select(User).where(User.email == req.email)
        )
        if result.scalar_one_or_none() is not None:
            raise UserAlreadyExistsError()

        # 2. 사용자 생성
        async with self.db.begin():
            user = User(
                email=req.email,
                username=req.username,
                first_name=req.first_name,
                last_name=req.last_name
            )
            user_creds = UserCredentials(
                user_id=user.id,
                hashed_password=hash_password(req.password)
            )
            self.db.add(user)
            self.db.add(user_creds)
            await self.db.flush()

        return UserResponse.model_validate(user)

    async def login(self, req: UserLoginRequest) -> TokenResponse:
        # 1. 사용자 조회
        result = await self.db.execute(
            select(User).where(User.email == req.email)
        )
        user = result.scalar_one_or_none()
        if user is None:
            raise InvalidCredentialsError()

        # 2. 비밀번호 검증
        result = await self.db.execute(
            select(UserCredentials).where(
                UserCredentials.user_id == user.id
            )
        )
        creds = result.scalar_one()
        if not verify_password(req.password, creds.hashed_password):
            raise InvalidCredentialsError()

        # 3. JWT 토큰 생성
        access_token = create_jwt_token(user.id)

        return TokenResponse(
            access_token=access_token,
            token_type="bearer",
            expires_in=3600,
            user_id=user.id
        )
```

---

## 🚀 다음 단계

### Phase 3 구현 계획
1. **Task 1**: AuthService (8-10개 테스트)
2. **Task 2**: CreditService (8-10개 테스트)
3. **Task 3**: VideoService (10-12개 테스트)
4. **Task 4**: PaymentService (8-10개 테스트)
5. **Task 5**: 최종 통합 및 검증

### 병렬 실행 가능
- Task 1-4: 독립적으로 병렬 실행 가능
- Task 5: 모든 서비스 완료 후 통합

### 예상 소요 시간
- 병렬 실행: ~20-30분
- 순차 실행: ~60-90분

---

**설계 상태**: ✅ APPROVED
**구현 준비**: READY
**다음**: writing-plans 스킬로 상세 구현 계획 수립
