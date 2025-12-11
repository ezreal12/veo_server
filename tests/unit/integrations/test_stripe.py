"""
Stripe Client 테스트

Mock을 사용하여 Stripe API 호출 없이 테스트
"""

import pytest
from decimal import Decimal
from unittest.mock import patch, MagicMock

from stripe.error import (
    CardError,
    InvalidRequestError,
    AuthenticationError,
    APIConnectionError,
)

from app.integrations.stripe import StripeClient


@pytest.fixture
def stripe_client():
    """StripeClient 인스턴스 생성"""
    return StripeClient(api_key="test_stripe_secret_key")


@pytest.fixture
def mock_payment_intent():
    """Mock PaymentIntent 객체"""
    mock = MagicMock()
    mock.id = "pi_test123"
    mock.amount = 1000  # $10.00 in cents
    mock.currency = "usd"
    mock.status = "requires_payment_method"
    mock.client_secret = "pi_test123_secret_abc"
    mock.metadata = {"customer_id": "user_123", "description": "Test payment"}
    return mock


@pytest.fixture
def mock_refund():
    """Mock Refund 객체"""
    mock = MagicMock()
    mock.id = "re_test123"
    mock.amount = 1000  # $10.00 in cents
    mock.currency = "usd"
    mock.status = "succeeded"
    mock.payment_intent = "pi_test123"
    return mock


# ============================================================
# create_payment_intent 테스트
# ============================================================


@pytest.mark.asyncio
@patch("stripe.PaymentIntent.create")
async def test_create_payment_intent_success(mock_create, stripe_client, mock_payment_intent):
    """PaymentIntent 생성 성공"""
    # Given
    mock_create.return_value = mock_payment_intent

    # When
    result = await stripe_client.create_payment_intent(
        amount=Decimal("10.00"), customer_id="user_123", description="Test payment"
    )

    # Then
    assert result["id"] == "pi_test123"
    assert result["amount"] == 1000
    assert result["currency"] == "usd"
    assert result["status"] == "requires_payment_method"

    # Verify Stripe API called with correct params
    mock_create.assert_called_once_with(
        amount=1000,
        currency="usd",
        metadata={"customer_id": "user_123", "description": "Test payment"},
        description="Test payment",
    )


@pytest.mark.asyncio
@patch("stripe.PaymentIntent.create")
async def test_create_payment_intent_card_error(mock_create, stripe_client):
    """PaymentIntent 생성 실패 - CardError"""
    # Given
    mock_create.side_effect = CardError(
        message="Your card was declined", param="card", code="card_declined"
    )

    # When / Then
    with pytest.raises(CardError) as exc_info:
        await stripe_client.create_payment_intent(
            amount=Decimal("10.00"), customer_id="user_123", description="Test payment"
        )

    assert "card was declined" in str(exc_info.value)


@pytest.mark.asyncio
@patch("stripe.PaymentIntent.create")
async def test_create_payment_intent_invalid_request(mock_create, stripe_client):
    """PaymentIntent 생성 실패 - InvalidRequestError"""
    # Given
    mock_create.side_effect = InvalidRequestError(message="Invalid amount", param="amount")

    # When / Then
    with pytest.raises(InvalidRequestError):
        await stripe_client.create_payment_intent(
            amount=Decimal("10.00"), customer_id="user_123", description="Test payment"
        )


@pytest.mark.asyncio
@patch("stripe.PaymentIntent.create")
async def test_create_payment_intent_authentication_error(mock_create, stripe_client):
    """PaymentIntent 생성 실패 - AuthenticationError"""
    # Given
    mock_create.side_effect = AuthenticationError(message="Invalid API key")

    # When / Then
    with pytest.raises(AuthenticationError):
        await stripe_client.create_payment_intent(
            amount=Decimal("10.00"), customer_id="user_123", description="Test payment"
        )


@pytest.mark.asyncio
@patch("stripe.PaymentIntent.create")
async def test_create_payment_intent_network_error(mock_create, stripe_client):
    """PaymentIntent 생성 실패 - APIConnectionError"""
    # Given
    mock_create.side_effect = APIConnectionError(message="Network connection failed")

    # When / Then
    with pytest.raises(APIConnectionError):
        await stripe_client.create_payment_intent(
            amount=Decimal("10.00"), customer_id="user_123", description="Test payment"
        )


@pytest.mark.asyncio
async def test_create_payment_intent_negative_amount(stripe_client):
    """PaymentIntent 생성 실패 - 음수 금액"""
    with pytest.raises(ValueError, match="Amount must be positive"):
        await stripe_client.create_payment_intent(
            amount=Decimal("-10.00"), customer_id="user_123", description="Test payment"
        )


@pytest.mark.asyncio
async def test_create_payment_intent_empty_customer_id(stripe_client):
    """PaymentIntent 생성 실패 - 빈 customer_id"""
    with pytest.raises(ValueError, match="customer_id is required"):
        await stripe_client.create_payment_intent(
            amount=Decimal("10.00"), customer_id="", description="Test payment"
        )


@pytest.mark.asyncio
async def test_create_payment_intent_empty_description(stripe_client):
    """PaymentIntent 생성 실패 - 빈 description"""
    with pytest.raises(ValueError, match="description is required"):
        await stripe_client.create_payment_intent(
            amount=Decimal("10.00"), customer_id="user_123", description=""
        )


# ============================================================
# confirm_payment 테스트
# ============================================================


@pytest.mark.asyncio
@patch("stripe.PaymentIntent.confirm")
async def test_confirm_payment_success(mock_confirm, stripe_client):
    """PaymentIntent 확인 성공"""
    # Given
    mock_intent = MagicMock()
    mock_intent.id = "pi_test123"
    mock_intent.status = "succeeded"
    mock_intent.amount = 1000
    mock_intent.currency = "usd"
    mock_confirm.return_value = mock_intent

    # When
    result = await stripe_client.confirm_payment(payment_intent_id="pi_test123")

    # Then
    assert result["id"] == "pi_test123"
    assert result["status"] == "succeeded"
    assert result["amount"] == 1000

    mock_confirm.assert_called_once_with("pi_test123")


@pytest.mark.asyncio
@patch("stripe.PaymentIntent.confirm")
async def test_confirm_payment_with_payment_method(mock_confirm, stripe_client):
    """PaymentIntent 확인 성공 - payment_method 포함"""
    # Given
    mock_intent = MagicMock()
    mock_intent.id = "pi_test123"
    mock_intent.status = "succeeded"
    mock_intent.amount = 1000
    mock_intent.currency = "usd"
    mock_confirm.return_value = mock_intent

    # When
    result = await stripe_client.confirm_payment(
        payment_intent_id="pi_test123", payment_method="pm_card_visa"
    )

    # Then
    assert result["status"] == "succeeded"

    mock_confirm.assert_called_once_with("pi_test123", payment_method="pm_card_visa")


@pytest.mark.asyncio
@patch("stripe.PaymentIntent.confirm")
async def test_confirm_payment_failure(mock_confirm, stripe_client):
    """PaymentIntent 확인 실패"""
    # Given
    mock_confirm.side_effect = CardError(
        message="Payment failed", param="payment_method", code="payment_failed"
    )

    # When / Then
    with pytest.raises(CardError):
        await stripe_client.confirm_payment(payment_intent_id="pi_test123")


@pytest.mark.asyncio
async def test_confirm_payment_empty_id(stripe_client):
    """PaymentIntent 확인 실패 - 빈 payment_intent_id"""
    with pytest.raises(ValueError, match="payment_intent_id is required"):
        await stripe_client.confirm_payment(payment_intent_id="")


# ============================================================
# refund 테스트
# ============================================================


@pytest.mark.asyncio
@patch("stripe.Refund.create")
async def test_refund_full_amount_success(mock_create, stripe_client, mock_refund):
    """전액 환급 성공"""
    # Given
    mock_create.return_value = mock_refund

    # When
    result = await stripe_client.refund(payment_intent_id="pi_test123")

    # Then
    assert result["id"] == "re_test123"
    assert result["amount"] == 1000
    assert result["status"] == "succeeded"
    assert result["payment_intent"] == "pi_test123"

    mock_create.assert_called_once_with(payment_intent="pi_test123")


@pytest.mark.asyncio
@patch("stripe.Refund.create")
async def test_refund_partial_amount_success(mock_create, stripe_client):
    """부분 환급 성공"""
    # Given
    mock = MagicMock()
    mock.id = "re_test123"
    mock.amount = 500  # $5.00
    mock.currency = "usd"
    mock.status = "succeeded"
    mock.payment_intent = "pi_test123"
    mock_create.return_value = mock

    # When
    result = await stripe_client.refund(payment_intent_id="pi_test123", amount=Decimal("5.00"))

    # Then
    assert result["amount"] == 500

    mock_create.assert_called_once_with(payment_intent="pi_test123", amount=500)


@pytest.mark.asyncio
@patch("stripe.Refund.create")
async def test_refund_failure(mock_create, stripe_client):
    """환급 실패"""
    # Given
    mock_create.side_effect = InvalidRequestError(message="Charge already refunded", param="charge")

    # When / Then
    with pytest.raises(InvalidRequestError):
        await stripe_client.refund(payment_intent_id="pi_test123")


@pytest.mark.asyncio
async def test_refund_empty_id(stripe_client):
    """환급 실패 - 빈 payment_intent_id"""
    with pytest.raises(ValueError, match="payment_intent_id is required"):
        await stripe_client.refund(payment_intent_id="")


@pytest.mark.asyncio
async def test_refund_negative_amount(stripe_client):
    """환급 실패 - 음수 금액"""
    with pytest.raises(ValueError, match="Refund amount must be positive"):
        await stripe_client.refund(payment_intent_id="pi_test123", amount=Decimal("-5.00"))


# ============================================================
# retrieve_payment_intent 테스트
# ============================================================


@pytest.mark.asyncio
@patch("stripe.PaymentIntent.retrieve")
async def test_retrieve_payment_intent_success(mock_retrieve, stripe_client, mock_payment_intent):
    """PaymentIntent 조회 성공"""
    # Given
    mock_retrieve.return_value = mock_payment_intent

    # When
    result = await stripe_client.retrieve_payment_intent(payment_intent_id="pi_test123")

    # Then
    assert result["id"] == "pi_test123"
    assert result["amount"] == 1000
    assert result["currency"] == "usd"
    assert result["status"] == "requires_payment_method"

    mock_retrieve.assert_called_once_with("pi_test123")


@pytest.mark.asyncio
@patch("stripe.PaymentIntent.retrieve")
async def test_retrieve_payment_intent_failure(mock_retrieve, stripe_client):
    """PaymentIntent 조회 실패"""
    # Given
    mock_retrieve.side_effect = InvalidRequestError(message="No such payment_intent", param="id")

    # When / Then
    with pytest.raises(InvalidRequestError):
        await stripe_client.retrieve_payment_intent(payment_intent_id="pi_invalid")


@pytest.mark.asyncio
async def test_retrieve_payment_intent_empty_id(stripe_client):
    """PaymentIntent 조회 실패 - 빈 payment_intent_id"""
    with pytest.raises(ValueError, match="payment_intent_id is required"):
        await stripe_client.retrieve_payment_intent(payment_intent_id="")
