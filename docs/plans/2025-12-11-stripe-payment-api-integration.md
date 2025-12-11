# Stripe Payment API 통합 Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Stripe API를 통한 실제 결제 처리 기능 구현 (결제 생성, 확인, 환급)

**Architecture:**
- StripeClient 클래스로 Stripe API와의 모든 상호작용 캡슐화
- PaymentService에서 StripeClient를 사용하여 실제 결제 처리
- 비동기 처리 및 에러 핸들링 포함

**Tech Stack:**
- Stripe Python SDK (stripe)
- AsyncIO for async operations
- Decimal for precise money calculations
- Pytest for testing with mocking

---

## Task 1: Stripe Client 구현 (app/integrations/stripe.py)

**Files:**
- Create: `/home/ubuntu/veo_server/app/integrations/stripe.py` (~200 lines)
- Reference: `/home/ubuntu/veo_server/app/core/config.py` (STRIPE_SECRET_KEY)
- Reference: `/home/ubuntu/veo_server/app/services/payment.py` (PaymentService)

**Step 1: StripeClient 클래스 기본 구조 작성**

```python
"""
Stripe API Client - 결제 처리를 위한 Stripe API 통합

Stripe SDK를 사용하여 PaymentIntent 생성, 확인, 환급 처리
"""

from decimal import Decimal
from typing import Dict, Optional
import logging

import stripe
from stripe.error import (
    StripeError,
    CardError,
    InvalidRequestError,
    AuthenticationError,
    APIConnectionError,
    RateLimitError
)

from app.core.config import settings

logger = logging.getLogger(__name__)


class StripeClient:
    """Stripe API 클라이언트 - 결제 처리"""

    def __init__(self, api_key: Optional[str] = None):
        """
        StripeClient 생성자

        Args:
            api_key: Stripe API Secret Key (기본값: settings.STRIPE_SECRET_KEY)
        """
        self.api_key = api_key or settings.STRIPE_SECRET_KEY
        stripe.api_key = self.api_key
        logger.info("StripeClient initialized")
```

**Step 2: create_payment_intent 메소드 구현**

```python
    async def create_payment_intent(
        self,
        amount: Decimal,
        customer_id: str,
        description: str,
        metadata: Optional[Dict] = None
    ) -> Dict:
        """
        Stripe PaymentIntent 생성

        Args:
            amount: 결제 금액 (USD)
            customer_id: 고객 ID (user_id)
            description: 결제 설명
            metadata: 추가 메타데이터 (선택)

        Returns:
            Dict: Stripe PaymentIntent 객체 정보
            {
                'id': 'pi_xxx',
                'amount': 1000,  # cents
                'currency': 'usd',
                'status': 'requires_payment_method',
                'client_secret': 'pi_xxx_secret_xxx',
                'metadata': {...}
            }

        Raises:
            StripeError: Stripe API 에러
            ValueError: 잘못된 입력값
        """
        # 입력 검증
        if amount <= 0:
            raise ValueError(f"Amount must be positive: {amount}")
        if not customer_id:
            raise ValueError("customer_id is required")
        if not description:
            raise ValueError("description is required")

        # cents로 변환 (Stripe는 cents 단위 사용)
        amount_cents = int(amount * 100)

        # metadata 준비
        final_metadata = metadata or {}
        final_metadata.update({
            'customer_id': customer_id,
            'description': description
        })

        try:
            # Stripe PaymentIntent 생성
            intent = stripe.PaymentIntent.create(
                amount=amount_cents,
                currency='usd',
                metadata=final_metadata,
                description=description
            )

            logger.info(
                f"PaymentIntent created: {intent.id}, "
                f"amount: ${amount}, customer: {customer_id}"
            )

            return {
                'id': intent.id,
                'amount': intent.amount,
                'currency': intent.currency,
                'status': intent.status,
                'client_secret': intent.client_secret,
                'metadata': intent.metadata
            }

        except CardError as e:
            # 카드 에러 (declined, insufficient funds 등)
            logger.error(f"Card error: {e.user_message}")
            raise
        except InvalidRequestError as e:
            # 잘못된 요청 (invalid parameters 등)
            logger.error(f"Invalid request: {str(e)}")
            raise
        except AuthenticationError as e:
            # API 키 인증 실패
            logger.error(f"Authentication error: {str(e)}")
            raise
        except APIConnectionError as e:
            # 네트워크 연결 실패
            logger.error(f"Network error: {str(e)}")
            raise
        except RateLimitError as e:
            # Rate limit 초과
            logger.error(f"Rate limit error: {str(e)}")
            raise
        except StripeError as e:
            # 기타 Stripe 에러
            logger.error(f"Stripe error: {str(e)}")
            raise
```

**Step 3: confirm_payment 메소드 구현**

```python
    async def confirm_payment(
        self,
        payment_intent_id: str,
        payment_method: Optional[str] = None
    ) -> Dict:
        """
        PaymentIntent 확인 (결제 완료)

        Args:
            payment_intent_id: PaymentIntent ID
            payment_method: 결제 수단 ID (선택)

        Returns:
            Dict: 확인된 PaymentIntent 정보
            {
                'id': 'pi_xxx',
                'status': 'succeeded',
                'amount': 1000,
                'currency': 'usd'
            }

        Raises:
            StripeError: Stripe API 에러
            ValueError: 잘못된 입력값
        """
        if not payment_intent_id:
            raise ValueError("payment_intent_id is required")

        try:
            # PaymentIntent 확인
            confirm_params = {}
            if payment_method:
                confirm_params['payment_method'] = payment_method

            intent = stripe.PaymentIntent.confirm(
                payment_intent_id,
                **confirm_params
            )

            logger.info(
                f"PaymentIntent confirmed: {intent.id}, "
                f"status: {intent.status}"
            )

            return {
                'id': intent.id,
                'status': intent.status,
                'amount': intent.amount,
                'currency': intent.currency
            }

        except CardError as e:
            logger.error(f"Card error during confirmation: {e.user_message}")
            raise
        except InvalidRequestError as e:
            logger.error(f"Invalid request during confirmation: {str(e)}")
            raise
        except StripeError as e:
            logger.error(f"Stripe error during confirmation: {str(e)}")
            raise
```

**Step 4: refund 메소드 구현**

```python
    async def refund(
        self,
        payment_intent_id: str,
        amount: Optional[Decimal] = None,
        reason: Optional[str] = None
    ) -> Dict:
        """
        환급 처리

        Args:
            payment_intent_id: PaymentIntent ID
            amount: 환급 금액 (USD, None이면 전액 환급)
            reason: 환급 사유 (선택)

        Returns:
            Dict: Refund 객체 정보
            {
                'id': 're_xxx',
                'amount': 1000,  # cents
                'currency': 'usd',
                'status': 'succeeded',
                'payment_intent': 'pi_xxx'
            }

        Raises:
            StripeError: Stripe API 에러
            ValueError: 잘못된 입력값
        """
        if not payment_intent_id:
            raise ValueError("payment_intent_id is required")

        if amount is not None and amount <= 0:
            raise ValueError(f"Refund amount must be positive: {amount}")

        try:
            # Refund 생성 파라미터
            refund_params = {
                'payment_intent': payment_intent_id
            }

            # 부분 환급인 경우
            if amount is not None:
                refund_params['amount'] = int(amount * 100)  # cents로 변환

            # 환급 사유
            if reason:
                refund_params['reason'] = reason

            # Refund 생성
            refund = stripe.Refund.create(**refund_params)

            logger.info(
                f"Refund created: {refund.id}, "
                f"amount: {refund.amount / 100} USD, "
                f"payment_intent: {payment_intent_id}"
            )

            return {
                'id': refund.id,
                'amount': refund.amount,
                'currency': refund.currency,
                'status': refund.status,
                'payment_intent': refund.payment_intent
            }

        except InvalidRequestError as e:
            # 이미 환급된 경우, 금액 초과 등
            logger.error(f"Invalid refund request: {str(e)}")
            raise
        except StripeError as e:
            logger.error(f"Stripe error during refund: {str(e)}")
            raise
```

**Step 5: 헬퍼 메소드 구현**

```python
    async def retrieve_payment_intent(
        self,
        payment_intent_id: str
    ) -> Dict:
        """
        PaymentIntent 조회

        Args:
            payment_intent_id: PaymentIntent ID

        Returns:
            Dict: PaymentIntent 정보

        Raises:
            StripeError: Stripe API 에러
        """
        if not payment_intent_id:
            raise ValueError("payment_intent_id is required")

        try:
            intent = stripe.PaymentIntent.retrieve(payment_intent_id)

            return {
                'id': intent.id,
                'amount': intent.amount,
                'currency': intent.currency,
                'status': intent.status,
                'metadata': intent.metadata
            }

        except StripeError as e:
            logger.error(f"Error retrieving PaymentIntent: {str(e)}")
            raise
```

**Step 6: 파일 저장 및 검증**

- 파일 저장: `/home/ubuntu/veo_server/app/integrations/stripe.py`
- 코드 라인 수 확인: ~200 lines
- Import 문 정리
- Docstring 완성도 확인

---

## Task 2: Stripe Client 테스트 작성 (tests/unit/integrations/test_stripe.py)

**Files:**
- Create: `/home/ubuntu/veo_server/tests/unit/integrations/test_stripe.py` (~15 tests)
- Create: `/home/ubuntu/veo_server/tests/unit/integrations/__init__.py`
- Reference: `/home/ubuntu/veo_server/app/integrations/stripe.py`

**Step 1: 테스트 기본 구조 및 fixtures 작성**

```python
"""
Stripe Client 테스트

Mock을 사용하여 Stripe API 호출 없이 테스트
"""

import pytest
from decimal import Decimal
from unittest.mock import Mock, patch, MagicMock

from stripe.error import (
    StripeError,
    CardError,
    InvalidRequestError,
    AuthenticationError,
    APIConnectionError,
    RateLimitError
)

from app.integrations.stripe import StripeClient


@pytest.fixture
def stripe_client():
    """StripeClient 인스턴스 생성"""
    return StripeClient(api_key="test_stripe_secret_key")


@pytest.fixture
def mock_payment_intent():
    """Mock PaymentIntent 객체"""
    mock = MagicMock()
    mock.id = "pi_test123"
    mock.amount = 1000  # $10.00 in cents
    mock.currency = "usd"
    mock.status = "requires_payment_method"
    mock.client_secret = "pi_test123_secret_abc"
    mock.metadata = {"customer_id": "user_123", "description": "Test payment"}
    return mock


@pytest.fixture
def mock_refund():
    """Mock Refund 객체"""
    mock = MagicMock()
    mock.id = "re_test123"
    mock.amount = 1000  # $10.00 in cents
    mock.currency = "usd"
    mock.status = "succeeded"
    mock.payment_intent = "pi_test123"
    return mock
```

**Step 2: create_payment_intent 성공 테스트**

```python
@pytest.mark.asyncio
@patch('stripe.PaymentIntent.create')
async def test_create_payment_intent_success(
    mock_create,
    stripe_client,
    mock_payment_intent
):
    """PaymentIntent 생성 성공"""
    # Given
    mock_create.return_value = mock_payment_intent

    # When
    result = await stripe_client.create_payment_intent(
        amount=Decimal("10.00"),
        customer_id="user_123",
        description="Test payment"
    )

    # Then
    assert result['id'] == "pi_test123"
    assert result['amount'] == 1000
    assert result['currency'] == "usd"
    assert result['status'] == "requires_payment_method"

    # Verify Stripe API called with correct params
    mock_create.assert_called_once_with(
        amount=1000,
        currency='usd',
        metadata={
            'customer_id': 'user_123',
            'description': 'Test payment'
        },
        description='Test payment'
    )
```

**Step 3: create_payment_intent 실패 테스트 (다양한 에러)**

```python
@pytest.mark.asyncio
@patch('stripe.PaymentIntent.create')
async def test_create_payment_intent_card_error(
    mock_create,
    stripe_client
):
    """PaymentIntent 생성 실패 - CardError"""
    # Given
    mock_create.side_effect = CardError(
        message="Your card was declined",
        param="card",
        code="card_declined"
    )

    # When / Then
    with pytest.raises(CardError) as exc_info:
        await stripe_client.create_payment_intent(
            amount=Decimal("10.00"),
            customer_id="user_123",
            description="Test payment"
        )

    assert "card was declined" in str(exc_info.value)


@pytest.mark.asyncio
@patch('stripe.PaymentIntent.create')
async def test_create_payment_intent_invalid_request(
    mock_create,
    stripe_client
):
    """PaymentIntent 생성 실패 - InvalidRequestError"""
    # Given
    mock_create.side_effect = InvalidRequestError(
        message="Invalid amount",
        param="amount"
    )

    # When / Then
    with pytest.raises(InvalidRequestError):
        await stripe_client.create_payment_intent(
            amount=Decimal("10.00"),
            customer_id="user_123",
            description="Test payment"
        )


@pytest.mark.asyncio
@patch('stripe.PaymentIntent.create')
async def test_create_payment_intent_authentication_error(
    mock_create,
    stripe_client
):
    """PaymentIntent 생성 실패 - AuthenticationError"""
    # Given
    mock_create.side_effect = AuthenticationError(
        message="Invalid API key"
    )

    # When / Then
    with pytest.raises(AuthenticationError):
        await stripe_client.create_payment_intent(
            amount=Decimal("10.00"),
            customer_id="user_123",
            description="Test payment"
        )


@pytest.mark.asyncio
@patch('stripe.PaymentIntent.create')
async def test_create_payment_intent_network_error(
    mock_create,
    stripe_client
):
    """PaymentIntent 생성 실패 - APIConnectionError"""
    # Given
    mock_create.side_effect = APIConnectionError(
        message="Network connection failed"
    )

    # When / Then
    with pytest.raises(APIConnectionError):
        await stripe_client.create_payment_intent(
            amount=Decimal("10.00"),
            customer_id="user_123",
            description="Test payment"
        )
```

**Step 4: create_payment_intent 입력값 검증 테스트**

```python
@pytest.mark.asyncio
async def test_create_payment_intent_negative_amount(stripe_client):
    """PaymentIntent 생성 실패 - 음수 금액"""
    with pytest.raises(ValueError, match="Amount must be positive"):
        await stripe_client.create_payment_intent(
            amount=Decimal("-10.00"),
            customer_id="user_123",
            description="Test payment"
        )


@pytest.mark.asyncio
async def test_create_payment_intent_empty_customer_id(stripe_client):
    """PaymentIntent 생성 실패 - 빈 customer_id"""
    with pytest.raises(ValueError, match="customer_id is required"):
        await stripe_client.create_payment_intent(
            amount=Decimal("10.00"),
            customer_id="",
            description="Test payment"
        )


@pytest.mark.asyncio
async def test_create_payment_intent_empty_description(stripe_client):
    """PaymentIntent 생성 실패 - 빈 description"""
    with pytest.raises(ValueError, match="description is required"):
        await stripe_client.create_payment_intent(
            amount=Decimal("10.00"),
            customer_id="user_123",
            description=""
        )
```

**Step 5: confirm_payment 테스트**

```python
@pytest.mark.asyncio
@patch('stripe.PaymentIntent.confirm')
async def test_confirm_payment_success(
    mock_confirm,
    stripe_client
):
    """PaymentIntent 확인 성공"""
    # Given
    mock_intent = MagicMock()
    mock_intent.id = "pi_test123"
    mock_intent.status = "succeeded"
    mock_intent.amount = 1000
    mock_intent.currency = "usd"
    mock_confirm.return_value = mock_intent

    # When
    result = await stripe_client.confirm_payment(
        payment_intent_id="pi_test123"
    )

    # Then
    assert result['id'] == "pi_test123"
    assert result['status'] == "succeeded"
    assert result['amount'] == 1000

    mock_confirm.assert_called_once_with("pi_test123")


@pytest.mark.asyncio
@patch('stripe.PaymentIntent.confirm')
async def test_confirm_payment_with_payment_method(
    mock_confirm,
    stripe_client
):
    """PaymentIntent 확인 성공 - payment_method 포함"""
    # Given
    mock_intent = MagicMock()
    mock_intent.id = "pi_test123"
    mock_intent.status = "succeeded"
    mock_intent.amount = 1000
    mock_intent.currency = "usd"
    mock_confirm.return_value = mock_intent

    # When
    result = await stripe_client.confirm_payment(
        payment_intent_id="pi_test123",
        payment_method="pm_card_visa"
    )

    # Then
    assert result['status'] == "succeeded"

    mock_confirm.assert_called_once_with(
        "pi_test123",
        payment_method="pm_card_visa"
    )


@pytest.mark.asyncio
@patch('stripe.PaymentIntent.confirm')
async def test_confirm_payment_failure(
    mock_confirm,
    stripe_client
):
    """PaymentIntent 확인 실패"""
    # Given
    mock_confirm.side_effect = CardError(
        message="Payment failed",
        param="payment_method",
        code="payment_failed"
    )

    # When / Then
    with pytest.raises(CardError):
        await stripe_client.confirm_payment(
            payment_intent_id="pi_test123"
        )
```

**Step 6: refund 테스트**

```python
@pytest.mark.asyncio
@patch('stripe.Refund.create')
async def test_refund_full_amount_success(
    mock_create,
    stripe_client,
    mock_refund
):
    """전액 환급 성공"""
    # Given
    mock_create.return_value = mock_refund

    # When
    result = await stripe_client.refund(
        payment_intent_id="pi_test123"
    )

    # Then
    assert result['id'] == "re_test123"
    assert result['amount'] == 1000
    assert result['status'] == "succeeded"
    assert result['payment_intent'] == "pi_test123"

    mock_create.assert_called_once_with(
        payment_intent="pi_test123"
    )


@pytest.mark.asyncio
@patch('stripe.Refund.create')
async def test_refund_partial_amount_success(
    mock_create,
    stripe_client
):
    """부분 환급 성공"""
    # Given
    mock = MagicMock()
    mock.id = "re_test123"
    mock.amount = 500  # $5.00
    mock.currency = "usd"
    mock.status = "succeeded"
    mock.payment_intent = "pi_test123"
    mock_create.return_value = mock

    # When
    result = await stripe_client.refund(
        payment_intent_id="pi_test123",
        amount=Decimal("5.00")
    )

    # Then
    assert result['amount'] == 500

    mock_create.assert_called_once_with(
        payment_intent="pi_test123",
        amount=500
    )


@pytest.mark.asyncio
@patch('stripe.Refund.create')
async def test_refund_failure(
    mock_create,
    stripe_client
):
    """환급 실패"""
    # Given
    mock_create.side_effect = InvalidRequestError(
        message="Charge already refunded",
        param="charge"
    )

    # When / Then
    with pytest.raises(InvalidRequestError):
        await stripe_client.refund(
            payment_intent_id="pi_test123"
        )
```

**Step 7: 테스트 실행 및 검증**

```bash
# 테스트 실행
pytest tests/unit/integrations/test_stripe.py -v

# 기대 결과: 15개 테스트 모두 PASS
```

---

## Task 3: PaymentService 통합 (app/services/payment.py 수정)

**Files:**
- Modify: `/home/ubuntu/veo_server/app/services/payment.py`

**Step 1: StripeClient import 및 초기화**

```python
# 파일 상단에 추가
from app.integrations.stripe import StripeClient

# PaymentService.__init__ 메소드 수정
class PaymentService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.stripe_client = StripeClient()  # StripeClient 초기화
```

**Step 2: create_payment 메소드에서 StripeClient 사용**

```python
# 기존 코드:
# intent = stripe.PaymentIntent.create(...)

# 수정 코드:
intent_data = await self.stripe_client.create_payment_intent(
    amount=req.amount_usd,
    customer_id=str(user_id),
    description=f"Credit purchase: {req.credit_amount} credits"
)

# Payment 레코드 생성 시 intent_data 사용
payment = Payment(
    user_id=user_id,
    amount_usd=req.amount_usd,
    credit_amount=req.credit_amount,
    payment_method=req.payment_method,
    stripe_payment_intent_id=intent_data['id'],
    status="pending"
)
```

**Step 3: 에러 처리 수정**

```python
# StripeError 처리 부분 제거 (StripeClient에서 이미 처리)
# PaymentProcessingError는 StripeClient에서 발생한 예외를 그대로 전파
```

---

## Task 4: 통합 테스트 및 검증

**Step 1: 모든 단위 테스트 실행**

```bash
# Stripe Client 테스트
pytest tests/unit/integrations/test_stripe.py -v

# PaymentService 테스트 (회귀 확인)
pytest tests/unit/services/test_payment.py -v

# 전체 테스트
pytest tests/unit/ -v
```

**Step 2: 커버리지 확인**

```bash
pytest tests/unit/integrations/test_stripe.py --cov=app/integrations/stripe --cov-report=term-missing
```

**Step 3: 통합 검증 체크리스트**

- [ ] 15개 테스트 모두 PASS
- [ ] PaymentService 테스트 회귀 없음
- [ ] StripeClient 모든 메소드 테스트 커버리지 100%
- [ ] 에러 핸들링 모든 경로 테스트됨
- [ ] 입력값 검증 테스트 완료

---

## Verification Checklist

**구현 완료 조건:**

1. ✅ `/home/ubuntu/veo_server/app/integrations/stripe.py` 생성 (200줄)
   - StripeClient 클래스
   - create_payment_intent 메소드
   - confirm_payment 메소드
   - refund 메소드
   - retrieve_payment_intent 메소드
   - 에러 핸들링 (모든 Stripe 에러 타입)

2. ✅ `/home/ubuntu/veo_server/tests/unit/integrations/test_stripe.py` 생성 (15 테스트)
   - create_payment_intent 성공/실패 (7 테스트)
   - confirm_payment 성공/실패 (3 테스트)
   - refund 성공/실패 (3 테스트)
   - retrieve_payment_intent (2 테스트)

3. ✅ `/home/ubuntu/veo_server/app/services/payment.py` 수정
   - StripeClient 통합
   - create_payment 메소드 수정

4. ✅ 모든 테스트 PASS
   - 15개 Stripe Client 테스트
   - PaymentService 회귀 테스트

5. ✅ 코드 품질
   - Docstring 완성
   - Type hints 완성
   - 로깅 추가
   - 에러 핸들링 완전성

---

## Notes

- **DRY 원칙**: StripeClient로 Stripe API 로직 캡슐화
- **YAGNI 원칙**: 현재 필요한 3개 메소드만 구현 (create, confirm, refund)
- **TDD**: 테스트 우선 작성 (Mock 기반)
- **에러 핸들링**: 모든 Stripe 에러 타입 처리
- **비동기 처리**: async/await 사용
- **타입 안전성**: Decimal 사용 (돈 계산)

---

## Execution Handoff

**Plan complete and saved to `/home/ubuntu/veo_server/docs/plans/2025-12-11-stripe-payment-api-integration.md`.**

**Two execution options:**

1. **Subagent-Driven (this session)** - I dispatch fresh subagent per task, review between tasks, fast iteration

2. **Parallel Session (separate)** - Open new session with executing-plans, batch execution with checkpoints

**Recommended:** Subagent-Driven (병렬 에이전트로 Task 1과 Task 2를 동시 수행)
