"""
VEO Server - Payment Models

결제 관련 SQLAlchemy ORM 모델
"""

from datetime import datetime
from sqlalchemy import Column, String, Float, Boolean, ForeignKey, DateTime, Enum
from sqlalchemy.orm import relationship
import uuid
import enum

from app.core.database import Base
from app.models.types import GUID


class PaymentProvider(str, enum.Enum):
    """결제 제공자"""
    STRIPE = "stripe"
    PAYPAL = "paypal"
    CREDIT_CARD = "credit_card"


class PaymentStatus(str, enum.Enum):
    """결제 상태"""
    PENDING = "pending"
    COMPLETED = "completed"
    FAILED = "failed"
    REFUNDED = "refunded"


class PaymentMethod(Base):
    """결제 수단 모델"""
    __tablename__ = "payment_methods"

    id = Column(GUID, primary_key=True, default=uuid.uuid4)
    user_id = Column(GUID, ForeignKey("users.id"), nullable=False)

    provider = Column(Enum(PaymentProvider), nullable=False, default=PaymentProvider.STRIPE)
    provider_id = Column(String(255), nullable=False)  # Stripe customer ID, PayPal account ID, etc.

    is_default = Column(Boolean, nullable=False, default=False)

    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at = Column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)

    # 관계
    user = relationship("User", back_populates="payment_methods")
    payments = relationship("Payment", back_populates="payment_method", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<PaymentMethod(id={self.id}, user_id={self.user_id}, provider={self.provider})>"


class Payment(Base):
    """결제 기록 모델"""
    __tablename__ = "payments"

    id = Column(GUID, primary_key=True, default=uuid.uuid4)
    user_id = Column(GUID, ForeignKey("users.id"), nullable=False)
    payment_method_id = Column(GUID, ForeignKey("payment_methods.id"), nullable=True)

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


class Invoice(Base):
    """송장 모델"""
    __tablename__ = "invoices"

    id = Column(GUID, primary_key=True, default=uuid.uuid4)
    payment_id = Column(GUID, ForeignKey("payments.id"), nullable=False, unique=True)

    invoice_number = Column(String(50), nullable=False, unique=True)  # INV-YYYYMMDD-XXXXXX
    total_amount = Column(Float, nullable=False)
    tax = Column(Float, nullable=False, default=0.0)

    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at = Column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)

    # 관계
    payment = relationship("Payment", back_populates="invoice")

    def __repr__(self):
        return f"<Invoice(id={self.id}, invoice_number={self.invoice_number}, total_amount={self.total_amount})>"


class PlanType(str, enum.Enum):
    """구독 플랜 타입"""
    FREE = "free"
    PRO = "pro"
    ENTERPRISE = "enterprise"


class SubscriptionStatus(str, enum.Enum):
    """구독 상태"""
    ACTIVE = "active"
    CANCELLED = "cancelled"
    EXPIRED = "expired"
    TRIAL = "trial"


class Subscription(Base):
    """구독 정보 모델"""
    __tablename__ = "subscriptions"

    id = Column(GUID, primary_key=True, default=uuid.uuid4)
    user_id = Column(GUID, ForeignKey("users.id"), nullable=False)

    plan_type = Column(Enum(PlanType), nullable=False, default=PlanType.FREE)
    status = Column(Enum(SubscriptionStatus), nullable=False, default=SubscriptionStatus.ACTIVE)

    current_period_end = Column(DateTime, nullable=True)  # 현재 구독 기간 종료일

    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at = Column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)

    # 관계
    user = relationship("User", back_populates="subscriptions")

    def __repr__(self):
        return f"<Subscription(id={self.id}, user_id={self.user_id}, plan_type={self.plan_type}, status={self.status})>"
