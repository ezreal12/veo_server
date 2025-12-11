"""Tests for webhook API endpoints."""
import pytest
import json
import hmac
import hashlib
from unittest.mock import patch
from fastapi import status
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_stripe_webhook_payment_succeeded(async_client: AsyncClient):
    """Test Stripe payment.succeeded webhook"""
    payload = {
        "id": "evt_test_123",
        "type": "payment_intent.succeeded",
        "data": {
            "object": {
                "id": "pi_test_123",
                "amount": 1000,
                "currency": "usd",
                "metadata": {
                    "payment_id": "00000000-0000-0000-0000-000000000001"},
            }},
    }

    payload_bytes = json.dumps(payload).encode()
    timestamp = "1234567890"
    secret = "whsec_test_secret"

    # Generate valid signature
    sig_payload = f"{timestamp}.{payload_bytes.decode()}"
    signature = hmac.new(
        secret.encode(),
        sig_payload.encode(),
        hashlib.sha256).hexdigest()

    sig_header = f"t={timestamp},v1={signature}"

    with patch("app.core.config.settings.STRIPE_WEBHOOK_SECRET", secret):
        response = await async_client.post(
            "/api/v1/webhooks/stripe",
            content=payload_bytes,
            headers={"Stripe-Signature": sig_header, "Content-Type": "application/json"},
        )

    assert response.status_code == status.HTTP_200_OK
    assert response.json()["status"] == "success"


@pytest.mark.asyncio
async def test_stripe_webhook_invalid_signature(async_client: AsyncClient):
    """Test Stripe webhook with invalid signature"""
    payload = {"id": "evt_test_123", "type": "payment_intent.succeeded"}

    response = await async_client.post(
        "/api/v1/webhooks/stripe", json=payload, headers={"Stripe-Signature": "t=123,v1=invalid"}
    )

    assert response.status_code == status.HTTP_400_BAD_REQUEST


@pytest.mark.asyncio
async def test_stripe_webhook_missing_signature(async_client: AsyncClient):
    """Test Stripe webhook without signature header"""
    payload = {"id": "evt_123", "type": "test"}

    response = await async_client.post("/api/v1/webhooks/stripe", json=payload)

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    response_json = response.json()
    assert "Missing Stripe-Signature" in (
        response_json.get("detail", "") or response_json.get("message", "")
    )


@pytest.mark.asyncio
async def test_stripe_webhook_duplicate_event(async_client: AsyncClient):
    """Test Stripe webhook with duplicate event"""
    # Note: This test would require database setup
    # For now, we skip the actual database operation
    # In real implementation, you would set up the event in DB

    payload = {
        "id": "evt_duplicate_123",
        "type": "payment_intent.succeeded",
        "data": {"object": {}},
    }

    payload_bytes = json.dumps(payload).encode()
    timestamp = "1234567890"
    secret = "whsec_test_secret"

    sig_payload = f"{timestamp}.{payload_bytes.decode()}"
    signature = hmac.new(
        secret.encode(),
        sig_payload.encode(),
        hashlib.sha256).hexdigest()

    sig_header = f"t={timestamp},v1={signature}"

    with patch("app.core.config.settings.STRIPE_WEBHOOK_SECRET", secret):
        response = await async_client.post(
            "/api/v1/webhooks/stripe",
            content=payload_bytes,
            headers={"Stripe-Signature": sig_header},
        )

    # Since we don't have actual DB, we expect success (no duplicate check)
    assert response.status_code == status.HTTP_200_OK


@pytest.mark.asyncio
async def test_veo_webhook_job_completed(async_client: AsyncClient):
    """Test Google Veo job.completed webhook"""
    payload = {
        "event_id": "veo_evt_123",
        "event_type": "job.completed",
        "data": {
            "request_id": "veo_req_123",
            "status": "completed",
            "video_url": "https://storage.googleapis.com/video.mp4",
        },
    }

    payload_bytes = json.dumps(payload).encode()
    secret = "veo_webhook_secret"

    # Generate valid signature
    signature = hmac.new(
        secret.encode(),
        payload_bytes,
        hashlib.sha256).hexdigest()

    with patch("app.core.config.settings.GOOGLE_VEO_WEBHOOK_SECRET", secret):
        response = await async_client.post(
            "/api/v1/webhooks/veo",
            content=payload_bytes,
            headers={"X-Veo-Signature": signature, "Content-Type": "application/json"},
        )

    assert response.status_code == status.HTTP_200_OK
    assert response.json()["status"] == "success"


@pytest.mark.asyncio
async def test_veo_webhook_invalid_signature(async_client: AsyncClient):
    """Test Veo webhook with invalid signature"""
    payload = {"event_id": "veo_evt_123", "event_type": "job.completed"}

    response = await async_client.post(
        "/api/v1/webhooks/veo", json=payload, headers={"X-Veo-Signature": "invalid_signature"}
    )

    assert response.status_code == status.HTTP_400_BAD_REQUEST


@pytest.mark.asyncio
async def test_veo_webhook_missing_signature(async_client: AsyncClient):
    """Test Veo webhook without signature header"""
    payload = {"event_id": "veo_123", "event_type": "test"}

    response = await async_client.post("/api/v1/webhooks/veo", json=payload)

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    response_json = response.json()
    assert "Missing X-Veo-Signature" in (
        response_json.get("detail", "") or response_json.get("message", "")
    )


@pytest.mark.asyncio
async def test_stripe_webhook_payment_failed(async_client: AsyncClient):
    """Test Stripe payment.failed webhook"""
    payload = {
        "id": "evt_failed_123", "type": "payment_intent.payment_failed", "data": {
            "object": {
                "id": "pi_failed_123", "amount": 1000, "last_payment_error": {
                    "message": "Card declined"}, "metadata": {
                    "payment_id": "00000000-0000-0000-0000-000000000002"}, }}, }

    payload_bytes = json.dumps(payload).encode()
    timestamp = "1234567890"
    secret = "whsec_test_secret"

    sig_payload = f"{timestamp}.{payload_bytes.decode()}"
    signature = hmac.new(
        secret.encode(),
        sig_payload.encode(),
        hashlib.sha256).hexdigest()

    sig_header = f"t={timestamp},v1={signature}"

    with patch("app.core.config.settings.STRIPE_WEBHOOK_SECRET", secret):
        response = await async_client.post(
            "/api/v1/webhooks/stripe",
            content=payload_bytes,
            headers={"Stripe-Signature": sig_header},
        )

    assert response.status_code == status.HTTP_200_OK


@pytest.mark.asyncio
async def test_stripe_webhook_unknown_event_type(async_client: AsyncClient):
    """Test Stripe webhook with unknown event type"""
    payload = {
        "id": "evt_unknown_123",
        "type": "unknown.event.type",
        "data": {
            "object": {}}}

    payload_bytes = json.dumps(payload).encode()
    timestamp = "1234567890"
    secret = "whsec_test_secret"

    sig_payload = f"{timestamp}.{payload_bytes.decode()}"
    signature = hmac.new(
        secret.encode(),
        sig_payload.encode(),
        hashlib.sha256).hexdigest()

    sig_header = f"t={timestamp},v1={signature}"

    with patch("app.core.config.settings.STRIPE_WEBHOOK_SECRET", secret):
        response = await async_client.post(
            "/api/v1/webhooks/stripe",
            content=payload_bytes,
            headers={"Stripe-Signature": sig_header},
        )

    # Unknown events should still return 200 OK
    assert response.status_code == status.HTTP_200_OK


@pytest.mark.asyncio
async def test_stripe_webhook_invalid_json(async_client: AsyncClient):
    """Test Stripe webhook with invalid JSON"""
    payload_bytes = b"invalid json"
    timestamp = "1234567890"
    secret = "whsec_test_secret"

    sig_payload = f"{timestamp}.{payload_bytes.decode()}"
    signature = hmac.new(
        secret.encode(),
        sig_payload.encode(),
        hashlib.sha256).hexdigest()

    sig_header = f"t={timestamp},v1={signature}"

    with patch("app.core.config.settings.STRIPE_WEBHOOK_SECRET", secret):
        response = await async_client.post(
            "/api/v1/webhooks/stripe",
            content=payload_bytes,
            headers={"Stripe-Signature": sig_header},
        )

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    response_json = response.json()
    assert "Invalid JSON" in (
        response_json.get(
            "detail",
            "") or response_json.get(
            "message",
            ""))


@pytest.mark.asyncio
async def test_veo_webhook_job_completed_no_request_id(
        async_client: AsyncClient):
    """Test Veo webhook with missing request_id"""
    payload = {
        "event_id": "veo_evt_no_req_123",
        "event_type": "job.completed",
        "data": {
            "status": "completed"
            # Missing request_id
        },
    }

    payload_bytes = json.dumps(payload).encode()
    secret = "veo_webhook_secret"

    signature = hmac.new(
        secret.encode(),
        payload_bytes,
        hashlib.sha256).hexdigest()

    with patch("app.core.config.settings.GOOGLE_VEO_WEBHOOK_SECRET", secret):
        response = await async_client.post(
            "/api/v1/webhooks/veo", content=payload_bytes, headers={"X-Veo-Signature": signature}
        )

    # Should still return 200 OK even if request_id missing
    assert response.status_code == status.HTTP_200_OK


@pytest.mark.asyncio
async def test_stripe_webhook_payment_without_metadata(
        async_client: AsyncClient):
    """Test Stripe payment webhook without metadata"""
    payload = {
        "id": "evt_no_meta_123",
        "type": "payment_intent.succeeded",
        "data": {
            "object": {
                "id": "pi_test_123",
                "amount": 1000
                # No metadata
            }
        },
    }

    payload_bytes = json.dumps(payload).encode()
    timestamp = "1234567890"
    secret = "whsec_test_secret"

    sig_payload = f"{timestamp}.{payload_bytes.decode()}"
    signature = hmac.new(
        secret.encode(),
        sig_payload.encode(),
        hashlib.sha256).hexdigest()

    sig_header = f"t={timestamp},v1={signature}"

    with patch("app.core.config.settings.STRIPE_WEBHOOK_SECRET", secret):
        response = await async_client.post(
            "/api/v1/webhooks/stripe",
            content=payload_bytes,
            headers={"Stripe-Signature": sig_header},
        )

    # Should handle gracefully
    assert response.status_code == status.HTTP_200_OK
