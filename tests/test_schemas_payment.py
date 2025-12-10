"""
Tests for Payment schemas.

Tests for payment, subscription, invoice-related Pydantic schemas.
"""

import pytest
from decimal import Decimal
from uuid import uuid4
from datetime import datetime
from pydantic import ValidationError

from app.schemas.payment import (
    PaymentMethodCreate,
    PaymentMethodRead,
    PaymentMethodUpdate,
    PaymentCreate,
    PaymentRead,
    InvoiceRead,
    SubscriptionCreate,
    SubscriptionRead,
)


@pytest.mark.unit
class TestPaymentMethodSchemas:
    """Test payment method schemas."""

    def test_payment_method_create_valid(self):
        """Test valid PaymentMethodCreate schema.

        Test: schema validation
        Given: valid payment method data
        When: creating PaymentMethodCreate instance
        Then: instance created successfully
        """
        user_id = uuid4()
        data = {
            "user_id": user_id,
            "payment_type": "CARD",
            "provider": "stripe",
            "provider_id": "pm_test123",
            "is_default": True,
        }
        schema = PaymentMethodCreate(**data)
        assert schema.user_id == user_id
        assert schema.payment_type == "CARD"
        assert schema.provider == "stripe"
        assert schema.is_default is True

    def test_payment_method_create_invalid_type(self):
        """Test invalid payment_type validation.

        Test: schema validation
        Given: invalid payment_type
        When: creating PaymentMethodCreate instance
        Then: ValidationError raised
        """
        with pytest.raises(ValidationError) as exc_info:
            PaymentMethodCreate(
                user_id=uuid4(),
                payment_type="INVALID",
                provider="stripe",
                provider_id="pm_test123",
            )
        assert "payment_type" in str(exc_info.value)

    def test_payment_method_read_valid(self):
        """Test valid PaymentMethodRead schema.

        Test: schema validation
        Given: valid payment method read data
        When: creating PaymentMethodRead instance
        Then: instance created successfully
        """
        data = {
            "id": uuid4(),
            "user_id": uuid4(),
            "payment_type": "CARD",
            "provider": "stripe",
            "last_four": "4242",
            "is_default": False,
            "created_at": datetime.now(),
            "updated_at": datetime.now(),
        }
        schema = PaymentMethodRead(**data)
        assert schema.last_four == "4242"
        assert schema.is_default is False

    def test_payment_method_update_optional_fields(self):
        """Test PaymentMethodUpdate with optional fields.

        Test: schema validation
        Given: optional update fields
        When: creating PaymentMethodUpdate instance
        Then: instance created successfully
        """
        data = {"is_default": True}
        schema = PaymentMethodUpdate(**data)
        assert schema.is_default is True
        assert schema.provider_id is None


@pytest.mark.unit
class TestPaymentSchemas:
    """Test payment schemas."""

    def test_payment_create_valid(self):
        """Test valid PaymentCreate schema.

        Test: schema validation
        Given: valid payment data
        When: creating PaymentCreate instance
        Then: instance created successfully
        """
        data = {
            "user_id": uuid4(),
            "payment_method_id": uuid4(),
            "amount": Decimal("99.99"),
            "currency": "USD",
        }
        schema = PaymentCreate(**data)
        assert schema.amount == Decimal("99.99")
        assert schema.currency == "USD"

    def test_payment_create_invalid_amount(self):
        """Test invalid amount validation (must be > 0).

        Test: schema validation
        Given: negative amount
        When: creating PaymentCreate instance
        Then: ValidationError raised
        """
        with pytest.raises(ValidationError) as exc_info:
            PaymentCreate(
                user_id=uuid4(),
                payment_method_id=uuid4(),
                amount=Decimal("-10.00"),
                currency="USD",
            )
        assert "amount" in str(exc_info.value)

    def test_payment_create_invalid_currency(self):
        """Test invalid currency validation.

        Test: schema validation
        Given: invalid currency code
        When: creating PaymentCreate instance
        Then: ValidationError raised
        """
        with pytest.raises(ValidationError) as exc_info:
            PaymentCreate(
                user_id=uuid4(),
                payment_method_id=uuid4(),
                amount=Decimal("100.00"),
                currency="INVALID",
            )
        assert "currency" in str(exc_info.value)

    def test_payment_read_valid(self):
        """Test valid PaymentRead schema.

        Test: schema validation
        Given: valid payment read data
        When: creating PaymentRead instance
        Then: instance created successfully
        """
        data = {
            "id": uuid4(),
            "user_id": uuid4(),
            "payment_method_id": uuid4(),
            "amount": Decimal("150.00"),
            "currency": "EUR",
            "status": "COMPLETED",
            "stripe_payment_intent_id": "pi_test123",
            "created_at": datetime.now(),
            "updated_at": datetime.now(),
        }
        schema = PaymentRead(**data)
        assert schema.status == "COMPLETED"
        assert schema.stripe_payment_intent_id == "pi_test123"


@pytest.mark.unit
class TestInvoiceSchema:
    """Test invoice schema."""

    def test_invoice_read_valid(self):
        """Test valid InvoiceRead schema.

        Test: schema validation
        Given: valid invoice data
        When: creating InvoiceRead instance
        Then: instance created successfully
        """
        data = {
            "id": uuid4(),
            "payment_id": uuid4(),
            "invoice_number": "INV-2024-001",
            "total_amount": Decimal("200.00"),
            "tax": Decimal("20.00"),
            "created_at": datetime.now(),
            "updated_at": datetime.now(),
        }
        schema = InvoiceRead(**data)
        assert schema.invoice_number == "INV-2024-001"
        assert schema.total_amount == Decimal("200.00")
        assert schema.tax == Decimal("20.00")

    def test_invoice_read_without_tax(self):
        """Test InvoiceRead without optional tax field.

        Test: schema validation
        Given: invoice data without tax
        When: creating InvoiceRead instance
        Then: instance created successfully with tax=None
        """
        data = {
            "id": uuid4(),
            "payment_id": uuid4(),
            "invoice_number": "INV-2024-002",
            "total_amount": Decimal("100.00"),
            "created_at": datetime.now(),
            "updated_at": datetime.now(),
        }
        schema = InvoiceRead(**data)
        assert schema.tax is None


@pytest.mark.unit
class TestSubscriptionSchemas:
    """Test subscription schemas."""

    def test_subscription_create_valid(self):
        """Test valid SubscriptionCreate schema.

        Test: schema validation
        Given: valid subscription data
        When: creating SubscriptionCreate instance
        Then: instance created successfully
        """
        data = {
            "user_id": uuid4(),
            "plan_type": "PRO",
        }
        schema = SubscriptionCreate(**data)
        assert schema.plan_type == "PRO"

    def test_subscription_create_invalid_plan(self):
        """Test invalid plan_type validation.

        Test: schema validation
        Given: invalid plan_type
        When: creating SubscriptionCreate instance
        Then: ValidationError raised
        """
        with pytest.raises(ValidationError) as exc_info:
            SubscriptionCreate(
                user_id=uuid4(),
                plan_type="INVALID_PLAN",
            )
        assert "plan_type" in str(exc_info.value)

    def test_subscription_read_valid(self):
        """Test valid SubscriptionRead schema.

        Test: schema validation
        Given: valid subscription read data
        When: creating SubscriptionRead instance
        Then: instance created successfully
        """
        data = {
            "id": uuid4(),
            "user_id": uuid4(),
            "plan_type": "ENTERPRISE",
            "status": "ACTIVE",
            "current_period_end": datetime.now(),
            "created_at": datetime.now(),
            "updated_at": datetime.now(),
        }
        schema = SubscriptionRead(**data)
        assert schema.plan_type == "ENTERPRISE"
        assert schema.status == "ACTIVE"
        assert schema.current_period_end is not None

    def test_subscription_read_without_period_end(self):
        """Test SubscriptionRead without optional current_period_end.

        Test: schema validation
        Given: subscription data without current_period_end
        When: creating SubscriptionRead instance
        Then: instance created successfully with current_period_end=None
        """
        data = {
            "id": uuid4(),
            "user_id": uuid4(),
            "plan_type": "FREE",
            "status": "TRIAL",
            "created_at": datetime.now(),
            "updated_at": datetime.now(),
        }
        schema = SubscriptionRead(**data)
        assert schema.current_period_end is None
