"""
VEO Server - Payment Service

결제, 환불, 구독 관리 등 결제 관련 비즈니스 로직
"""

from typing import List, Optional, Literal
from uuid import UUID
from decimal import Decimal
from datetime import datetime, timedelta
from sqlalchemy import select, desc
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.payment import (
    Payment,
    PaymentMethod,
    PaymentStatus,
    Subscription,
    PlanType,
    SubscriptionStatus,
)
from app.models.user import User
from app.schemas.payment import PaymentCreate, PaymentRead, SubscriptionRead
from app.core.exceptions import (
    PaymentNotFound,
    UserNotFound,
    PaymentProcessingError,
    RefundRequestError,
)


class PaymentService:
    """Payment service for payment processing and subscription management"""

    @staticmethod
    async def create_payment(
        db: AsyncSession,
        payment_data: PaymentCreate
    ) -> PaymentRead:
        """
        Create a new payment record.

        Args:
            db: Database session
            payment_data: Payment creation data

        Returns:
            PaymentRead: Created payment data

        Raises:
            UserNotFound: If user does not exist
        """
        # Verify user exists
        stmt = select(User).where(User.id == payment_data.user_id)
        result = await db.execute(stmt)
        user = result.scalars().first()

        if not user:
            raise UserNotFound(f"User with id {payment_data.user_id} not found")

        # Create payment record
        new_payment = Payment(
            user_id=payment_data.user_id,
            payment_method_id=payment_data.payment_method_id,
            amount=float(payment_data.amount),
            currency=payment_data.currency,
            status=PaymentStatus.PENDING
        )
        db.add(new_payment)
        await db.commit()
        await db.refresh(new_payment)

        return PaymentRead(
            id=new_payment.id,
            user_id=new_payment.user_id,
            payment_method_id=new_payment.payment_method_id,
            amount=Decimal(str(new_payment.amount)),
            currency=new_payment.currency,
            status=new_payment.status.value.upper(),
            stripe_payment_intent_id=new_payment.stripe_payment_intent_id,
            created_at=new_payment.created_at,
            updated_at=new_payment.updated_at,
        )

    @staticmethod
    async def confirm_payment(
        db: AsyncSession,
        payment_id: UUID,
        stripe_payment_intent_id: str
    ) -> PaymentRead:
        """
        Confirm and process a payment (Stripe integration point).

        Args:
            db: Database session
            payment_id: Payment ID
            stripe_payment_intent_id: Stripe payment intent ID

        Returns:
            PaymentRead: Updated payment data

        Raises:
            PaymentNotFound: If payment does not exist
            PaymentProcessingError: If payment is already completed or failed
        """
        # Get payment
        stmt = select(Payment).where(Payment.id == payment_id)
        result = await db.execute(stmt)
        payment = result.scalars().first()

        if not payment:
            raise PaymentNotFound(f"Payment with id {payment_id} not found")

        # Check payment status
        if payment.status == PaymentStatus.COMPLETED:
            raise PaymentProcessingError(
                f"Payment {payment_id} is already completed"
            )

        if payment.status == PaymentStatus.FAILED:
            raise PaymentProcessingError(
                f"Payment {payment_id} has failed and cannot be confirmed"
            )

        # Update payment status (this is where Stripe API would be called)
        payment.status = PaymentStatus.COMPLETED
        payment.stripe_payment_intent_id = stripe_payment_intent_id

        await db.commit()
        await db.refresh(payment)

        return PaymentRead(
            id=payment.id,
            user_id=payment.user_id,
            payment_method_id=payment.payment_method_id,
            amount=Decimal(str(payment.amount)),
            currency=payment.currency,
            status=payment.status.value.upper(),
            stripe_payment_intent_id=payment.stripe_payment_intent_id,
            created_at=payment.created_at,
            updated_at=payment.updated_at,
        )

    @staticmethod
    async def refund_payment(
        db: AsyncSession,
        payment_id: UUID
    ) -> PaymentRead:
        """
        Refund a completed payment.

        Args:
            db: Database session
            payment_id: Payment ID

        Returns:
            PaymentRead: Updated payment data

        Raises:
            PaymentNotFound: If payment does not exist
            RefundRequestError: If payment is not in completed status
        """
        # Get payment
        stmt = select(Payment).where(Payment.id == payment_id)
        result = await db.execute(stmt)
        payment = result.scalars().first()

        if not payment:
            raise PaymentNotFound(f"Payment with id {payment_id} not found")

        # Only completed payments can be refunded
        if payment.status != PaymentStatus.COMPLETED:
            raise RefundRequestError(
                f"Payment {payment_id} must be completed to be refunded. "
                f"Current status: {payment.status.value}"
            )

        # Update payment status (this is where Stripe refund API would be called)
        payment.status = PaymentStatus.REFUNDED

        await db.commit()
        await db.refresh(payment)

        return PaymentRead(
            id=payment.id,
            user_id=payment.user_id,
            payment_method_id=payment.payment_method_id,
            amount=Decimal(str(payment.amount)),
            currency=payment.currency,
            status=payment.status.value.upper(),
            stripe_payment_intent_id=payment.stripe_payment_intent_id,
            created_at=payment.created_at,
            updated_at=payment.updated_at,
        )

    @staticmethod
    async def get_payment_history(
        db: AsyncSession,
        user_id: UUID,
        limit: int = 10
    ) -> List[PaymentRead]:
        """
        Get user's payment history.

        Args:
            db: Database session
            user_id: User ID
            limit: Maximum number of records to return

        Returns:
            List[PaymentRead]: List of payment records
        """
        stmt = (
            select(Payment)
            .where(Payment.user_id == user_id)
            .order_by(desc(Payment.created_at))
            .limit(limit)
        )
        result = await db.execute(stmt)
        payments = result.scalars().all()

        return [
            PaymentRead(
                id=payment.id,
                user_id=payment.user_id,
                payment_method_id=payment.payment_method_id,
                amount=Decimal(str(payment.amount)),
                currency=payment.currency,
                status=payment.status.value.upper(),
                stripe_payment_intent_id=payment.stripe_payment_intent_id,
                created_at=payment.created_at,
                updated_at=payment.updated_at,
            )
            for payment in payments
        ]

    @staticmethod
    async def manage_subscription(
        db: AsyncSession,
        user_id: UUID,
        action: Literal["create", "cancel", "upgrade", "downgrade"],
        plan_type: Optional[str] = None
    ) -> SubscriptionRead:
        """
        Manage user subscription.

        Args:
            db: Database session
            user_id: User ID
            action: Subscription action (create, cancel, upgrade, downgrade)
            plan_type: Plan type for create/upgrade/downgrade actions

        Returns:
            SubscriptionRead: Subscription data

        Raises:
            UserNotFound: If user does not exist
        """
        # Verify user exists
        stmt = select(User).where(User.id == user_id)
        result = await db.execute(stmt)
        user = result.scalars().first()

        if not user:
            raise UserNotFound(f"User with id {user_id} not found")

        if action == "create":
            # Create new subscription
            new_subscription = Subscription(
                user_id=user_id,
                plan_type=PlanType(plan_type.lower()),
                status=SubscriptionStatus.ACTIVE,
                current_period_end=datetime.utcnow() + timedelta(days=30)
            )
            db.add(new_subscription)
            await db.commit()
            await db.refresh(new_subscription)

            return SubscriptionRead(
                id=new_subscription.id,
                user_id=new_subscription.user_id,
                plan_type=new_subscription.plan_type.value.upper(),
                status=new_subscription.status.value.upper(),
                current_period_end=new_subscription.current_period_end,
                created_at=new_subscription.created_at,
                updated_at=new_subscription.updated_at,
            )

        elif action == "cancel":
            # Get existing subscription
            stmt = select(Subscription).where(
                Subscription.user_id == user_id,
                Subscription.status == SubscriptionStatus.ACTIVE
            )
            result = await db.execute(stmt)
            subscription = result.scalars().first()

            if subscription:
                subscription.status = SubscriptionStatus.CANCELLED
                await db.commit()
                await db.refresh(subscription)

                return SubscriptionRead(
                    id=subscription.id,
                    user_id=subscription.user_id,
                    plan_type=subscription.plan_type.value.upper(),
                    status=subscription.status.value.upper(),
                    current_period_end=subscription.current_period_end,
                    created_at=subscription.created_at,
                    updated_at=subscription.updated_at,
                )

        # For upgrade/downgrade actions (simplified implementation)
        elif action in ["upgrade", "downgrade"]:
            stmt = select(Subscription).where(
                Subscription.user_id == user_id,
                Subscription.status == SubscriptionStatus.ACTIVE
            )
            result = await db.execute(stmt)
            subscription = result.scalars().first()

            if subscription and plan_type:
                subscription.plan_type = PlanType(plan_type.lower())
                await db.commit()
                await db.refresh(subscription)

                return SubscriptionRead(
                    id=subscription.id,
                    user_id=subscription.user_id,
                    plan_type=subscription.plan_type.value.upper(),
                    status=subscription.status.value.upper(),
                    current_period_end=subscription.current_period_end,
                    created_at=subscription.created_at,
                    updated_at=subscription.updated_at,
                )
