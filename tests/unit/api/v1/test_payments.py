"""
Payment endpoint tests.
Tests: create payment, get payment, list payments, request refund
"""

import pytest
from decimal import Decimal
from uuid import uuid4


class TestCreatePayment:
    """Test payment creation endpoint"""

    async def test_create_payment_valid(self, client, test_user, test_db, monkeypatch):
        """Test successful payment creation"""
        import stripe
        from unittest.mock import MagicMock

        # Mock Stripe PaymentIntent.create
        mock_intent = MagicMock()
        mock_intent.id = "pi_test_success_123"

        def mock_create(*args, **kwargs):
            return mock_intent

        monkeypatch.setattr("stripe.PaymentIntent.create", mock_create)

        # Use test_user.token directly (created by fixture)
        token = test_user.token

        # Create payment
        response = client.post(
            "/api/v1/payments",
            json={
                "amount_usd": "99.99",
                "credit_amount": 1000,
                "payment_method": "credit_card"
            },
            headers={"Authorization": f"Bearer {token}"}
        )

        assert response.status_code == 201
        data = response.json()
        assert data["user_id"] == str(test_user.id)
        assert Decimal(data["amount_usd"]) == Decimal("99.99")
        assert data["credit_amount"] == 1000
        assert data["status"] == "pending"
        assert data["payment_method"] == "credit_card"
        assert "stripe_payment_intent_id" in data
        assert "id" in data

    async def test_create_payment_stripe_error(self, client, test_user, test_db, monkeypatch):
        """Test payment creation with Stripe API error (immediately returns exception)"""
        import stripe

        # Mock Stripe to raise error
        def mock_create(*args, **kwargs):
            raise stripe.error.CardError("Card declined", "param", "code")

        monkeypatch.setattr("stripe.PaymentIntent.create", mock_create)

        # Use test_user.token directly
        token = test_user.token

        # Create payment
        response = client.post(
            "/api/v1/payments",
            json={
                "amount_usd": "99.99",
                "credit_amount": 1000,
                "payment_method": "credit_card"
            },
            headers={"Authorization": f"Bearer {token}"}
        )

        assert response.status_code == 503
        data = response.json()
        # Error handler returns custom format
        assert "message" in data
        assert "card declined" in data["message"].lower()


class TestGetPayment:
    """Test payment detail retrieval endpoint"""

    async def test_get_payment_valid(self, client, test_user, test_db):
        """Test successful payment retrieval"""
        from app.models import Payment
        from decimal import Decimal

        # Create payment in DB
        payment = Payment(
            user_id=test_user.id,
            amount_usd=Decimal("99.99"),
            credit_amount=1000,
            payment_method="credit_card",
            stripe_payment_intent_id="pi_test123",
            status="completed"
        )
        test_db.add(payment)
        await test_db.commit()
        await test_db.refresh(payment)

        # Use test_user.token directly
        token = test_user.token

        # Get payment
        response = client.get(
            f"/api/v1/payments/{payment.id}",
            headers={"Authorization": f"Bearer {token}"}
        )

        assert response.status_code == 200
        data = response.json()
        assert data["id"] == str(payment.id)
        assert Decimal(data["amount_usd"]) == Decimal("99.99")
        assert data["credit_amount"] == 1000
        assert data["status"] == "completed"

    async def test_get_payment_not_found(self, client, test_user, test_db):
        """Test payment retrieval with non-existent payment ID"""
        # Use test_user.token directly
        token = test_user.token

        # Get non-existent payment
        fake_id = uuid4()
        response = client.get(
            f"/api/v1/payments/{fake_id}",
            headers={"Authorization": f"Bearer {token}"}
        )

        assert response.status_code == 404
        data = response.json()
        # Error handler returns custom format
        assert "message" in data or "detail" in data
        message = data.get("message") or data.get("detail")
        assert "not found" in message.lower()


class TestListPayments:
    """Test payment list endpoint"""

    async def test_list_payments_valid(self, client, test_user, test_db):
        """Test successful payment list retrieval"""
        from app.models import Payment
        from decimal import Decimal

        # Create multiple payments
        for i in range(3):
            payment = Payment(
                user_id=test_user.id,
                amount_usd=Decimal(f"{(i+1)*10}.00"),
                credit_amount=(i+1)*100,
                payment_method="credit_card",
                stripe_payment_intent_id=f"pi_test{i}",
                status="completed"
            )
            test_db.add(payment)
        await test_db.commit()

        # Use test_user.token directly
        token = test_user.token

        # List payments
        response = client.get(
            "/api/v1/payments",
            headers={"Authorization": f"Bearer {token}"}
        )

        assert response.status_code == 200
        data = response.json()
        assert len(data["items"]) == 3
        assert data["page"] == 1
        assert data["limit"] == 20
        assert data["total"] == 3
        assert data["total_pages"] == 1

    async def test_list_payments_pagination(self, client, test_user, test_db):
        """Test payment list with pagination"""
        from app.models import Payment
        from decimal import Decimal

        # Create 5 payments
        for i in range(5):
            payment = Payment(
                user_id=test_user.id,
                amount_usd=Decimal("10.00"),
                credit_amount=100,
                payment_method="credit_card",
                stripe_payment_intent_id=f"pi_test{i}",
                status="completed"
            )
            test_db.add(payment)
        await test_db.commit()

        # Use test_user.token directly
        token = test_user.token

        # Page 1, limit 2
        response = client.get(
            "/api/v1/payments?page=1&limit=2",
            headers={"Authorization": f"Bearer {token}"}
        )

        assert response.status_code == 200
        data = response.json()
        assert len(data["items"]) == 2
        assert data["page"] == 1
        assert data["limit"] == 2
        assert data["total"] == 5
        assert data["total_pages"] == 3

        # Page 2
        response = client.get(
            "/api/v1/payments?page=2&limit=2",
            headers={"Authorization": f"Bearer {token}"}
        )

        assert response.status_code == 200
        data = response.json()
        assert len(data["items"]) == 2
        assert data["page"] == 2


class TestRequestRefund:
    """Test refund request endpoint"""

    async def test_request_refund_valid(self, client, test_user, test_db):
        """Test successful refund request creation"""
        from app.models import Payment
        from decimal import Decimal

        # Create completed payment
        payment = Payment(
            user_id=test_user.id,
            amount_usd=Decimal("99.99"),
            credit_amount=1000,
            payment_method="credit_card",
            stripe_payment_intent_id="pi_test123",
            status="completed"
        )
        test_db.add(payment)
        await test_db.commit()
        await test_db.refresh(payment)

        # Use test_user.token directly
        token = test_user.token

        # Request refund
        response = client.post(
            f"/api/v1/payments/{payment.id}/refund",
            json={
                "payment_id": str(payment.id),
                "requested_amount_usd": "50.00",
                "reason": "technical_issue",
                "description": "Video generation failed"
            },
            headers={"Authorization": f"Bearer {token}"}
        )

        assert response.status_code == 201
        data = response.json()
        assert data["payment_id"] == str(payment.id)
        assert data["user_id"] == str(test_user.id)
        assert Decimal(data["requested_amount_usd"]) == Decimal("50.00")
        assert data["reason"] == "technical_issue"
        assert data["status"] == "pending"

    async def test_request_refund_invalid_status(self, client, test_user, test_db):
        """Test refund request on payment with invalid status"""
        from app.models import Payment
        from decimal import Decimal

        # Create refunded payment
        payment = Payment(
            user_id=test_user.id,
            amount_usd=Decimal("99.99"),
            credit_amount=1000,
            payment_method="credit_card",
            stripe_payment_intent_id="pi_test123",
            status="refunded"
        )
        test_db.add(payment)
        await test_db.commit()
        await test_db.refresh(payment)

        # Use test_user.token directly
        token = test_user.token

        # Request refund
        response = client.post(
            f"/api/v1/payments/{payment.id}/refund",
            json={
                "payment_id": str(payment.id),
                "requested_amount_usd": "50.00",
                "reason": "technical_issue",
                "description": "Video generation failed"
            },
            headers={"Authorization": f"Bearer {token}"}
        )

        assert response.status_code == 400
        data = response.json()
        # Error handler returns custom format
        assert "message" in data or "detail" in data
        message = data.get("message") or data.get("detail")
        assert "cannot be refunded" in message.lower()
