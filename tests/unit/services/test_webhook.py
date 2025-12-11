"""Tests for webhook service."""
import pytest
import hmac
import hashlib
from unittest.mock import AsyncMock, Mock

from app.services.webhook import WebhookService


@pytest.mark.asyncio
async def test_verify_stripe_signature_valid():
    """Test valid Stripe signature verification"""
    payload = b'{"event": "payment.succeeded"}'
    secret = "whsec_test_secret"
    timestamp = "1234567890"

    # Generate valid signature
    sig_payload = f"{timestamp}.{payload.decode()}"
    signature = hmac.new(secret.encode(), sig_payload.encode(), hashlib.sha256).hexdigest()

    sig_header = f"t={timestamp},v1={signature}"

    # Mock db session
    db_mock = AsyncMock()
    service = WebhookService(db_mock)

    result = service.verify_stripe_signature(payload, sig_header, secret)
    assert result is True


@pytest.mark.asyncio
async def test_verify_stripe_signature_invalid():
    """Test invalid Stripe signature verification"""
    payload = b'{"event": "payment.succeeded"}'
    secret = "whsec_test_secret"
    timestamp = "1234567890"

    sig_header = f"t={timestamp},v1=invalid_signature"

    db_mock = AsyncMock()
    service = WebhookService(db_mock)

    result = service.verify_stripe_signature(payload, sig_header, secret)
    assert result is False


@pytest.mark.asyncio
async def test_check_idempotency_new_event():
    """Test idempotency check for new event"""
    db_mock = AsyncMock()

    # Mock query result (no existing event)
    mock_result = Mock()
    mock_result.scalar_one_or_none = Mock(return_value=None)
    db_mock.execute = AsyncMock(return_value=mock_result)

    service = WebhookService(db_mock)
    is_duplicate = await service.check_event_processed("evt_new_123")

    assert is_duplicate is False


@pytest.mark.asyncio
async def test_check_idempotency_duplicate_event():
    """Test idempotency check for duplicate event"""
    db_mock = AsyncMock()

    # Mock query result (existing event)
    from app.models.webhook import WebhookEvent

    existing_event = WebhookEvent(
        event_id="evt_duplicate_123",
        event_type="payment.succeeded",
        source="stripe",
        payload="{}",
        status="completed",
    )
    mock_result = Mock()
    mock_result.scalar_one_or_none = Mock(return_value=existing_event)
    db_mock.execute = AsyncMock(return_value=mock_result)

    service = WebhookService(db_mock)
    is_duplicate = await service.check_event_processed("evt_duplicate_123")

    assert is_duplicate is True


@pytest.mark.asyncio
async def test_verify_veo_signature_valid():
    """Test valid Veo signature verification"""
    payload = b'{"event_id": "veo_123", "event_type": "job.completed"}'
    secret = "veo_webhook_secret"

    # Generate valid signature
    signature = hmac.new(secret.encode(), payload, hashlib.sha256).hexdigest()

    db_mock = AsyncMock()
    service = WebhookService(db_mock)

    result = service.verify_veo_signature(payload, signature, secret)
    assert result is True


@pytest.mark.asyncio
async def test_verify_veo_signature_invalid():
    """Test invalid Veo signature verification"""
    payload = b'{"event_id": "veo_123"}'
    secret = "veo_webhook_secret"

    db_mock = AsyncMock()
    service = WebhookService(db_mock)

    result = service.verify_veo_signature(payload, "invalid_signature", secret)
    assert result is False
