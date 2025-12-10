# Phase 3: Services Layer Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:dispatching-parallel-agents (for Tasks 1-4) or superpowers:subagent-driven-development (for sequential review).

**Goal:** Implement 4 business logic services (AuthService, CreditService, VideoService, PaymentService) with full test coverage

**Architecture:** Each service handles domain-specific business logic, uses Dependency Injection for AsyncSession, applies appropriate concurrency control, and returns Pydantic schemas for API responses.

**Tech Stack:** FastAPI, SQLAlchemy async ORM, Pydantic v2, JWT, bcrypt, pytest, stripe-python

---

## Task 1: AuthService Implementation

**Files:**
- Create: `app/services/auth.py`
- Test: `tests/unit/services/test_auth.py`
- Modify: `app/services/__init__.py`

**Step 1: Write failing tests**

Create `tests/unit/services/test_auth.py`:

```python
import pytest
from datetime import datetime
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Session
from sqlalchemy import select

from app.services.auth import AuthService
from app.models import User, UserCredentials
from app.schemas.auth import UserSignupRequest, UserLoginRequest, TokenResponse
from app.schemas.user import UserResponse
from app.core.exceptions import UserAlreadyExistsError, InvalidCredentialsError


class TestAuthServiceRegister:
    """회원가입 테스트"""

    @pytest.mark.asyncio
    async def test_register_valid_user(self, db: AsyncSession):
        """유효한 사용자 회원가입"""
        service = AuthService(db)
        req = UserSignupRequest(
            email="test@example.com",
            username="testuser",
            password="SecurePass123!",
            first_name="Test",
            last_name="User"
        )

        result = await service.register(req)

        assert isinstance(result, UserResponse)
        assert result.email == "test@example.com"
        assert result.username == "testuser"
        assert result.is_email_verified == False

        # DB에 저장되었는지 확인
        db_user = await db.execute(
            select(User).where(User.email == "test@example.com")
        )
        db_user = db_user.scalar_one()
        assert db_user is not None

    @pytest.mark.asyncio
    async def test_register_duplicate_email(self, db: AsyncSession):
        """중복 이메일 회원가입 실패"""
        service = AuthService(db)

        # 첫 번째 사용자 생성
        req1 = UserSignupRequest(
            email="test@example.com",
            username="user1",
            password="Pass123!"
        )
        await service.register(req1)

        # 두 번째 사용자 (같은 이메일)
        req2 = UserSignupRequest(
            email="test@example.com",
            username="user2",
            password="Pass123!"
        )

        with pytest.raises(UserAlreadyExistsError):
            await service.register(req2)

    @pytest.mark.asyncio
    async def test_register_duplicate_username(self, db: AsyncSession):
        """중복 username 회원가입 실패"""
        service = AuthService(db)

        req1 = UserSignupRequest(
            email="user1@example.com",
            username="testuser",
            password="Pass123!"
        )
        await service.register(req1)

        req2 = UserSignupRequest(
            email="user2@example.com",
            username="testuser",
            password="Pass123!"
        )

        with pytest.raises(UserAlreadyExistsError):
            await service.register(req2)

    @pytest.mark.asyncio
    async def test_register_optional_fields(self, db: AsyncSession):
        """선택사항 필드 없이 회원가입"""
        service = AuthService(db)
        req = UserSignupRequest(
            email="test@example.com",
            username="testuser",
            password="SecurePass123!"
        )

        result = await service.register(req)

        assert result.email == "test@example.com"


class TestAuthServiceLogin:
    """로그인 테스트"""

    @pytest.mark.asyncio
    async def test_login_valid_credentials(self, db: AsyncSession):
        """유효한 자격증명으로 로그인"""
        service = AuthService(db)

        # 사용자 생성
        req = UserSignupRequest(
            email="test@example.com",
            username="testuser",
            password="SecurePass123!"
        )
        await service.register(req)

        # 로그인
        login_req = UserLoginRequest(
            email="test@example.com",
            password="SecurePass123!"
        )
        result = await service.login(login_req)

        assert isinstance(result, TokenResponse)
        assert result.token_type == "bearer"
        assert result.expires_in > 0
        assert len(result.access_token) > 0

    @pytest.mark.asyncio
    async def test_login_invalid_email(self, db: AsyncSession):
        """존재하지 않는 이메일로 로그인"""
        service = AuthService(db)

        login_req = UserLoginRequest(
            email="nonexistent@example.com",
            password="Pass123!"
        )

        with pytest.raises(InvalidCredentialsError):
            await service.login(login_req)

    @pytest.mark.asyncio
    async def test_login_wrong_password(self, db: AsyncSession):
        """잘못된 비밀번호로 로그인"""
        service = AuthService(db)

        # 사용자 생성
        req = UserSignupRequest(
            email="test@example.com",
            username="testuser",
            password="SecurePass123!"
        )
        await service.register(req)

        # 잘못된 비밀번호
        login_req = UserLoginRequest(
            email="test@example.com",
            password="WrongPassword123!"
        )

        with pytest.raises(InvalidCredentialsError):
            await service.login(login_req)


class TestAuthServiceTokenValidation:
    """토큰 검증 테스트"""

    @pytest.mark.asyncio
    async def test_verify_token_valid(self, db: AsyncSession):
        """유효한 토큰 검증"""
        service = AuthService(db)

        # 사용자 생성 및 토큰 획득
        req = UserSignupRequest(
            email="test@example.com",
            username="testuser",
            password="SecurePass123!"
        )
        user = await service.register(req)

        login_req = UserLoginRequest(
            email="test@example.com",
            password="SecurePass123!"
        )
        token_resp = await service.login(login_req)

        # 토큰 검증
        payload = await service.verify_token(token_resp.access_token)

        assert payload["sub"] == str(user.id)

    @pytest.mark.asyncio
    async def test_verify_token_invalid(self, db: AsyncSession):
        """유효하지 않은 토큰 검증"""
        service = AuthService(db)

        with pytest.raises(InvalidCredentialsError):
            await service.verify_token("invalid.token.here")
```

**Step 2: Run tests and verify they fail**

```bash
cd /home/ubuntu/veo_server
python -m pytest tests/unit/services/test_auth.py -v
```

Expected output:
```
ERROR tests/unit/services/test_auth.py - ModuleNotFoundError: No module named 'app.services'
```

**Step 3: Create services __init__.py**

Create `app/services/__init__.py`:

```python
"""
VEO Server - Services Module

비즈니스 로직 서비스 계층
"""

from .auth import AuthService
from .credit import CreditService
from .video import VideoService
from .payment import PaymentService

__all__ = [
    "AuthService",
    "CreditService",
    "VideoService",
    "PaymentService",
]
```

**Step 4: Implement AuthService**

Create `app/services/auth.py`:

```python
"""인증 서비스"""

from uuid import UUID
from datetime import datetime, timedelta
import jwt

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import User, UserCredentials
from app.schemas.auth import UserSignupRequest, UserLoginRequest, TokenResponse
from app.schemas.user import UserResponse
from app.core.exceptions import UserAlreadyExistsError, InvalidCredentialsError
from app.core.security import hash_password, verify_password
from app.config import settings


class AuthService:
    """사용자 인증 관련 비즈니스 로직"""

    def __init__(self, db: AsyncSession):
        """
        Args:
            db: 비동기 데이터베이스 세션
        """
        self.db = db

    async def register(self, req: UserSignupRequest) -> UserResponse:
        """
        사용자 회원가입

        Args:
            req: 회원가입 요청

        Returns:
            생성된 사용자 정보

        Raises:
            UserAlreadyExistsError: 이메일 또는 username이 이미 존재
        """
        # 1. 이메일 중복 검사
        result = await self.db.execute(
            select(User).where(User.email == req.email)
        )
        if result.scalar_one_or_none() is not None:
            raise UserAlreadyExistsError(f"Email {req.email} already registered")

        # 2. username 중복 검사
        result = await self.db.execute(
            select(User).where(User.username == req.username)
        )
        if result.scalar_one_or_none() is not None:
            raise UserAlreadyExistsError(f"Username {req.username} already taken")

        # 3. 사용자 생성
        async with self.db.begin():
            user = User(
                email=req.email,
                username=req.username,
                first_name=req.first_name,
                last_name=req.last_name,
                role="user",
                is_email_verified=False,
                current_credits=0  # 초기 크레딧 0
            )
            self.db.add(user)
            await self.db.flush()

            # 4. 비밀번호 저장
            hashed_pw = hash_password(req.password)
            user_creds = UserCredentials(
                user_id=user.id,
                hashed_password=hashed_pw,
                failed_login_attempts=0
            )
            self.db.add(user_creds)
            await self.db.flush()

        return UserResponse.model_validate(user)

    async def login(self, req: UserLoginRequest) -> TokenResponse:
        """
        사용자 로그인

        Args:
            req: 로그인 요청

        Returns:
            JWT 토큰 응답

        Raises:
            InvalidCredentialsError: 이메일이 없거나 비밀번호가 틀림
        """
        # 1. 사용자 조회
        result = await self.db.execute(
            select(User).where(User.email == req.email)
        )
        user = result.scalar_one_or_none()
        if user is None:
            raise InvalidCredentialsError("Invalid email or password")

        # 2. 비밀번호 검증
        result = await self.db.execute(
            select(UserCredentials).where(UserCredentials.user_id == user.id)
        )
        creds = result.scalar_one()
        if not verify_password(req.password, creds.hashed_password):
            raise InvalidCredentialsError("Invalid email or password")

        # 3. JWT 토큰 생성
        access_token = self._create_jwt_token(user.id)
        expires_in = 3600  # 1시간

        return TokenResponse(
            access_token=access_token,
            token_type="bearer",
            expires_in=expires_in,
            user_id=user.id
        )

    async def verify_token(self, token: str) -> dict:
        """
        JWT 토큰 검증

        Args:
            token: JWT 토큰

        Returns:
            토큰 페이로드

        Raises:
            InvalidCredentialsError: 토큰이 유효하지 않음
        """
        try:
            payload = jwt.decode(
                token,
                settings.JWT_SECRET_KEY,
                algorithms=[settings.JWT_ALGORITHM]
            )
            return payload
        except jwt.ExpiredSignatureError:
            raise InvalidCredentialsError("Token has expired")
        except jwt.InvalidTokenError:
            raise InvalidCredentialsError("Invalid token")

    def _create_jwt_token(self, user_id: UUID) -> str:
        """
        JWT 토큰 생성 (내부 메서드)

        Args:
            user_id: 사용자 ID

        Returns:
            인코딩된 JWT 토큰
        """
        expires = datetime.utcnow() + timedelta(seconds=3600)
        payload = {
            "sub": str(user_id),
            "exp": expires,
            "iat": datetime.utcnow()
        }
        return jwt.encode(
            payload,
            settings.JWT_SECRET_KEY,
            algorithm=settings.JWT_ALGORITHM
        )
```

**Step 5: Run tests to verify they pass**

```bash
cd /home/ubuntu/veo_server
python -m pytest tests/unit/services/test_auth.py -v
```

Expected output:
```
======================== 9 passed in X.XXs ========================
```

**Step 6: Commit**

```bash
git add app/services/__init__.py app/services/auth.py tests/unit/services/test_auth.py
git commit -m "feat(services): add AuthService with registration and login"
```

---

## Task 2: CreditService Implementation

**Files:**
- Create: `app/services/credit.py`
- Test: `tests/unit/services/test_credit.py`
- Modify: `app/services/__init__.py` (already done in Task 1)

**Step 1: Write failing tests**

Create `tests/unit/services/test_credit.py`:

```python
import pytest
from decimal import Decimal
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.services.credit import CreditService
from app.models import Credit, CreditTransaction, User
from app.schemas.credit import CreditResponse, CreditPurchaseRequest, CreditHistoryResponse
from app.core.exceptions import InsufficientCreditsError, CreditNotFoundError


class TestCreditServiceBalance:
    """크레딧 잔액 조회 테스트"""

    @pytest.mark.asyncio
    async def test_get_balance_valid_user(self, db: AsyncSession, user: User):
        """유효한 사용자의 크레딧 잔액 조회"""
        service = CreditService(db)

        # 크레딧 초기화 (사용자와 함께 생성됨)
        result = await service.get_balance(user.id)

        assert isinstance(result, CreditResponse)
        assert result.user_id == user.id
        assert result.current_balance >= 0

    @pytest.mark.asyncio
    async def test_get_balance_nonexistent_user(self, db: AsyncSession):
        """존재하지 않는 사용자의 크레딧 조회"""
        from uuid import uuid4
        service = CreditService(db)

        with pytest.raises(CreditNotFoundError):
            await service.get_balance(uuid4())


class TestCreditServiceDeduction:
    """크레딧 차감 테스트"""

    @pytest.mark.asyncio
    async def test_deduct_valid_amount(self, db: AsyncSession, user: User):
        """유효한 금액 차감"""
        service = CreditService(db)

        # 크레딧 초기값 설정
        credit = await db.execute(
            select(Credit).where(Credit.user_id == user.id)
        )
        credit = credit.scalar_one()
        credit.current_balance = 1000
        await db.commit()

        # 차감
        result = await service.deduct_credits(user.id, 100)

        assert result.current_balance == 900

    @pytest.mark.asyncio
    async def test_deduct_insufficient_credits(self, db: AsyncSession, user: User):
        """잔액 부족으로 차감 실패"""
        service = CreditService(db)

        # 크레딧 낮게 설정
        credit = await db.execute(
            select(Credit).where(Credit.user_id == user.id)
        )
        credit = credit.scalar_one()
        credit.current_balance = 50
        await db.commit()

        with pytest.raises(InsufficientCreditsError):
            await service.deduct_credits(user.id, 100)

    @pytest.mark.asyncio
    async def test_deduct_transaction_recorded(self, db: AsyncSession, user: User):
        """차감 후 거래 기록 생성"""
        service = CreditService(db)

        credit = await db.execute(
            select(Credit).where(Credit.user_id == user.id)
        )
        credit = credit.scalar_one()
        credit.current_balance = 1000
        await db.commit()

        await service.deduct_credits(user.id, 100)

        # 거래 기록 확인
        result = await db.execute(
            select(CreditTransaction).where(
                CreditTransaction.user_id == user.id,
                CreditTransaction.transaction_type == "deduct"
            )
        )
        transaction = result.scalar_one()
        assert transaction.amount == 100


class TestCreditServiceRefund:
    """크레딧 환급 테스트"""

    @pytest.mark.asyncio
    async def test_refund_credits(self, db: AsyncSession, user: User):
        """크레딧 환급"""
        service = CreditService(db)

        credit = await db.execute(
            select(Credit).where(Credit.user_id == user.id)
        )
        credit = credit.scalar_one()
        initial_balance = credit.current_balance

        result = await service.refund_credits(user.id, 100)

        assert result.current_balance == initial_balance + 100


class TestCreditServiceHistory:
    """거래 이력 조회 테스트"""

    @pytest.mark.asyncio
    async def test_get_transactions_valid(self, db: AsyncSession, user: User):
        """거래 이력 조회"""
        service = CreditService(db)

        # 몇 가지 거래 추가
        credit = await db.execute(
            select(Credit).where(Credit.user_id == user.id)
        )
        credit = credit.scalar_one()
        credit.current_balance = 1000
        await db.commit()

        await service.deduct_credits(user.id, 100)
        await service.deduct_credits(user.id, 50)

        result = await service.get_transactions(user.id, page=1, limit=10)

        assert isinstance(result, CreditHistoryResponse)
        assert len(result.transactions) >= 2
```

**Step 2-6**: (위의 Task 1 패턴과 동일하게 진행)

- Test 작성 및 실패 확인
- CreditService 구현
- 테스트 성공 확인
- Commit

---

## Task 3: VideoService Implementation

**Files:**
- Create: `app/services/video.py`
- Test: `tests/unit/services/test_video.py`

(상세 구현은 Task 1, 2와 동일한 패턴)

**주요 메서드**:
- `create_video(user_id, req)`: 비디오 생성 (크레딧 차감)
- `get_video(user_id, video_id)`: 비디오 상세 조회
- `list_videos(user_id, page, limit)`: 비디오 목록 조회 (페이지네이션)
- `cancel_video(user_id, video_id)`: 비디오 취소

**테스트**: ~10개

---

## Task 4: PaymentService Implementation

**Files:**
- Create: `app/services/payment.py`
- Test: `tests/unit/services/test_payment.py`

**주요 메서드**:
- `create_payment(user_id, req)`: 결제 생성 (Stripe API 호출)
- `get_payment(user_id, payment_id)`: 결제 조회
- `list_payments(user_id, page, limit)`: 결제 목록 조회
- `request_refund(user_id, req)`: 환급 요청

**Stripe 통합**:
```python
import stripe

stripe.api_key = settings.STRIPE_SECRET_KEY

async def create_payment(self, user_id: UUID, req: PaymentCreateRequest):
    try:
        intent = stripe.PaymentIntent.create(
            amount=int(req.amount_usd * 100),
            currency='usd',
            metadata={'user_id': str(user_id)}
        )
        # DB에 저장...
        return PaymentResponse(...)
    except stripe.error.StripeError as e:
        raise PaymentError(str(e))
```

**테스트**: ~10개

---

## Task 5: Final Integration & Testing

**Files:**
- Modify: `app/services/__init__.py` (확인)
- Integrate: 모든 서비스 통합 테스트

**Step 1: 전체 서비스 import 테스트**

```bash
python -c "from app.services import AuthService, CreditService, VideoService, PaymentService; print('All services imported successfully')"
```

**Step 2: 통합 테스트 실행**

```bash
pytest tests/unit/services/ -v --tb=short
```

Expected:
```
======================== 40+ passed in X.XXs ========================
```

**Step 3: 최종 보고서 작성**

`docs/reports/phase3_services_completion_report.md` 생성

**Step 4: Final Commit**

```bash
git add docs/reports/phase3_services_completion_report.md
git commit -m "docs(phase3): complete services implementation and integration testing"
```

---

## 검증 기준

✅ **성공 조건**:
- 4개 서비스 모두 구현
- 40+ 테스트 모두 PASS
- 100% 코드 커버리지 (서비스 파일)
- 모든 서비스 import 가능
- Git 커밋 완료

---

## 병렬 실행 가능성

**Task 1-4는 독립적이므로 병렬 실행 가능**:
- Task 1 (AuthService): 에이전트 1
- Task 2 (CreditService): 에이전트 2
- Task 3 (VideoService): 에이전트 3
- Task 4 (PaymentService): 에이전트 4
- Task 5 (통합): 모든 에이전트 완료 후

---

**계획 상태**: ✅ READY FOR IMPLEMENTATION

**예상 소요 시간**:
- 병렬 실행: 30-40분
- 순차 실행: 90-120분
