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
    RateLimitError,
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

    async def create_payment_intent(
        self, amount: Decimal, customer_id: str, description: str, metadata: Optional[Dict] = None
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
        final_metadata.update({"customer_id": customer_id, "description": description})

        try:
            # Stripe PaymentIntent 생성
            intent = stripe.PaymentIntent.create(
                amount=amount_cents,
                currency="usd",
                metadata=final_metadata,
                description=description,
            )

            logger.info(
                f"PaymentIntent created: {intent.id}, "
                f"amount: ${amount}, customer: {customer_id}"
            )

            return {
                "id": intent.id,
                "amount": intent.amount,
                "currency": intent.currency,
                "status": intent.status,
                "client_secret": intent.client_secret,
                "metadata": intent.metadata,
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

    async def confirm_payment(
        self, payment_intent_id: str, payment_method: Optional[str] = None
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
                confirm_params["payment_method"] = payment_method

            intent = stripe.PaymentIntent.confirm(payment_intent_id, **confirm_params)

            logger.info(f"PaymentIntent confirmed: {intent.id}, " f"status: {intent.status}")

            return {
                "id": intent.id,
                "status": intent.status,
                "amount": intent.amount,
                "currency": intent.currency,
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

    async def refund(
        self, payment_intent_id: str, amount: Optional[Decimal] = None, reason: Optional[str] = None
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
            refund_params = {"payment_intent": payment_intent_id}

            # 부분 환급인 경우
            if amount is not None:
                refund_params["amount"] = int(amount * 100)  # cents로 변환

            # 환급 사유
            if reason:
                refund_params["reason"] = reason

            # Refund 생성
            refund = stripe.Refund.create(**refund_params)

            logger.info(
                f"Refund created: {refund.id}, "
                f"amount: {refund.amount / 100} USD, "
                f"payment_intent: {payment_intent_id}"
            )

            return {
                "id": refund.id,
                "amount": refund.amount,
                "currency": refund.currency,
                "status": refund.status,
                "payment_intent": refund.payment_intent,
            }

        except InvalidRequestError as e:
            # 이미 환급된 경우, 금액 초과 등
            logger.error(f"Invalid refund request: {str(e)}")
            raise
        except StripeError as e:
            logger.error(f"Stripe error during refund: {str(e)}")
            raise

    async def retrieve_payment_intent(self, payment_intent_id: str) -> Dict:
        """
        PaymentIntent 조회

        Args:
            payment_intent_id: PaymentIntent ID

        Returns:
            Dict: PaymentIntent 정보

        Raises:
            StripeError: Stripe API 에러
            ValueError: 잘못된 입력값
        """
        if not payment_intent_id:
            raise ValueError("payment_intent_id is required")

        try:
            intent = stripe.PaymentIntent.retrieve(payment_intent_id)

            return {
                "id": intent.id,
                "amount": intent.amount,
                "currency": intent.currency,
                "status": intent.status,
                "metadata": intent.metadata,
            }

        except StripeError as e:
            logger.error(f"Error retrieving PaymentIntent: {str(e)}")
            raise
