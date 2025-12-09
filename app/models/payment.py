"""Payment models for VEO Server.

This module provides:
- Payment: 결제 거래 기록
- PaymentTransaction: 결제 거래 상세 이력 (Stripe API 연동)
- RefundRequest: 환급 요청 관리
"""
from typing import TYPE_CHECKING

from sqlalchemy import Column, String, BigInteger, DateTime, ForeignKey, Index, Enum, Numeric
from sqlalchemy.dialects.postgresql import UUID as PG_UUID

from app.models.base import (
    BaseModel,
    PaymentStatus,
    RefundRequestReason,
    RefundRequestStatus
)

if TYPE_CHECKING:
    from sqlalchemy.orm import relationship


class Payment(BaseModel):
    """Payment model for user credit purchases.

    Attributes:
        user_id: FK to users table
        amount_usd: Payment amount in USD
        credit_amount: Amount of credits purchased
        stripe_payment_intent_id: Stripe Payment Intent ID (unique)
        payment_method: Payment method (e.g., credit_card, bank_transfer)
        status: Payment status (pending, completed, failed, refunded, canceled)
        completed_at: Timestamp when payment completed
        error_message: Error message if payment failed
        failure_reason: Reason for payment failure
        refund_amount_usd: Amount refunded in USD
        refund_reason: Reason for refund
        refunded_at: Timestamp when refund occurred
    """
    __tablename__ = "payments"

    # 사용자 관계
    user_id = Column(PG_UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)

    # 결제 정보
    amount_usd = Column(Numeric(10, 2), nullable=False)  # 결제 금액 (USD)
    credit_amount = Column(BigInteger, nullable=False)  # 구매한 신용량

    # 결제 수단 정보
    stripe_payment_intent_id = Column(String(128), unique=True, nullable=True)  # Stripe Payment Intent ID
    payment_method = Column(String(50), nullable=False)  # "credit_card", "bank_transfer" 등

    # 결제 상태
    status = Column(Enum(PaymentStatus), default=PaymentStatus.PENDING, nullable=False)
    completed_at = Column(DateTime(timezone=True), nullable=True)  # 완료 시간

    # 에러 정보
    error_message = Column(String(512), nullable=True)
    failure_reason = Column(String(256), nullable=True)

    # 환급 정보
    refund_amount_usd = Column(Numeric(10, 2), default=0, nullable=False)  # 환급된 금액
    refund_reason = Column(String(256), nullable=True)
    refunded_at = Column(DateTime(timezone=True), nullable=True)

    # 관계 (TYPE_CHECKING)
    # user = relationship("User", back_populates="payments")
    # transactions = relationship("PaymentTransaction", back_populates="payment", cascade="all, delete-orphan")
    # refund_requests = relationship("RefundRequest", back_populates="payment", cascade="all, delete-orphan")

    __table_args__ = (
        Index("idx_payments_user_id", "user_id"),
        Index("idx_payments_status", "status"),
        Index("idx_payments_created_at", "created_at"),
    )


class PaymentTransaction(BaseModel):
    """Payment transaction model for Stripe API call history.

    Attributes:
        payment_id: FK to payments table
        stripe_transaction_id: Stripe transaction ID (unique)
        stripe_customer_id: Stripe Customer ID
        stripe_charge_id: Stripe Charge ID
        transaction_type: Transaction type (charge, refund, reversal)
        amount_usd: Transaction amount in USD
        status: Transaction status (pending, succeeded, failed, canceled)
        stripe_response: Stripe API response (JSON string)
        processed_at: Timestamp when transaction processed
    """
    __tablename__ = "payment_transactions"

    # FK: Payment
    payment_id = Column(PG_UUID(as_uuid=True), ForeignKey("payments.id"), nullable=False)

    # Stripe 정보
    stripe_transaction_id = Column(String(128), unique=True, nullable=False)  # Stripe 트랜잭션 ID
    stripe_customer_id = Column(String(128), nullable=True)  # Stripe Customer ID
    stripe_charge_id = Column(String(128), nullable=True)  # Stripe Charge ID

    # 거래 유형
    transaction_type = Column(String(50), nullable=False)  # "charge", "refund", "reversal"

    # 거래 금액
    amount_usd = Column(Numeric(10, 2), nullable=False)

    # 거래 상태
    status = Column(String(50), nullable=False)  # "pending", "succeeded", "failed", "canceled"

    # Stripe 응답
    stripe_response = Column(String(2048), nullable=True)  # JSON 응답 저장

    # 타임스탬프
    processed_at = Column(DateTime(timezone=True), nullable=True)

    # 관계 (TYPE_CHECKING)
    # payment = relationship("Payment", back_populates="transactions", foreign_keys=[payment_id])

    __table_args__ = (
        Index("idx_payment_transactions_payment_id", "payment_id"),
        Index("idx_payment_transactions_stripe_id", "stripe_transaction_id"),
        Index("idx_payment_transactions_status", "status"),
        Index("idx_payment_transactions_created_at", "created_at"),
    )


class RefundRequest(BaseModel):
    """Refund request model for user refund management.

    Attributes:
        payment_id: FK to payments table
        user_id: FK to users table (user who requested refund)
        requested_amount_usd: Requested refund amount in USD
        reason: Refund reason (technical_issue, user_request, other)
        description: Detailed description of refund reason
        status: Refund request status (pending, approved, rejected, completed, failed)
        approved_amount_usd: Approved refund amount in USD
        reviewed_by_admin_id: FK to users table (admin who reviewed)
        reviewed_at: Timestamp when reviewed
        review_notes: Admin review notes
        completed_at: Timestamp when refund completed
        transaction_id: Stripe refund transaction ID
    """
    __tablename__ = "refund_requests"

    # FK: Payment
    payment_id = Column(PG_UUID(as_uuid=True), ForeignKey("payments.id"), nullable=False)

    # FK: User (요청한 사용자)
    user_id = Column(PG_UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)

    # 환급 정보
    requested_amount_usd = Column(Numeric(10, 2), nullable=False)
    reason = Column(Enum(RefundRequestReason), nullable=False)
    description = Column(String(2048), nullable=True)  # 상세 설명

    # 처리 정보
    status = Column(Enum(RefundRequestStatus), default=RefundRequestStatus.PENDING, nullable=False)
    approved_amount_usd = Column(Numeric(10, 2), nullable=True)

    # 처리자 정보
    reviewed_by_admin_id = Column(PG_UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    reviewed_at = Column(DateTime(timezone=True), nullable=True)
    review_notes = Column(String(1024), nullable=True)

    # 완료 정보
    completed_at = Column(DateTime(timezone=True), nullable=True)
    transaction_id = Column(String(128), nullable=True)  # Stripe refund transaction ID

    # 관계 (TYPE_CHECKING)
    # payment = relationship("Payment", back_populates="refund_requests", foreign_keys=[payment_id])
    # user = relationship("User", foreign_keys=[user_id])
    # reviewed_by_admin = relationship("User", foreign_keys=[reviewed_by_admin_id])

    __table_args__ = (
        Index("idx_refund_requests_payment_id", "payment_id"),
        Index("idx_refund_requests_user_id", "user_id"),
        Index("idx_refund_requests_status", "status"),
        Index("idx_refund_requests_created_at", "created_at"),
    )
