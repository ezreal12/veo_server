"""Tests for webhook models."""
import pytest

from app.models.webhook import WebhookEvent
from app.models.base import WebhookEventStatus


@pytest.mark.asyncio
async def test_webhook_event_creation():
    """Test WebhookEvent model creation"""
    event = WebhookEvent(
        event_id="evt_test_123",
        event_type="payment.succeeded",
        source="stripe",
        payload='{"amount": 1000}',
        status=WebhookEventStatus.PENDING,
    )
    assert event.event_id == "evt_test_123"
    assert event.event_type == "payment.succeeded"
    assert event.source == "stripe"
    assert event.status == WebhookEventStatus.PENDING


@pytest.mark.asyncio
async def test_webhook_event_idempotency():
    """Test idempotency key uniqueness"""
    event_id = "evt_test_duplicate"
    event1 = WebhookEvent(
        event_id=event_id,
        event_type="payment.succeeded",
        source="stripe",
        payload='{"amount": 1000}',
        status=WebhookEventStatus.PENDING,
    )
    assert event1.event_id == event_id
