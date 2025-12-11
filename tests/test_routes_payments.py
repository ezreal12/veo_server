"""
Tests for Payments Router Endpoints

Complete test suite for 5 payment endpoints with success/error cases
Minimum 12-15 test cases covering all scenarios
"""
import pytest
import pytest_asyncio
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
from uuid import uuid4
from decimal import Decimal
from datetime import datetime, timedelta

from app.main import app
from app.models.user import User
from app.models.payment import Payment, PaymentStatus, Subscription, PlanType, SubscriptionStatus
from app.core.security import create_access_token, hash_password
from app.core.database import get_db


@pytest_asyncio.fixture
async def test_client(db_session: AsyncSession):
    """Create test client with database session override"""
    async def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    async with AsyncClient(app=app, base_url="http://test") as client:
        yield client

    # Clean up
    app.dependency_overrides.clear()


@pytest_asyncio.fixture
async def test_user(db_session: AsyncSession):
    """Create test user"""
    user = User(
        email="paymentuser@example.com",
        password_hash=hash_password("TestPass123"),
        is_active=True
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)

    # Create access token
    token = create_access_token(user_id=str(user.id))

    return {"user": user, "token": token}


@pytest_asyncio.fixture
async def test_payment(db_session: AsyncSession, test_user: dict):
    """Create test payment"""
    payment = Payment(
        user_id=test_user["user"].id,
        payment_method_id=uuid4(),
        amount=100.0,
        currency="USD",
        status=PaymentStatus.PENDING
    )
    db_session.add(payment)
    await db_session.commit()
    await db_session.refresh(payment)

    return payment


class TestCreatePayment:
    """Tests for POST /payments/create endpoint"""

    @pytest.mark.asyncio
    async def test_create_payment_success(
        self,
        test_client: AsyncClient,
        test_user: dict
    ):
        """Test successfully create a payment"""
        token = test_user["token"]
        user_id = str(test_user["user"].id)
        payment_method_id = str(uuid4())

        response = await test_client.post(
            "/payments/create",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "user_id": user_id,
                "payment_method_id": payment_method_id,
                "amount": "50.00",
                "currency": "USD"
            }
        )

        assert response.status_code == 201
        data = response.json()
        assert "data" in data
        # Decimal may be returned as "50.0" or "50.00"
        assert float(data["data"]["amount"]) == 50.0
        assert data["data"]["currency"] == "USD"
        assert data["data"]["status"] == "PENDING"
        assert "id" in data["data"]

    @pytest.mark.asyncio
    async def test_create_payment_negative_amount(
        self,
        test_client: AsyncClient,
        test_user: dict
    ):
        """Test create payment fails with negative amount"""
        token = test_user["token"]
        user_id = str(test_user["user"].id)

        response = await test_client.post(
            "/payments/create",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "user_id": user_id,
                "payment_method_id": str(uuid4()),
                "amount": "-10.00",
                "currency": "USD"
            }
        )
        assert response.status_code == 422  # Validation error

    @pytest.mark.asyncio
    async def test_create_payment_no_auth(self, test_client: AsyncClient):
        """Test create payment fails without authentication"""
        response = await test_client.post(
            "/payments/create",
            json={
                "user_id": str(uuid4()),
                "payment_method_id": str(uuid4()),
                "amount": "50.00",
                "currency": "USD"
            }
        )
        assert response.status_code == 403


class TestConfirmPayment:
    """Tests for POST /payments/{payment_id}/confirm endpoint"""

    @pytest.mark.asyncio
    async def test_confirm_payment_success(
        self,
        test_client: AsyncClient,
        test_user: dict,
        test_payment: Payment
    ):
        """Test successfully confirm a payment"""
        token = test_user["token"]
        payment_id = str(test_payment.id)

        response = await test_client.post(
            f"/payments/{payment_id}/confirm",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "stripe_payment_intent_id": "pi_test_12345"
            }
        )

        assert response.status_code == 200
        data = response.json()
        assert "data" in data
        assert data["data"]["status"] == "COMPLETED"
        assert data["data"]["stripe_payment_intent_id"] == "pi_test_12345"

    @pytest.mark.asyncio
    async def test_confirm_payment_not_found(
        self,
        test_client: AsyncClient,
        test_user: dict
    ):
        """Test confirm payment fails when payment doesn't exist"""
        token = test_user["token"]
        fake_payment_id = str(uuid4())

        response = await test_client.post(
            f"/payments/{fake_payment_id}/confirm",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "stripe_payment_intent_id": "pi_test_12345"
            }
        )

        assert response.status_code == 404
        data = response.json()
        assert "error" in data
        assert data["error"]["code"] == "PAYMENT_NOT_FOUND"

    @pytest.mark.asyncio
    async def test_confirm_payment_already_completed(
        self,
        test_client: AsyncClient,
        test_user: dict,
        db_session: AsyncSession
    ):
        """Test confirm payment fails when already completed"""
        # Create a completed payment
        payment = Payment(
            user_id=test_user["user"].id,
            payment_method_id=uuid4(),
            amount=100.0,
            currency="USD",
            status=PaymentStatus.COMPLETED,
            stripe_payment_intent_id="pi_existing"
        )
        db_session.add(payment)
        await db_session.commit()
        await db_session.refresh(payment)

        token = test_user["token"]

        response = await test_client.post(
            f"/payments/{str(payment.id)}/confirm",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "stripe_payment_intent_id": "pi_test_new"
            }
        )

        assert response.status_code == 502
        data = response.json()
        assert "error" in data
        assert data["error"]["code"] == "PAYMENT_PROCESSING_ERROR"

    @pytest.mark.asyncio
    async def test_confirm_payment_no_auth(
        self,
        test_client: AsyncClient,
        test_payment: Payment
    ):
        """Test confirm payment fails without authentication"""
        payment_id = str(test_payment.id)

        response = await test_client.post(
            f"/payments/{payment_id}/confirm",
            json={
                "stripe_payment_intent_id": "pi_test_12345"
            }
        )
        assert response.status_code == 403


class TestRefundPayment:
    """Tests for POST /payments/{payment_id}/refund endpoint"""

    @pytest.mark.asyncio
    async def test_refund_payment_success(
        self,
        test_client: AsyncClient,
        test_user: dict,
        db_session: AsyncSession
    ):
        """Test successfully refund a completed payment"""
        # Create a completed payment
        payment = Payment(
            user_id=test_user["user"].id,
            payment_method_id=uuid4(),
            amount=100.0,
            currency="USD",
            status=PaymentStatus.COMPLETED,
            stripe_payment_intent_id="pi_completed"
        )
        db_session.add(payment)
        await db_session.commit()
        await db_session.refresh(payment)

        token = test_user["token"]

        response = await test_client.post(
            f"/payments/{str(payment.id)}/refund",
            headers={"Authorization": f"Bearer {token}"}
        )

        assert response.status_code == 200
        data = response.json()
        assert "data" in data
        assert data["data"]["status"] == "REFUNDED"

    @pytest.mark.asyncio
    async def test_refund_payment_not_found(
        self,
        test_client: AsyncClient,
        test_user: dict
    ):
        """Test refund payment fails when payment doesn't exist"""
        token = test_user["token"]
        fake_payment_id = str(uuid4())

        response = await test_client.post(
            f"/payments/{fake_payment_id}/refund",
            headers={"Authorization": f"Bearer {token}"}
        )

        assert response.status_code == 404
        data = response.json()
        assert "error" in data
        assert data["error"]["code"] == "PAYMENT_NOT_FOUND"

    @pytest.mark.asyncio
    async def test_refund_payment_invalid_status(
        self,
        test_client: AsyncClient,
        test_user: dict,
        test_payment: Payment
    ):
        """Test refund payment fails when payment is not completed"""
        token = test_user["token"]

        response = await test_client.post(
            f"/payments/{str(test_payment.id)}/refund",
            headers={"Authorization": f"Bearer {token}"}
        )

        assert response.status_code == 400
        data = response.json()
        assert "error" in data
        assert data["error"]["code"] == "REFUND_ERROR"

    @pytest.mark.asyncio
    async def test_refund_payment_no_auth(
        self,
        test_client: AsyncClient,
        test_payment: Payment
    ):
        """Test refund payment fails without authentication"""
        response = await test_client.post(
            f"/payments/{str(test_payment.id)}/refund"
        )
        assert response.status_code == 403


class TestGetPaymentHistory:
    """Tests for GET /payments/history endpoint"""

    @pytest.mark.asyncio
    async def test_get_payment_history_success(
        self,
        test_client: AsyncClient,
        test_user: dict,
        db_session: AsyncSession
    ):
        """Test successfully get payment history"""
        # Create multiple payments
        for i in range(3):
            payment = Payment(
                user_id=test_user["user"].id,
                payment_method_id=uuid4(),
                amount=50.0 + i * 10,
                currency="USD",
                status=PaymentStatus.COMPLETED
            )
            db_session.add(payment)
        await db_session.commit()

        token = test_user["token"]

        response = await test_client.get(
            "/payments/history",
            headers={"Authorization": f"Bearer {token}"}
        )

        assert response.status_code == 200
        data = response.json()
        assert "data" in data
        assert isinstance(data["data"], list)
        assert len(data["data"]) >= 3

    @pytest.mark.asyncio
    async def test_get_payment_history_with_limit(
        self,
        test_client: AsyncClient,
        test_user: dict,
        db_session: AsyncSession
    ):
        """Test get payment history with limit parameter"""
        # Create multiple payments
        for i in range(5):
            payment = Payment(
                user_id=test_user["user"].id,
                payment_method_id=uuid4(),
                amount=50.0,
                currency="USD",
                status=PaymentStatus.COMPLETED
            )
            db_session.add(payment)
        await db_session.commit()

        token = test_user["token"]

        response = await test_client.get(
            "/payments/history?limit=3",
            headers={"Authorization": f"Bearer {token}"}
        )

        assert response.status_code == 200
        data = response.json()
        assert len(data["data"]) == 3

    @pytest.mark.asyncio
    async def test_get_payment_history_empty(
        self,
        test_client: AsyncClient,
        test_user: dict
    ):
        """Test get payment history returns empty list for new user"""
        token = test_user["token"]

        response = await test_client.get(
            "/payments/history",
            headers={"Authorization": f"Bearer {token}"}
        )

        assert response.status_code == 200
        data = response.json()
        assert "data" in data
        assert isinstance(data["data"], list)
        assert len(data["data"]) == 0

    @pytest.mark.asyncio
    async def test_get_payment_history_no_auth(self, test_client: AsyncClient):
        """Test get payment history fails without authentication"""
        response = await test_client.get("/payments/history")
        assert response.status_code == 403


class TestManageSubscription:
    """Tests for POST /payments/subscription endpoint"""

    @pytest.mark.asyncio
    async def test_create_subscription_success(
        self,
        test_client: AsyncClient,
        test_user: dict
    ):
        """Test successfully create a subscription"""
        token = test_user["token"]

        response = await test_client.post(
            "/payments/subscription",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "action": "create",
                "plan_type": "PRO"
            }
        )

        assert response.status_code == 201
        data = response.json()
        assert "data" in data
        assert data["data"]["plan_type"] == "PRO"
        assert data["data"]["status"] == "ACTIVE"
        assert "current_period_end" in data["data"]

    @pytest.mark.asyncio
    async def test_cancel_subscription_success(
        self,
        test_client: AsyncClient,
        test_user: dict,
        db_session: AsyncSession
    ):
        """Test successfully cancel a subscription"""
        # Create an active subscription
        subscription = Subscription(
            user_id=test_user["user"].id,
            plan_type=PlanType.PRO,
            status=SubscriptionStatus.ACTIVE,
            current_period_end=datetime.utcnow() + timedelta(days=30)
        )
        db_session.add(subscription)
        await db_session.commit()

        token = test_user["token"]

        response = await test_client.post(
            "/payments/subscription",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "action": "cancel"
            }
        )

        assert response.status_code == 200
        data = response.json()
        assert "data" in data
        assert data["data"]["status"] == "CANCELLED"

    @pytest.mark.asyncio
    async def test_upgrade_subscription_success(
        self,
        test_client: AsyncClient,
        test_user: dict,
        db_session: AsyncSession
    ):
        """Test successfully upgrade a subscription"""
        # Create a PRO subscription
        subscription = Subscription(
            user_id=test_user["user"].id,
            plan_type=PlanType.PRO,
            status=SubscriptionStatus.ACTIVE,
            current_period_end=datetime.utcnow() + timedelta(days=30)
        )
        db_session.add(subscription)
        await db_session.commit()

        token = test_user["token"]

        response = await test_client.post(
            "/payments/subscription",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "action": "upgrade",
                "plan_type": "ENTERPRISE"
            }
        )

        assert response.status_code == 200
        data = response.json()
        assert "data" in data
        assert data["data"]["plan_type"] == "ENTERPRISE"

    @pytest.mark.asyncio
    async def test_manage_subscription_no_auth(self, test_client: AsyncClient):
        """Test manage subscription fails without authentication"""
        response = await test_client.post(
            "/payments/subscription",
            json={
                "action": "create",
                "plan_type": "PRO"
            }
        )
        assert response.status_code == 403
