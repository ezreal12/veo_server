"""Webhook processing service."""
import hmac
import hashlib
import json
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.webhook import WebhookEvent
from app.models.base import WebhookEventStatus


class WebhookService:
    """Service for processing webhooks from external services."""

    def __init__(self, db: AsyncSession):
        self.db = db

    def verify_stripe_signature(
        self, payload: bytes, signature_header: str, webhook_secret: str
    ) -> bool:
        """Verify Stripe webhook signature.

        Args:
            payload: Raw request body
            signature_header: Stripe-Signature header value
            webhook_secret: Stripe webhook signing secret

        Returns:
            True if signature is valid, False otherwise
        """
        try:
            # Parse signature header
            sig_dict = {}
            for item in signature_header.split(","):
                key, value = item.split("=")
                sig_dict[key] = value

            timestamp = sig_dict.get("t")
            signature = sig_dict.get("v1")

            if not timestamp or not signature:
                return False

            # Construct signed payload
            signed_payload = f"{timestamp}.{payload.decode()}"

            # Compute expected signature
            expected_signature = hmac.new(
                webhook_secret.encode(), signed_payload.encode(), hashlib.sha256
            ).hexdigest()

            # Compare signatures (constant-time comparison)
            return hmac.compare_digest(signature, expected_signature)

        except (ValueError, KeyError):
            return False

    def verify_veo_signature(
        self, payload: bytes, signature_header: str, webhook_secret: str
    ) -> bool:
        """Verify Google Veo webhook signature.

        Args:
            payload: Raw request body
            signature_header: X-Veo-Signature header value
            webhook_secret: Veo webhook signing secret

        Returns:
            True if signature is valid, False otherwise
        """
        try:
            # Compute expected signature
            expected_signature = hmac.new(
                webhook_secret.encode(), payload, hashlib.sha256
            ).hexdigest()

            # Compare signatures (constant-time comparison)
            return hmac.compare_digest(signature_header, expected_signature)

        except Exception:
            return False

    async def check_event_processed(self, event_id: str) -> bool:
        """Check if webhook event has already been processed.

        Args:
            event_id: Unique event identifier

        Returns:
            True if event already processed, False otherwise
        """
        query = select(WebhookEvent).where(WebhookEvent.event_id == event_id)
        result = await self.db.execute(query)
        existing_event = result.scalar_one_or_none()
        return existing_event is not None

    async def create_webhook_event(
        self, event_id: str, event_type: str, source: str, payload: dict
    ) -> WebhookEvent:
        """Create webhook event record.

        Args:
            event_id: Unique event identifier
            event_type: Event type (e.g., "payment.succeeded")
            source: Event source ("stripe" or "veo")
            payload: Event payload as dict

        Returns:
            Created WebhookEvent instance
        """
        event = WebhookEvent(
            event_id=event_id,
            event_type=event_type,
            source=source,
            payload=json.dumps(payload),
            status=WebhookEventStatus.PENDING,
        )
        self.db.add(event)
        await self.db.commit()
        await self.db.refresh(event)
        return event

    async def mark_event_completed(self, event_id: str) -> None:
        """Mark webhook event as completed.

        Args:
            event_id: Event identifier to mark as completed
        """
        query = select(WebhookEvent).where(WebhookEvent.event_id == event_id)
        result = await self.db.execute(query)
        event = result.scalar_one_or_none()

        if event:
            event.status = WebhookEventStatus.COMPLETED
            event.processed_at = datetime.utcnow()
            await self.db.commit()

    async def mark_event_failed(self, event_id: str, error_message: str) -> None:
        """Mark webhook event as failed.

        Args:
            event_id: Event identifier to mark as failed
            error_message: Error description
        """
        query = select(WebhookEvent).where(WebhookEvent.event_id == event_id)
        result = await self.db.execute(query)
        event = result.scalar_one_or_none()

        if event:
            event.status = WebhookEventStatus.FAILED
            event.error_message = error_message
            event.retry_count += 1
            event.last_retry_at = datetime.utcnow()
            await self.db.commit()
