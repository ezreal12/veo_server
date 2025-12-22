"""
PaymentService - 결제 관리 서비스

Stripe API 통합, 결제 생성, 조회, 환급 요청 처리
"""

from uuid import UUID
import math

import stripe
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.exceptions import PaymentNotFound, PaymentProcessingError, RefundRequestError
from app.models import Payment, PaymentTransaction, RefundRequest
from app.schemas.payment import (
    PaymentCreateRequest,
    PaymentResponse,
    RefundRequestCreate,
    RefundRequestResponse,
    PaginatedPaymentResponse,
)


class PaymentService:
    """결제 관리 서비스 - Stripe API 통합"""

    def __init__(self, db: AsyncSession):
        """
        PaymentService 생성자

        Args:
            db: 비동기 데이터베이스 세션
        """
        self.db = db
        # Stripe API 키 설정
        stripe.api_key = settings.STRIPE_SECRET_KEY

    async def create_payment(self, user_id: UUID, req: PaymentCreateRequest) -> PaymentResponse:
        """
        결제 생성 (Stripe PaymentIntent 생성)

        Args:
            user_id: 사용자 ID
            req: 결제 생성 요청 (amount_usd, credit_amount, payment_method)

        Returns:
            PaymentResponse: 생성된 결제 정보

        Raises:
            PaymentProcessingError: Stripe API 에러 시 즉시 예외 반환
        """
        try:
            # Stripe PaymentIntent 생성
            intent = stripe.PaymentIntent.create(
                amount=int(req.amount_usd * 100),  # cents로 변환
                currency="usd",
                metadata={"user_id": str(user_id), "credit_amount": req.credit_amount},
            )
        except stripe.error.StripeError as e:
            # Stripe 에러 즉시 반환
            raise PaymentProcessingError(str(e))

        # Payment 레코드 생성
        payment = Payment(
            user_id=user_id,
            amount_usd=req.amount_usd,
            credit_amount=req.credit_amount,
            payment_method=req.payment_method,
            stripe_payment_intent_id=intent.id,
            status="pending",
        )
        self.db.add(payment)
        await self.db.flush()

        # PaymentTransaction 레코드 생성
        transaction = PaymentTransaction(
            payment_id=payment.id,
            stripe_transaction_id=intent.id,
            transaction_type="charge",
            amount_usd=req.amount_usd,
            status="pending",
            stripe_response=str(intent),
        )
        self.db.add(transaction)
        await self.db.flush()

        # Payment 다시 조회하여 최신 상태 반환
        await self.db.refresh(payment)

        return PaymentResponse(
            id=payment.id,
            user_id=payment.user_id,
            amount_usd=payment.amount_usd,
            credit_amount=payment.credit_amount,
            status=payment.status.value if hasattr(payment.status, "value") else payment.status,
            payment_method=payment.payment_method,
            stripe_payment_intent_id=payment.stripe_payment_intent_id,
            completed_at=payment.completed_at,
            error_message=payment.error_message,
            refund_amount_usd=payment.refund_amount_usd,
            created_at=payment.created_at,
        )

    async def get_payment(self, user_id: UUID, payment_id: UUID) -> PaymentResponse:
        """
        결제 조회

        Args:
            user_id: 사용자 ID
            payment_id: 결제 ID

        Returns:
            PaymentResponse: 결제 정보

        Raises:
            PaymentNotFound: 결제를 찾을 수 없음
        """
        result = await self.db.execute(
            select(Payment).where(Payment.id == payment_id, Payment.user_id == user_id)
        )
        payment = result.scalar_one_or_none()

        if payment is None:
            raise PaymentNotFound(f"Payment {payment_id} not found")

        return PaymentResponse(
            id=payment.id,
            user_id=payment.user_id,
            amount_usd=payment.amount_usd,
            credit_amount=payment.credit_amount,
            status=payment.status.value if hasattr(payment.status, "value") else payment.status,
            payment_method=payment.payment_method,
            stripe_payment_intent_id=payment.stripe_payment_intent_id,
            completed_at=payment.completed_at,
            error_message=payment.error_message,
            refund_amount_usd=payment.refund_amount_usd,
            created_at=payment.created_at,
        )

    async def list_payments(
        self, user_id: UUID, page: int = 1, limit: int = 10
    ) -> PaginatedPaymentResponse:
        """
        결제 목록 조회 (페이지네이션)

        Args:
            user_id: 사용자 ID
            page: 페이지 번호 (1부터 시작)
            limit: 페이지당 항목 수 (1-100)

        Returns:
            PaginatedPaymentResponse: 페이지네이션된 결제 목록

        Raises:
            ValueError: page나 limit이 유효하지 않음
        """
        if page < 1:
            raise ValueError("page must be greater than 0")
        if limit < 1 or limit > 100:
            raise ValueError("limit must be between 1 and 100")

        # 총 개수 조회
        count_result = await self.db.execute(
            select(func.count()).select_from(Payment).where(Payment.user_id == user_id)
        )
        total = count_result.scalar()

        # 페이지네이션된 결제 목록 조회
        offset = (page - 1) * limit
        result = await self.db.execute(
            select(Payment)
            .where(Payment.user_id == user_id)
            .order_by(Payment.created_at.desc())
            .offset(offset)
            .limit(limit)
        )
        payments = result.scalars().all()

        # PaymentResponse로 변환
        items = [
            PaymentResponse(
                id=p.id,
                user_id=p.user_id,
                amount_usd=p.amount_usd,
                credit_amount=p.credit_amount,
                status=p.status.value if hasattr(p.status, "value") else p.status,
                payment_method=p.payment_method,
                stripe_payment_intent_id=p.stripe_payment_intent_id,
                completed_at=p.completed_at,
                error_message=p.error_message,
                refund_amount_usd=p.refund_amount_usd,
                created_at=p.created_at,
            )
            for p in payments
        ]

        # 총 페이지 수 계산
        total_pages = math.ceil(total / limit) if total > 0 else 0

        return PaginatedPaymentResponse(
            items=items, page=page, limit=limit, total=total, total_pages=total_pages
        )

    async def get_payment_history(
        self, user_id: UUID, limit: int = 10
    ) -> list[PaymentResponse]:
        """
        사용자 결제 히스토리 조회 (최신순)

        Args:
            user_id: 사용자 ID
            limit: 최대 결과 수 (1-100)

        Returns:
            list[PaymentResponse]: 결제 목록 (최신순)

        Raises:
            ValueError: limit이 유효하지 않음
        """
        if limit < 1 or limit > 100:
            raise ValueError("limit must be between 1 and 100")

        # 결제 목록 조회 (최신순)
        result = await self.db.execute(
            select(Payment)
            .where(Payment.user_id == user_id)
            .order_by(Payment.created_at.desc())
            .limit(limit)
        )
        payments = result.scalars().all()

        # PaymentResponse로 변환 (JSON 직렬화 가능하도록)
        return [
            PaymentResponse(
                id=p.id,
                user_id=p.user_id,
                amount_usd=p.amount_usd,
                credit_amount=p.credit_amount,
                status=p.status.value if hasattr(p.status, "value") else p.status,
                payment_method=p.payment_method,
                stripe_payment_intent_id=p.stripe_payment_intent_id,
                completed_at=p.completed_at,
                error_message=p.error_message,
                refund_amount_usd=p.refund_amount_usd,
                created_at=p.created_at,
            )
            for p in payments
        ]

    async def request_refund(
        self, user_id: UUID, req: RefundRequestCreate
    ) -> RefundRequestResponse:
        """
        환급 요청 생성

        Args:
            user_id: 사용자 ID
            req: 환급 요청 생성 정보

        Returns:
            RefundRequestResponse: 환급 요청 정보

        Raises:
            PaymentNotFound: 결제를 찾을 수 없음
            RefundRequestError: 환급 요청이 불가능한 상태
        """
        # Payment 조회
        result = await self.db.execute(
            select(Payment).where(Payment.id == req.payment_id, Payment.user_id == user_id)
        )
        payment = result.scalar_one_or_none()

        if payment is None:
            raise PaymentNotFound(f"Payment {req.payment_id} not found")

        # 환급 가능 여부 검증
        status_str = payment.status.value if hasattr(payment.status, "value") else payment.status
        if status_str in ["refunded", "canceled", "failed"]:
            raise RefundRequestError(f"Payment with status '{status_str}' cannot be refunded")

        # RefundRequest 생성
        refund_request = RefundRequest(
            payment_id=req.payment_id,
            user_id=user_id,
            requested_amount_usd=req.requested_amount_usd,
            reason=req.reason,
            description=req.description,
            status="pending",
        )
        self.db.add(refund_request)
        await self.db.flush()
        await self.db.refresh(refund_request)

        return RefundRequestResponse(
            id=refund_request.id,
            payment_id=refund_request.payment_id,
            user_id=refund_request.user_id,
            requested_amount_usd=refund_request.requested_amount_usd,
            reason=refund_request.reason.value
            if hasattr(refund_request.reason, "value")
            else refund_request.reason,
            description=refund_request.description,
            status=refund_request.status.value
            if hasattr(refund_request.status, "value")
            else refund_request.status,
            approved_amount_usd=refund_request.approved_amount_usd,
            reviewed_by_admin_id=refund_request.reviewed_by_admin_id,
            reviewed_at=refund_request.reviewed_at,
            review_notes=refund_request.review_notes,
            completed_at=refund_request.completed_at,
            created_at=refund_request.created_at,
        )
