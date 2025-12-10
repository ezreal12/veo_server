"""
Unit tests for PaymentService.

Tests:
- create_payment: 결제 생성 (Stripe API 호출)
- get_payment: 결제 조회
- list_payments: 결제 목록 조회 (페이지네이션)
- request_refund: 환급 요청
"""

import pytest
from decimal import Decimal
from unittest.mock import MagicMock, patch
from uuid import uuid4, UUID
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.services.payment import PaymentService
from app.models import Payment, PaymentTransaction, RefundRequest, User
from app.schemas.payment import (
    PaymentCreateRequest,
    PaymentResponse,
    RefundRequestCreate,
    RefundRequestResponse,
    PaginatedPaymentResponse
)
from app.core.exceptions import (
    PaymentNotFound,
    PaymentProcessingError,
    RefundRequestError
)


class TestPaymentServiceCreate:
    """결제 생성 테스트"""

    @pytest.mark.asyncio
    async def test_create_payment_valid(self, db: AsyncSession, user: User):
        """유효한 결제 생성"""
        service = PaymentService(db)

        # Mock Stripe API
        with patch('stripe.PaymentIntent.create') as mock_stripe:
            mock_stripe.return_value = MagicMock(
                id="pi_test123",
                status="requires_payment_method",
                amount=9999,
                currency="usd"
            )

            req = PaymentCreateRequest(
                amount_usd=Decimal("99.99"),
                credit_amount=1000,
                payment_method="credit_card"
            )

            result = await service.create_payment(user.id, req)

        assert isinstance(result, PaymentResponse)
        assert result.user_id == user.id
        assert result.amount_usd == Decimal("99.99")
        assert result.credit_amount == 1000
        assert result.status == "pending"
        assert result.stripe_payment_intent_id == "pi_test123"
        assert result.payment_method == "credit_card"

        # Verify DB record
        db_payment = await db.execute(
            select(Payment).where(Payment.user_id == user.id)
        )
        db_payment = db_payment.scalar_one()
        assert db_payment.stripe_payment_intent_id == "pi_test123"

    @pytest.mark.asyncio
    async def test_create_payment_stripe_error(self, db: AsyncSession, user: User):
        """Stripe API 에러 시 즉시 예외 반환"""
        import stripe

        service = PaymentService(db)

        # Mock Stripe API to raise error
        with patch('stripe.PaymentIntent.create') as mock_stripe:
            mock_stripe.side_effect = stripe.error.StripeError("Card declined")

            req = PaymentCreateRequest(
                amount_usd=Decimal("99.99"),
                credit_amount=1000,
                payment_method="credit_card"
            )

            with pytest.raises(PaymentProcessingError) as exc_info:
                await service.create_payment(user.id, req)

            assert "Card declined" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_create_payment_transaction_recorded(self, db: AsyncSession, user: User):
        """결제 시 거래 기록이 생성되는지 확인"""
        service = PaymentService(db)

        with patch('stripe.PaymentIntent.create') as mock_stripe:
            mock_stripe.return_value = MagicMock(
                id="pi_test456",
                status="requires_payment_method",
                amount=9999,
                currency="usd"
            )

            req = PaymentCreateRequest(
                amount_usd=Decimal("99.99"),
                credit_amount=1000,
                payment_method="credit_card"
            )

            result = await service.create_payment(user.id, req)

        # Verify PaymentTransaction was created
        db_payment = await db.execute(
            select(Payment).where(Payment.stripe_payment_intent_id == "pi_test456")
        )
        db_payment = db_payment.scalar_one()

        db_transaction = await db.execute(
            select(PaymentTransaction).where(
                PaymentTransaction.payment_id == db_payment.id
            )
        )
        db_transaction = db_transaction.scalar_one()
        assert db_transaction.stripe_transaction_id == "pi_test456"
        assert db_transaction.transaction_type == "charge"
        assert db_transaction.amount_usd == Decimal("99.99")


class TestPaymentServiceGet:
    """결제 조회 테스트"""

    @pytest.mark.asyncio
    async def test_get_payment_valid(self, db: AsyncSession, user: User):
        """유효한 결제 조회"""
        service = PaymentService(db)

        # Create payment first
        with patch('stripe.PaymentIntent.create') as mock_stripe:
            mock_stripe.return_value = MagicMock(
                id="pi_get123",
                status="requires_payment_method",
                amount=5000,
                currency="usd"
            )

            req = PaymentCreateRequest(
                amount_usd=Decimal("50.00"),
                credit_amount=500,
                payment_method="credit_card"
            )
            created = await service.create_payment(user.id, req)

        # Get payment
        result = await service.get_payment(user.id, created.id)

        assert isinstance(result, PaymentResponse)
        assert result.id == created.id
        assert result.user_id == user.id
        assert result.amount_usd == Decimal("50.00")

    @pytest.mark.asyncio
    async def test_get_payment_not_found(self, db: AsyncSession, user: User):
        """존재하지 않는 결제 조회"""
        service = PaymentService(db)

        non_existent_id = uuid4()

        with pytest.raises(PaymentNotFound):
            await service.get_payment(user.id, non_existent_id)


class TestPaymentServiceList:
    """결제 목록 조회 테스트"""

    @pytest.mark.asyncio
    async def test_list_payments_valid(self, db: AsyncSession, user: User):
        """결제 목록 조회"""
        service = PaymentService(db)

        # Create 2 payments
        with patch('stripe.PaymentIntent.create') as mock_stripe:
            mock_stripe.return_value = MagicMock(
                id="pi_list1",
                status="requires_payment_method",
                amount=5000,
                currency="usd"
            )

            req1 = PaymentCreateRequest(
                amount_usd=Decimal("50.00"),
                credit_amount=500,
                payment_method="credit_card"
            )
            await service.create_payment(user.id, req1)

            mock_stripe.return_value = MagicMock(
                id="pi_list2",
                status="requires_payment_method",
                amount=10000,
                currency="usd"
            )

            req2 = PaymentCreateRequest(
                amount_usd=Decimal("100.00"),
                credit_amount=1000,
                payment_method="credit_card"
            )
            await service.create_payment(user.id, req2)

        # List payments
        result = await service.list_payments(user.id, page=1, limit=10)

        assert isinstance(result, PaginatedPaymentResponse)
        assert len(result.items) == 2
        assert result.page == 1
        assert result.limit == 10
        assert result.total == 2
        assert result.total_pages == 1

    @pytest.mark.asyncio
    async def test_list_payments_pagination(self, db: AsyncSession, user: User):
        """페이지네이션 테스트"""
        service = PaymentService(db)

        # Create 3 payments
        with patch('stripe.PaymentIntent.create') as mock_stripe:
            for i in range(3):
                mock_stripe.return_value = MagicMock(
                    id=f"pi_page{i}",
                    status="requires_payment_method",
                    amount=5000,
                    currency="usd"
                )

                req = PaymentCreateRequest(
                    amount_usd=Decimal("50.00"),
                    credit_amount=500,
                    payment_method="credit_card"
                )
                await service.create_payment(user.id, req)

        # Page 1 (limit 2)
        result_page1 = await service.list_payments(user.id, page=1, limit=2)
        assert len(result_page1.items) == 2
        assert result_page1.total == 3
        assert result_page1.total_pages == 2

        # Page 2 (limit 2)
        result_page2 = await service.list_payments(user.id, page=2, limit=2)
        assert len(result_page2.items) == 1
        assert result_page2.total == 3
        assert result_page2.total_pages == 2


class TestPaymentServiceRefund:
    """환급 요청 테스트"""

    @pytest.mark.asyncio
    async def test_request_refund_valid(self, db: AsyncSession, user: User):
        """유효한 환급 요청"""
        service = PaymentService(db)

        # Create payment first
        with patch('stripe.PaymentIntent.create') as mock_stripe:
            mock_stripe.return_value = MagicMock(
                id="pi_refund123",
                status="requires_payment_method",
                amount=10000,
                currency="usd"
            )

            req = PaymentCreateRequest(
                amount_usd=Decimal("100.00"),
                credit_amount=1000,
                payment_method="credit_card"
            )
            payment = await service.create_payment(user.id, req)

        # Request refund
        refund_req = RefundRequestCreate(
            payment_id=payment.id,
            requested_amount_usd=Decimal("50.00"),
            reason="technical_issue",
            description="Video generation failed"
        )

        result = await service.request_refund(user.id, refund_req)

        assert isinstance(result, RefundRequestResponse)
        assert result.payment_id == payment.id
        assert result.user_id == user.id
        assert result.requested_amount_usd == Decimal("50.00")
        assert result.reason == "technical_issue"
        assert result.status == "pending"

        # Verify DB record
        db_refund = await db.execute(
            select(RefundRequest).where(RefundRequest.payment_id == payment.id)
        )
        db_refund = db_refund.scalar_one()
        assert db_refund.requested_amount_usd == Decimal("50.00")

    @pytest.mark.asyncio
    async def test_request_refund_invalid_status(self, db: AsyncSession, user: User):
        """이미 환급된 결제에 대한 환급 요청 실패"""
        service = PaymentService(db)

        # Create payment
        with patch('stripe.PaymentIntent.create') as mock_stripe:
            mock_stripe.return_value = MagicMock(
                id="pi_refunded",
                status="requires_payment_method",
                amount=10000,
                currency="usd"
            )

            req = PaymentCreateRequest(
                amount_usd=Decimal("100.00"),
                credit_amount=1000,
                payment_method="credit_card"
            )
            payment = await service.create_payment(user.id, req)

        # Manually set payment status to refunded
        db_payment = await db.execute(
            select(Payment).where(Payment.id == payment.id)
        )
        db_payment = db_payment.scalar_one()
        db_payment.status = "refunded"
        await db.commit()

        # Try to request refund
        refund_req = RefundRequestCreate(
            payment_id=payment.id,
            requested_amount_usd=Decimal("50.00"),
            reason="technical_issue"
        )

        with pytest.raises(RefundRequestError) as exc_info:
            await service.request_refund(user.id, refund_req)

        assert "cannot be refunded" in str(exc_info.value).lower()

    @pytest.mark.asyncio
    async def test_request_refund_not_found(self, db: AsyncSession, user: User):
        """존재하지 않는 결제에 대한 환급 요청 실패"""
        service = PaymentService(db)

        non_existent_payment_id = uuid4()

        refund_req = RefundRequestCreate(
            payment_id=non_existent_payment_id,
            requested_amount_usd=Decimal("50.00"),
            reason="technical_issue"
        )

        with pytest.raises(PaymentNotFound):
            await service.request_refund(user.id, refund_req)
