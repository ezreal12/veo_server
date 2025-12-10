"""
VEO Server - Payment Models Test Suite

PaymentMethod, Payment, Invoice, Subscription 모델 테스트
"""

import pytest
from datetime import datetime, timedelta
from uuid import uuid4
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import IntegrityError

from app.models.payment import (
    PaymentMethod,
    Payment,
    Invoice,
    Subscription,
    PaymentProvider,
    PaymentStatus,
    PlanType,
    SubscriptionStatus,
)
from app.models.user import User
from app.core.security import hash_password


# ============================================================================
# PaymentMethod Model Tests
# ============================================================================

@pytest.mark.asyncio
async def test_payment_method_creation(test_db):
    """결제 수단 생성 테스트"""
    async with test_db() as session:
        # User 생성
        user = User(
            email="payment_user@example.com",
            password_hash=hash_password("Pass123!")
        )
        session.add(user)
        await session.commit()
        await session.refresh(user)

        # PaymentMethod 생성
        payment_method = PaymentMethod(
            user_id=user.id,
            provider=PaymentProvider.STRIPE,
            provider_id="cus_stripe123",
            is_default=True
        )
        session.add(payment_method)
        await session.commit()
        await session.refresh(payment_method)

        # 검증
        assert payment_method.id is not None
        assert payment_method.user_id == user.id
        assert payment_method.provider == PaymentProvider.STRIPE
        assert payment_method.provider_id == "cus_stripe123"
        assert payment_method.is_default is True
        assert payment_method.created_at is not None
        assert isinstance(payment_method.created_at, datetime)


@pytest.mark.asyncio
async def test_payment_method_default_values(test_db):
    """결제 수단 기본값 테스트"""
    async with test_db() as session:
        user = User(
            email="default_payment@example.com",
            password_hash=hash_password("Pass123!")
        )
        session.add(user)
        await session.commit()
        await session.refresh(user)

        payment_method = PaymentMethod(
            user_id=user.id,
            provider_id="cus_default123"
        )
        session.add(payment_method)
        await session.commit()
        await session.refresh(payment_method)

        # 기본값 검증
        assert payment_method.provider == PaymentProvider.STRIPE
        assert payment_method.is_default is False
        assert payment_method.created_at is not None
        assert payment_method.updated_at is not None


# ============================================================================
# Payment Model Tests
# ============================================================================

@pytest.mark.asyncio
async def test_payment_creation(test_db):
    """결제 기록 생성 테스트"""
    async with test_db() as session:
        # User 생성
        user = User(
            email="payment_test@example.com",
            password_hash=hash_password("Pass123!")
        )
        session.add(user)
        await session.commit()
        await session.refresh(user)

        # PaymentMethod 생성
        payment_method = PaymentMethod(
            user_id=user.id,
            provider=PaymentProvider.STRIPE,
            provider_id="cus_stripe456"
        )
        session.add(payment_method)
        await session.commit()
        await session.refresh(payment_method)

        # Payment 생성
        payment = Payment(
            user_id=user.id,
            payment_method_id=payment_method.id,
            amount=99.99,
            currency="USD",
            status=PaymentStatus.COMPLETED,
            stripe_payment_intent_id="pi_stripe123"
        )
        session.add(payment)
        await session.commit()
        await session.refresh(payment)

        # 검증
        assert payment.id is not None
        assert payment.user_id == user.id
        assert payment.payment_method_id == payment_method.id
        assert payment.amount == 99.99
        assert payment.currency == "USD"
        assert payment.status == PaymentStatus.COMPLETED
        assert payment.stripe_payment_intent_id == "pi_stripe123"
        assert payment.created_at is not None


@pytest.mark.asyncio
async def test_payment_default_values(test_db):
    """결제 기록 기본값 테스트"""
    async with test_db() as session:
        user = User(
            email="payment_defaults@example.com",
            password_hash=hash_password("Pass123!")
        )
        session.add(user)
        await session.commit()
        await session.refresh(user)

        payment = Payment(
            user_id=user.id,
            amount=50.00
        )
        session.add(payment)
        await session.commit()
        await session.refresh(payment)

        # 기본값 검증
        assert payment.currency == "USD"
        assert payment.status == PaymentStatus.PENDING
        assert payment.payment_method_id is None
        assert payment.stripe_payment_intent_id is None


@pytest.mark.asyncio
async def test_payment_status_enum(test_db):
    """결제 상태 Enum 테스트"""
    async with test_db() as session:
        user = User(
            email="payment_status@example.com",
            password_hash=hash_password("Pass123!")
        )
        session.add(user)
        await session.commit()
        await session.refresh(user)

        # 모든 상태 테스트
        statuses = [
            PaymentStatus.PENDING,
            PaymentStatus.COMPLETED,
            PaymentStatus.FAILED,
            PaymentStatus.REFUNDED
        ]

        for status in statuses:
            payment = Payment(
                user_id=user.id,
                amount=10.00,
                status=status
            )
            session.add(payment)
            await session.commit()
            await session.refresh(payment)

            assert payment.status == status


# ============================================================================
# Invoice Model Tests
# ============================================================================

@pytest.mark.asyncio
async def test_invoice_creation(test_db):
    """송장 생성 테스트"""
    async with test_db() as session:
        # User 생성
        user = User(
            email="invoice_test@example.com",
            password_hash=hash_password("Pass123!")
        )
        session.add(user)
        await session.commit()
        await session.refresh(user)

        # Payment 생성
        payment = Payment(
            user_id=user.id,
            amount=99.99,
            status=PaymentStatus.COMPLETED
        )
        session.add(payment)
        await session.commit()
        await session.refresh(payment)

        # Invoice 생성
        invoice = Invoice(
            payment_id=payment.id,
            invoice_number="INV-20251210-000001",
            total_amount=99.99,
            tax=9.99
        )
        session.add(invoice)
        await session.commit()
        await session.refresh(invoice)

        # 검증
        assert invoice.id is not None
        assert invoice.payment_id == payment.id
        assert invoice.invoice_number == "INV-20251210-000001"
        assert invoice.total_amount == 99.99
        assert invoice.tax == 9.99
        assert invoice.created_at is not None


@pytest.mark.asyncio
async def test_invoice_unique_invoice_number(test_db):
    """송장 번호 유니크 제약 테스트"""
    async with test_db() as session:
        user = User(
            email="invoice_unique@example.com",
            password_hash=hash_password("Pass123!")
        )
        session.add(user)
        await session.commit()
        await session.refresh(user)

        payment1 = Payment(user_id=user.id, amount=50.00)
        session.add(payment1)
        await session.commit()
        await session.refresh(payment1)

        invoice1 = Invoice(
            payment_id=payment1.id,
            invoice_number="INV-DUPLICATE-001",
            total_amount=50.00
        )
        session.add(invoice1)
        await session.commit()

    # 중복 송장 번호 생성 시도
    async with test_db() as session:
        payment2 = Payment(user_id=user.id, amount=60.00)
        session.add(payment2)
        await session.commit()
        await session.refresh(payment2)

        invoice2 = Invoice(
            payment_id=payment2.id,
            invoice_number="INV-DUPLICATE-001",  # 중복
            total_amount=60.00
        )
        session.add(invoice2)

        with pytest.raises(IntegrityError):
            await session.commit()


@pytest.mark.asyncio
async def test_invoice_payment_relationship(test_db):
    """송장-결제 관계 테스트"""
    async with test_db() as session:
        user = User(
            email="invoice_relation@example.com",
            password_hash=hash_password("Pass123!")
        )
        session.add(user)
        await session.commit()
        await session.refresh(user)

        payment = Payment(user_id=user.id, amount=100.00)
        invoice = Invoice(
            invoice_number="INV-REL-001",
            total_amount=100.00
        )
        payment.invoice = invoice

        session.add(payment)
        await session.commit()
        await session.refresh(payment)

        # 관계 검증
        assert payment.invoice is not None
        assert payment.invoice.invoice_number == "INV-REL-001"
        assert payment.invoice.payment_id == payment.id


# ============================================================================
# Subscription Model Tests
# ============================================================================

@pytest.mark.asyncio
async def test_subscription_creation(test_db):
    """구독 정보 생성 테스트"""
    async with test_db() as session:
        user = User(
            email="subscription_test@example.com",
            password_hash=hash_password("Pass123!")
        )
        session.add(user)
        await session.commit()
        await session.refresh(user)

        subscription = Subscription(
            user_id=user.id,
            plan_type=PlanType.PRO,
            status=SubscriptionStatus.ACTIVE,
            current_period_end=datetime.utcnow() + timedelta(days=30)
        )
        session.add(subscription)
        await session.commit()
        await session.refresh(subscription)

        # 검증
        assert subscription.id is not None
        assert subscription.user_id == user.id
        assert subscription.plan_type == PlanType.PRO
        assert subscription.status == SubscriptionStatus.ACTIVE
        assert subscription.current_period_end is not None
        assert subscription.created_at is not None


@pytest.mark.asyncio
async def test_subscription_default_values(test_db):
    """구독 정보 기본값 테스트"""
    async with test_db() as session:
        user = User(
            email="subscription_defaults@example.com",
            password_hash=hash_password("Pass123!")
        )
        session.add(user)
        await session.commit()
        await session.refresh(user)

        subscription = Subscription(user_id=user.id)
        session.add(subscription)
        await session.commit()
        await session.refresh(subscription)

        # 기본값 검증
        assert subscription.plan_type == PlanType.FREE
        assert subscription.status == SubscriptionStatus.ACTIVE
        assert subscription.current_period_end is None


@pytest.mark.asyncio
async def test_subscription_plan_types(test_db):
    """구독 플랜 타입 Enum 테스트"""
    async with test_db() as session:
        user = User(
            email="subscription_plans@example.com",
            password_hash=hash_password("Pass123!")
        )
        session.add(user)
        await session.commit()
        await session.refresh(user)

        # 모든 플랜 타입 테스트
        plans = [PlanType.FREE, PlanType.PRO, PlanType.ENTERPRISE]

        for plan in plans:
            subscription = Subscription(
                user_id=user.id,
                plan_type=plan
            )
            session.add(subscription)
            await session.commit()
            await session.refresh(subscription)

            assert subscription.plan_type == plan


@pytest.mark.asyncio
async def test_subscription_status_enum(test_db):
    """구독 상태 Enum 테스트"""
    async with test_db() as session:
        user = User(
            email="subscription_status@example.com",
            password_hash=hash_password("Pass123!")
        )
        session.add(user)
        await session.commit()
        await session.refresh(user)

        # 모든 상태 테스트
        statuses = [
            SubscriptionStatus.ACTIVE,
            SubscriptionStatus.CANCELLED,
            SubscriptionStatus.EXPIRED,
            SubscriptionStatus.TRIAL
        ]

        for status in statuses:
            subscription = Subscription(
                user_id=user.id,
                status=status
            )
            session.add(subscription)
            await session.commit()
            await session.refresh(subscription)

            assert subscription.status == status


# ============================================================================
# Integration Tests
# ============================================================================

@pytest.mark.asyncio
async def test_complete_payment_flow(test_db):
    """완전한 결제 플로우 통합 테스트"""
    async with test_db() as session:
        # 1. User 생성
        user = User(
            email="complete_flow@example.com",
            password_hash=hash_password("Pass123!")
        )
        session.add(user)
        await session.commit()
        await session.refresh(user)

        # 2. PaymentMethod 생성
        payment_method = PaymentMethod(
            user_id=user.id,
            provider=PaymentProvider.STRIPE,
            provider_id="cus_complete123",
            is_default=True
        )
        session.add(payment_method)
        await session.commit()
        await session.refresh(payment_method)

        # 3. Payment 생성
        payment = Payment(
            user_id=user.id,
            payment_method_id=payment_method.id,
            amount=199.99,
            currency="USD",
            status=PaymentStatus.COMPLETED,
            stripe_payment_intent_id="pi_complete123"
        )
        session.add(payment)
        await session.commit()
        await session.refresh(payment)

        # 4. Invoice 생성
        invoice = Invoice(
            payment_id=payment.id,
            invoice_number="INV-20251210-COMPLETE",
            total_amount=199.99,
            tax=19.99
        )
        session.add(invoice)
        await session.commit()
        await session.refresh(invoice)

        # 5. Subscription 생성
        subscription = Subscription(
            user_id=user.id,
            plan_type=PlanType.PRO,
            status=SubscriptionStatus.ACTIVE,
            current_period_end=datetime.utcnow() + timedelta(days=30)
        )
        session.add(subscription)
        await session.commit()
        await session.refresh(subscription)

        # 통합 검증
        assert payment_method.user_id == user.id
        assert payment.payment_method_id == payment_method.id
        assert invoice.payment_id == payment.id
        assert subscription.user_id == user.id
        assert payment.status == PaymentStatus.COMPLETED
        assert subscription.status == SubscriptionStatus.ACTIVE
