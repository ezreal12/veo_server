"""Webhook event tracking models."""
from sqlalchemy import Column, String, DateTime, Enum, Index, Integer

from app.models.base import BaseModel, WebhookEventStatus


class WebhookEvent(BaseModel):
    """Webhook event model for tracking external callbacks.

    Ensures idempotency by storing event_id as unique key.
    Tracks processing status and retry attempts.

    Attributes:
        event_id: External event identifier (unique, idempotency key)
        event_type: Event type (e.g., "payment_intent.succeeded")
        source: Event source ("stripe" or "veo")
        payload: JSON payload (stored as string)
        status: Processing status (pending, processing, completed, failed)
        processed_at: Timestamp when event processing completed
        error_message: Error message if processing failed
        retry_count: Number of retry attempts
        last_retry_at: Timestamp of last retry attempt
    """

    __tablename__ = "webhook_events"

    # Event identification (idempotency key)
    event_id = Column(String(128), unique=True, nullable=False, index=True)
    event_type = Column(String(128), nullable=False)
    source = Column(String(50), nullable=False)  # "stripe" or "veo"

    # Event data
    payload = Column(String(8192), nullable=False)  # JSON payload

    # Processing status
    status = Column(Enum(WebhookEventStatus), default=WebhookEventStatus.PENDING, nullable=False)
    processed_at = Column(DateTime(timezone=True), nullable=True)
    error_message = Column(String(512), nullable=True)

    # Retry tracking
    retry_count = Column(Integer, default=0, nullable=False)
    last_retry_at = Column(DateTime(timezone=True), nullable=True)

    __table_args__ = (
        Index("idx_webhook_events_status", "status"),
        Index("idx_webhook_events_source", "source"),
        Index("idx_webhook_events_created_at", "created_at"),
    )
