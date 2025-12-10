"""
Tests for PaymentService

결제, 환불, 구독 관리 등 결제 서비스 테스트
"""

import pytest
from uuid import uuid4
from decimal import Decimal
from datetime import datetime, timedelta
from sqlalchemy.ext.asyncio import AsyncSession

from app.services.payment import PaymentService
from app.models.user import User
from app.models.payment import (
    Payment,
    PaymentMethod,
    PaymentProvider,
    PaymentStatus,
    Subscription,
    PlanType,
    SubscriptionStatus,
)
from app.schemas.payment import PaymentCreate, SubscriptionCreate
from app.core.exceptions import (
    PaymentNotFound,
    UserNotFound,
    PaymentProcessingError,
    RefundRequestError,
)


# ============================================================================
# Test: create_payment
# ============================================================================

@pytest.mark.asyncio
async def test_create_payment_success(db_session: AsyncSession):
    """Test successful payment creation"""
    # Create test user
    user = User(
        id=uuid4(),
        email="payment@example.com",
        password_hash="hashed_password",
        is_active=True
    )
    db_session.add(user)
    await db_session.commit()

    # Create payment method
    payment_method = PaymentMethod(
        id=uuid4(),
        user_id=user.id,
        provider=PaymentProvider.STRIPE,
        provider_id="pm_123456789",
        is_default=True
    )
    db_session.add(payment_method)
    await db_session.commit()

    # Create payment
    payment_data = PaymentCreate(
        user_id=user.id,
        payment_method_id=payment_method.id,
        amount=Decimal("99.99"),
        currency="USD"
    )

    result = await PaymentService.create_payment(db_session, payment_data)

    assert result.user_id == user.id
    assert result.payment_method_id == payment_method.id
    assert result.amount == Decimal("99.99")
    assert result.currency == "USD"
    assert result.status == "PENDING"
    assert result.id is not None


@pytest.mark.asyncio
async def test_create_payment_user_not_found(db_session: AsyncSession):
    """Test payment creation with non-existent user"""
    payment_data = PaymentCreate(
        user_id=uuid4(),
        payment_method_id=uuid4(),
        amount=Decimal("99.99"),
        currency="USD"
    )

    with pytest.raises(UserNotFound):
        await PaymentService.create_payment(db_session, payment_data)


# ============================================================================
# Test: confirm_payment
# ============================================================================

@pytest.mark.asyncio
async def test_confirm_payment_success(db_session: AsyncSession):
    """Test successful payment confirmation"""
    # Create test user
    user = User(
        id=uuid4(),
        email="confirm@example.com",
        password_hash="hashed_password",
        is_active=True
    )
    db_session.add(user)
    await db_session.commit()

    # Create payment
    payment = Payment(
        id=uuid4(),
        user_id=user.id,
        amount=Decimal("99.99"),
        currency="USD",
        status=PaymentStatus.PENDING,
        stripe_payment_intent_id="pi_123456789"
    )
    db_session.add(payment)
    await db_session.commit()

    # Confirm payment
    result = await PaymentService.confirm_payment(
        db_session,
        payment.id,
        "pi_123456789"
    )

    assert result.id == payment.id
    assert result.status == "COMPLETED"
    assert result.stripe_payment_intent_id == "pi_123456789"


@pytest.mark.asyncio
async def test_confirm_payment_not_found(db_session: AsyncSession):
    """Test payment confirmation with non-existent payment"""
    with pytest.raises(PaymentNotFound):
        await PaymentService.confirm_payment(
            db_session,
            uuid4(),
            "pi_nonexistent"
        )


@pytest.mark.asyncio
async def test_confirm_payment_already_completed(db_session: AsyncSession):
    """Test confirming already completed payment"""
    # Create test user
    user = User(
        id=uuid4(),
        email="already@example.com",
        password_hash="hashed_password",
        is_active=True
    )
    db_session.add(user)
    await db_session.commit()

    # Create already completed payment
    payment = Payment(
        id=uuid4(),
        user_id=user.id,
        amount=Decimal("99.99"),
        currency="USD",
        status=PaymentStatus.COMPLETED,
        stripe_payment_intent_id="pi_already_completed"
    )
    db_session.add(payment)
    await db_session.commit()

    # Try to confirm again
    with pytest.raises(PaymentProcessingError):
        await PaymentService.confirm_payment(
            db_session,
            payment.id,
            "pi_already_completed"
        )


# ============================================================================
# Test: refund_payment
# ============================================================================

@pytest.mark.asyncio
async def test_refund_payment_success(db_session: AsyncSession):
    """Test successful payment refund"""
    # Create test user
    user = User(
        id=uuid4(),
        email="refund@example.com",
        password_hash="hashed_password",
        is_active=True
    )
    db_session.add(user)
    await db_session.commit()

    # Create completed payment
    payment = Payment(
        id=uuid4(),
        user_id=user.id,
        amount=Decimal("99.99"),
        currency="USD",
        status=PaymentStatus.COMPLETED,
        stripe_payment_intent_id="pi_refundable"
    )
    db_session.add(payment)
    await db_session.commit()

    # Refund payment
    result = await PaymentService.refund_payment(db_session, payment.id)

    assert result.id == payment.id
    assert result.status == "REFUNDED"


@pytest.mark.asyncio
async def test_refund_payment_not_completed(db_session: AsyncSession):
    """Test refunding non-completed payment"""
    # Create test user
    user = User(
        id=uuid4(),
        email="pending@example.com",
        password_hash="hashed_password",
        is_active=True
    )
    db_session.add(user)
    await db_session.commit()

    # Create pending payment
    payment = Payment(
        id=uuid4(),
        user_id=user.id,
        amount=Decimal("99.99"),
        currency="USD",
        status=PaymentStatus.PENDING
    )
    db_session.add(payment)
    await db_session.commit()

    # Try to refund
    with pytest.raises(RefundRequestError):
        await PaymentService.refund_payment(db_session, payment.id)


# ============================================================================
# Test: get_payment_history
# ============================================================================

@pytest.mark.asyncio
async def test_get_payment_history_success(db_session: AsyncSession):
    """Test retrieving payment history"""
    # Create test user
    user = User(
        id=uuid4(),
        email="history@example.com",
        password_hash="hashed_password",
        is_active=True
    )
    db_session.add(user)
    await db_session.commit()

    # Create multiple payments
    for i in range(3):
        payment = Payment(
            id=uuid4(),
            user_id=user.id,
            amount=Decimal(f"{10 + i}.00"),
            currency="USD",
            status=PaymentStatus.COMPLETED
        )
        db_session.add(payment)

    await db_session.commit()

    # Get payment history
    result = await PaymentService.get_payment_history(db_session, user.id, limit=10)

    assert len(result) == 3
    # Should be ordered by created_at desc
    assert result[0].amount >= result[1].amount


@pytest.mark.asyncio
async def test_get_payment_history_limit(db_session: AsyncSession):
    """Test payment history with limit"""
    # Create test user
    user = User(
        id=uuid4(),
        email="limit@example.com",
        password_hash="hashed_password",
        is_active=True
    )
    db_session.add(user)
    await db_session.commit()

    # Create 5 payments
    for i in range(5):
        payment = Payment(
            id=uuid4(),
            user_id=user.id,
            amount=Decimal("10.00"),
            currency="USD",
            status=PaymentStatus.COMPLETED
        )
        db_session.add(payment)

    await db_session.commit()

    # Get payment history with limit=2
    result = await PaymentService.get_payment_history(db_session, user.id, limit=2)

    assert len(result) == 2


# ============================================================================
# Test: manage_subscription
# ============================================================================

@pytest.mark.asyncio
async def test_create_subscription_success(db_session: AsyncSession):
    """Test successful subscription creation"""
    # Create test user
    user = User(
        id=uuid4(),
        email="subscribe@example.com",
        password_hash="hashed_password",
        is_active=True
    )
    db_session.add(user)
    await db_session.commit()

    # Create subscription
    subscription_data = SubscriptionCreate(
        user_id=user.id,
        plan_type="PRO"
    )

    result = await PaymentService.manage_subscription(
        db_session,
        user.id,
        action="create",
        plan_type="PRO"
    )

    assert result.user_id == user.id
    assert result.plan_type == "PRO"
    assert result.status == "ACTIVE"
    assert result.current_period_end is not None


@pytest.mark.asyncio
async def test_cancel_subscription_success(db_session: AsyncSession):
    """Test successful subscription cancellation"""
    # Create test user
    user = User(
        id=uuid4(),
        email="cancel@example.com",
        password_hash="hashed_password",
        is_active=True
    )
    db_session.add(user)
    await db_session.commit()

    # Create active subscription
    subscription = Subscription(
        id=uuid4(),
        user_id=user.id,
        plan_type=PlanType.PRO,
        status=SubscriptionStatus.ACTIVE,
        current_period_end=datetime.utcnow() + timedelta(days=30)
    )
    db_session.add(subscription)
    await db_session.commit()

    # Cancel subscription
    result = await PaymentService.manage_subscription(
        db_session,
        user.id,
        action="cancel"
    )

    assert result.user_id == user.id
    assert result.status == "CANCELLED"


@pytest.mark.asyncio
async def test_get_payment_history_empty(db_session: AsyncSession):
    """Test payment history for user with no payments"""
    # Create test user
    user = User(
        id=uuid4(),
        email="nopayments@example.com",
        password_hash="hashed_password",
        is_active=True
    )
    db_session.add(user)
    await db_session.commit()

    # Get payment history
    result = await PaymentService.get_payment_history(db_session, user.id, limit=10)

    assert len(result) == 0
