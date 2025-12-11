# Webhook Handlers Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Implement webhook handlers for Stripe payment and Google Veo video generation callbacks with signature verification and idempotency

**Architecture:**
- FastAPI webhooks router with dedicated endpoints for Stripe and Google Veo
- HMAC signature verification for security
- Idempotency key tracking to prevent duplicate processing
- Service layer integration for payment and video status updates

**Tech Stack:**
- FastAPI (routing, dependency injection)
- SQLAlchemy (async ORM, database operations)
- HMAC-SHA256 (signature verification)
- Pydantic (request/response validation)
- pytest + pytest-asyncio (testing)

---

## Task 1: Create Webhook Models

**Files:**
- Create: `app/models/webhook.py` (~80 lines)
- Test: `tests/unit/models/test_webhook.py` (~30 lines)

**Step 1: Write the failing test for WebhookEvent model**

Create `tests/unit/models/test_webhook.py`:

```python
"""Tests for webhook models."""
import pytest
from datetime import datetime
from uuid import uuid4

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
        status=WebhookEventStatus.PENDING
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
        status=WebhookEventStatus.PENDING
    )
    assert event1.event_id == event_id
```

**Step 2: Run test to verify it fails**

```bash
pytest tests/unit/models/test_webhook.py -v
```
Expected: FAIL with "ModuleNotFoundError: No module named 'app.models.webhook'"

**Step 3: Add WebhookEventStatus enum to base.py**

In `app/models/base.py`, add:

```python
class WebhookEventStatus(str, Enum):
    """Webhook event processing status"""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
```

**Step 4: Create WebhookEvent model**

Create `app/models/webhook.py`:

```python
"""Webhook event tracking models."""
from sqlalchemy import Column, String, DateTime, Enum, Index

from app.models.base import BaseModel, WebhookEventStatus


class WebhookEvent(BaseModel):
    """Webhook event model for tracking external callbacks.

    Ensures idempotency by storing event_id as unique key.
    Tracks processing status and retry attempts.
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
```

**Step 5: Update models __init__.py**

In `app/models/__init__.py`, add:

```python
from app.models.webhook import WebhookEvent
```

**Step 6: Run test to verify it passes**

```bash
pytest tests/unit/models/test_webhook.py -v
```
Expected: PASS (2 tests)

**Step 7: Commit**

```bash
git add app/models/webhook.py app/models/base.py tests/unit/models/test_webhook.py app/models/__init__.py
git commit -m "feat(models): add WebhookEvent model for webhook tracking"
```

---

## Task 2: Create Webhook Service

**Files:**
- Create: `app/services/webhook.py` (~150 lines)
- Test: `tests/unit/services/test_webhook.py` (~80 lines)

**Step 1: Write failing test for signature verification**

Create `tests/unit/services/test_webhook.py`:

```python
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
    signature = hmac.new(
        secret.encode(),
        sig_payload.encode(),
        hashlib.sha256
    ).hexdigest()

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
        status="completed"
    )
    mock_result = Mock()
    mock_result.scalar_one_or_none = Mock(return_value=existing_event)
    db_mock.execute = AsyncMock(return_value=mock_result)

    service = WebhookService(db_mock)
    is_duplicate = await service.check_event_processed("evt_duplicate_123")

    assert is_duplicate is True
```

**Step 2: Run test to verify it fails**

```bash
pytest tests/unit/services/test_webhook.py -v
```
Expected: FAIL with "ModuleNotFoundError: No module named 'app.services.webhook'"

**Step 3: Create WebhookService**

Create `app/services/webhook.py`:

```python
"""Webhook processing service."""
import hmac
import hashlib
import json
from typing import Optional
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
        self,
        payload: bytes,
        signature_header: str,
        webhook_secret: str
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
            for item in signature_header.split(','):
                key, value = item.split('=')
                sig_dict[key] = value

            timestamp = sig_dict.get('t')
            signature = sig_dict.get('v1')

            if not timestamp or not signature:
                return False

            # Construct signed payload
            signed_payload = f"{timestamp}.{payload.decode()}"

            # Compute expected signature
            expected_signature = hmac.new(
                webhook_secret.encode(),
                signed_payload.encode(),
                hashlib.sha256
            ).hexdigest()

            # Compare signatures (constant-time comparison)
            return hmac.compare_digest(signature, expected_signature)

        except (ValueError, KeyError):
            return False

    def verify_veo_signature(
        self,
        payload: bytes,
        signature_header: str,
        webhook_secret: str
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
                webhook_secret.encode(),
                payload,
                hashlib.sha256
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
        self,
        event_id: str,
        event_type: str,
        source: str,
        payload: dict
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
            status=WebhookEventStatus.PENDING
        )
        self.db.add(event)
        await self.db.commit()
        await self.db.refresh(event)
        return event

    async def mark_event_completed(
        self,
        event_id: str
    ) -> None:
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

    async def mark_event_failed(
        self,
        event_id: str,
        error_message: str
    ) -> None:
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
```

**Step 4: Add missing import**

In `app/models/webhook.py`, add:

```python
from sqlalchemy import Integer
```

**Step 5: Run test to verify it passes**

```bash
pytest tests/unit/services/test_webhook.py -v
```
Expected: PASS (4 tests)

**Step 6: Commit**

```bash
git add app/services/webhook.py tests/unit/services/test_webhook.py app/models/webhook.py
git commit -m "feat(services): add WebhookService with signature verification and idempotency"
```

---

## Task 3: Create Webhook API Router

**Files:**
- Create: `app/api/v1/webhooks.py` (~200 lines)
- Modify: `app/api/v1/__init__.py` (add webhook router import)
- Test: `tests/unit/api/v1/test_webhooks.py` (~250 lines)

**Step 1: Write failing test for Stripe webhook handler**

Create `tests/unit/api/v1/test_webhooks.py`:

```python
"""Tests for webhook API endpoints."""
import pytest
import json
import hmac
import hashlib
from unittest.mock import AsyncMock, Mock, patch
from fastapi import status


@pytest.mark.asyncio
async def test_stripe_webhook_payment_succeeded(test_client, db_session):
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
                    "payment_id": "00000000-0000-0000-0000-000000000001"
                }
            }
        }
    }

    payload_bytes = json.dumps(payload).encode()
    timestamp = "1234567890"
    secret = "whsec_test_secret"

    # Generate valid signature
    sig_payload = f"{timestamp}.{payload_bytes.decode()}"
    signature = hmac.new(
        secret.encode(),
        sig_payload.encode(),
        hashlib.sha256
    ).hexdigest()

    sig_header = f"t={timestamp},v1={signature}"

    with patch('app.core.config.settings.STRIPE_WEBHOOK_SECRET', secret):
        response = await test_client.post(
            "/api/v1/webhooks/stripe",
            content=payload_bytes,
            headers={
                "Stripe-Signature": sig_header,
                "Content-Type": "application/json"
            }
        )

    assert response.status_code == status.HTTP_200_OK
    assert response.json()["status"] == "success"


@pytest.mark.asyncio
async def test_stripe_webhook_invalid_signature(test_client):
    """Test Stripe webhook with invalid signature"""
    payload = {
        "id": "evt_test_123",
        "type": "payment_intent.succeeded"
    }

    response = await test_client.post(
        "/api/v1/webhooks/stripe",
        json=payload,
        headers={
            "Stripe-Signature": "t=123,v1=invalid"
        }
    )

    assert response.status_code == status.HTTP_400_BAD_REQUEST


@pytest.mark.asyncio
async def test_stripe_webhook_duplicate_event(test_client, db_session):
    """Test Stripe webhook with duplicate event"""
    from app.models.webhook import WebhookEvent

    # Create existing event
    existing_event = WebhookEvent(
        event_id="evt_duplicate_123",
        event_type="payment_intent.succeeded",
        source="stripe",
        payload="{}",
        status="completed"
    )
    db_session.add(existing_event)
    await db_session.commit()

    payload = {
        "id": "evt_duplicate_123",
        "type": "payment_intent.succeeded"
    }

    payload_bytes = json.dumps(payload).encode()
    timestamp = "1234567890"
    secret = "whsec_test_secret"

    sig_payload = f"{timestamp}.{payload_bytes.decode()}"
    signature = hmac.new(
        secret.encode(),
        sig_payload.encode(),
        hashlib.sha256
    ).hexdigest()

    sig_header = f"t={timestamp},v1={signature}"

    with patch('app.core.config.settings.STRIPE_WEBHOOK_SECRET', secret):
        response = await test_client.post(
            "/api/v1/webhooks/stripe",
            content=payload_bytes,
            headers={
                "Stripe-Signature": sig_header
            }
        )

    assert response.status_code == status.HTTP_200_OK
    assert "already processed" in response.json()["message"].lower()


@pytest.mark.asyncio
async def test_veo_webhook_job_completed(test_client, db_session):
    """Test Google Veo job.completed webhook"""
    payload = {
        "event_id": "veo_evt_123",
        "event_type": "job.completed",
        "data": {
            "request_id": "veo_req_123",
            "status": "completed",
            "video_url": "https://storage.googleapis.com/video.mp4"
        }
    }

    payload_bytes = json.dumps(payload).encode()
    secret = "veo_webhook_secret"

    # Generate valid signature
    signature = hmac.new(
        secret.encode(),
        payload_bytes,
        hashlib.sha256
    ).hexdigest()

    with patch('app.core.config.settings.GOOGLE_VEO_WEBHOOK_SECRET', secret):
        response = await test_client.post(
            "/api/v1/webhooks/veo",
            content=payload_bytes,
            headers={
                "X-Veo-Signature": signature,
                "Content-Type": "application/json"
            }
        )

    assert response.status_code == status.HTTP_200_OK
    assert response.json()["status"] == "success"


@pytest.mark.asyncio
async def test_veo_webhook_invalid_signature(test_client):
    """Test Veo webhook with invalid signature"""
    payload = {
        "event_id": "veo_evt_123",
        "event_type": "job.completed"
    }

    response = await test_client.post(
        "/api/v1/webhooks/veo",
        json=payload,
        headers={
            "X-Veo-Signature": "invalid_signature"
        }
    )

    assert response.status_code == status.HTTP_400_BAD_REQUEST


@pytest.mark.asyncio
async def test_stripe_webhook_payment_failed(test_client):
    """Test Stripe payment.failed webhook"""
    payload = {
        "id": "evt_failed_123",
        "type": "payment_intent.payment_failed",
        "data": {
            "object": {
                "id": "pi_failed_123",
                "amount": 1000,
                "last_payment_error": {
                    "message": "Card declined"
                },
                "metadata": {
                    "payment_id": "00000000-0000-0000-0000-000000000002"
                }
            }
        }
    }

    payload_bytes = json.dumps(payload).encode()
    timestamp = "1234567890"
    secret = "whsec_test_secret"

    sig_payload = f"{timestamp}.{payload_bytes.decode()}"
    signature = hmac.new(
        secret.encode(),
        sig_payload.encode(),
        hashlib.sha256
    ).hexdigest()

    sig_header = f"t={timestamp},v1={signature}"

    with patch('app.core.config.settings.STRIPE_WEBHOOK_SECRET', secret):
        response = await test_client.post(
            "/api/v1/webhooks/stripe",
            content=payload_bytes,
            headers={
                "Stripe-Signature": sig_header
            }
        )

    assert response.status_code == status.HTTP_200_OK
```

**Step 2: Run test to verify it fails**

```bash
pytest tests/unit/api/v1/test_webhooks.py -v
```
Expected: FAIL (no webhooks.py module)

**Step 3: Add GOOGLE_VEO_WEBHOOK_SECRET to config**

In `app/core/config.py`, add:

```python
GOOGLE_VEO_WEBHOOK_SECRET: str = ""
```

**Step 4: Create webhooks router**

Create `app/api/v1/webhooks.py`:

```python
"""
Webhook handlers for external services.
Routes:
  POST /api/v1/webhooks/stripe - Stripe payment webhooks
  POST /api/v1/webhooks/veo - Google Veo video generation webhooks
"""
from fastapi import APIRouter, Request, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
import json
from typing import Dict, Any

from app.services.webhook import WebhookService
from app.services.payment import PaymentService
from app.services.video import VideoService
from app.core.dependencies import get_db
from app.core.config import settings
from app.models.base import PaymentStatus, VideoStatus

router = APIRouter(prefix="/api/v1/webhooks", tags=["webhooks"])


@router.post("/stripe")
async def stripe_webhook(
    request: Request,
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """Handle Stripe webhook events.

    Processes payment-related events from Stripe:
    - payment_intent.succeeded: Payment completed successfully
    - payment_intent.payment_failed: Payment failed

    Verifies webhook signature and ensures idempotency.
    """
    # Get raw payload and signature
    payload = await request.body()
    signature = request.headers.get("Stripe-Signature", "")

    if not signature:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Missing Stripe-Signature header"
        )

    # Verify signature
    webhook_service = WebhookService(db)
    if not webhook_service.verify_stripe_signature(
        payload,
        signature,
        settings.STRIPE_WEBHOOK_SECRET
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid signature"
        )

    # Parse event
    try:
        event = json.loads(payload)
    except json.JSONDecodeError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid JSON payload"
        )

    event_id = event.get("id")
    event_type = event.get("type")

    if not event_id or not event_type:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Missing event id or type"
        )

    # Check idempotency
    if await webhook_service.check_event_processed(event_id):
        return {
            "status": "success",
            "message": f"Event {event_id} already processed"
        }

    # Create webhook event record
    await webhook_service.create_webhook_event(
        event_id=event_id,
        event_type=event_type,
        source="stripe",
        payload=event
    )

    # Process event based on type
    try:
        if event_type == "payment_intent.succeeded":
            await _handle_payment_succeeded(event, db)
        elif event_type == "payment_intent.payment_failed":
            await _handle_payment_failed(event, db)
        else:
            # Unknown event type, still mark as completed
            pass

        # Mark event as completed
        await webhook_service.mark_event_completed(event_id)

        return {
            "status": "success",
            "event_id": event_id,
            "event_type": event_type
        }

    except Exception as e:
        # Mark event as failed
        await webhook_service.mark_event_failed(event_id, str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to process webhook: {str(e)}"
        )


@router.post("/veo")
async def veo_webhook(
    request: Request,
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """Handle Google Veo webhook events.

    Processes video generation events from Google Veo:
    - job.completed: Video generation completed
    - job.failed: Video generation failed

    Verifies webhook signature and ensures idempotency.
    """
    # Get raw payload and signature
    payload = await request.body()
    signature = request.headers.get("X-Veo-Signature", "")

    if not signature:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Missing X-Veo-Signature header"
        )

    # Verify signature
    webhook_service = WebhookService(db)
    if not webhook_service.verify_veo_signature(
        payload,
        signature,
        settings.GOOGLE_VEO_WEBHOOK_SECRET
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid signature"
        )

    # Parse event
    try:
        event = json.loads(payload)
    except json.JSONDecodeError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid JSON payload"
        )

    event_id = event.get("event_id")
    event_type = event.get("event_type")

    if not event_id or not event_type:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Missing event_id or event_type"
        )

    # Check idempotency
    if await webhook_service.check_event_processed(event_id):
        return {
            "status": "success",
            "message": f"Event {event_id} already processed"
        }

    # Create webhook event record
    await webhook_service.create_webhook_event(
        event_id=event_id,
        event_type=event_type,
        source="veo",
        payload=event
    )

    # Process event based on type
    try:
        if event_type == "job.completed":
            await _handle_veo_job_completed(event, db)
        elif event_type == "job.failed":
            await _handle_veo_job_failed(event, db)
        else:
            # Unknown event type, still mark as completed
            pass

        # Mark event as completed
        await webhook_service.mark_event_completed(event_id)

        return {
            "status": "success",
            "event_id": event_id,
            "event_type": event_type
        }

    except Exception as e:
        # Mark event as failed
        await webhook_service.mark_event_failed(event_id, str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to process webhook: {str(e)}"
        )


async def _handle_payment_succeeded(event: Dict[str, Any], db: AsyncSession) -> None:
    """Handle payment_intent.succeeded event."""
    payment_intent = event["data"]["object"]
    payment_id = payment_intent.get("metadata", {}).get("payment_id")

    if not payment_id:
        return  # No payment_id in metadata, skip

    # Update payment status
    payment_service = PaymentService(db)
    # This would need a method in PaymentService to update by stripe_payment_intent_id
    # For now, we'll assume it exists
    from uuid import UUID
    from datetime import datetime
    from sqlalchemy import select, update
    from app.models.payment import Payment

    query = select(Payment).where(Payment.id == UUID(payment_id))
    result = await db.execute(query)
    payment = result.scalar_one_or_none()

    if payment:
        payment.status = PaymentStatus.COMPLETED
        payment.completed_at = datetime.utcnow()
        payment.stripe_payment_intent_id = payment_intent["id"]
        await db.commit()


async def _handle_payment_failed(event: Dict[str, Any], db: AsyncSession) -> None:
    """Handle payment_intent.payment_failed event."""
    payment_intent = event["data"]["object"]
    payment_id = payment_intent.get("metadata", {}).get("payment_id")

    if not payment_id:
        return  # No payment_id in metadata, skip

    error_message = payment_intent.get("last_payment_error", {}).get("message", "Payment failed")

    from uuid import UUID
    from sqlalchemy import select
    from app.models.payment import Payment

    query = select(Payment).where(Payment.id == UUID(payment_id))
    result = await db.execute(query)
    payment = result.scalar_one_or_none()

    if payment:
        payment.status = PaymentStatus.FAILED
        payment.error_message = error_message
        await db.commit()


async def _handle_veo_job_completed(event: Dict[str, Any], db: AsyncSession) -> None:
    """Handle job.completed event from Veo."""
    data = event.get("data", {})
    request_id = data.get("request_id")
    video_url = data.get("video_url")

    if not request_id:
        return

    from sqlalchemy import select
    from app.models.video import VideoJob, Video

    # Find video job by veo_api_request_id
    query = select(VideoJob).where(VideoJob.veo_api_request_id == request_id)
    result = await db.execute(query)
    video_job = result.scalar_one_or_none()

    if video_job:
        from datetime import datetime
        from app.models.base import VideoJobStatus

        video_job.job_status = VideoJobStatus.COMPLETED
        video_job.completed_at = datetime.utcnow()
        video_job.progress_percentage = 100

        # Update associated video
        query = select(Video).where(Video.id == video_job.video_id)
        result = await db.execute(query)
        video = result.scalar_one_or_none()

        if video:
            video.status = VideoStatus.COMPLETED
            video.s3_url = video_url

        await db.commit()


async def _handle_veo_job_failed(event: Dict[str, Any], db: AsyncSession) -> None:
    """Handle job.failed event from Veo."""
    data = event.get("data", {})
    request_id = data.get("request_id")
    error_message = data.get("error", "Job failed")

    if not request_id:
        return

    from sqlalchemy import select
    from app.models.video import VideoJob, Video

    # Find video job by veo_api_request_id
    query = select(VideoJob).where(VideoJob.veo_api_request_id == request_id)
    result = await db.execute(query)
    video_job = result.scalar_one_or_none()

    if video_job:
        from datetime import datetime
        from app.models.base import VideoJobStatus

        video_job.job_status = VideoJobStatus.FAILED
        video_job.failure_reason = error_message
        video_job.completed_at = datetime.utcnow()

        # Update associated video
        query = select(Video).where(Video.id == video_job.video_id)
        result = await db.execute(query)
        video = result.scalar_one_or_none()

        if video:
            video.status = VideoStatus.FAILED
            video.error_message = error_message

        await db.commit()
```

**Step 5: Run tests to verify they pass**

```bash
pytest tests/unit/api/v1/test_webhooks.py -v
```
Expected: PASS (6 tests)

**Step 6: Register webhook router**

In `app/api/v1/__init__.py`, add:

```python
from app.api.v1 import webhooks

# In router registration section, add:
# app.include_router(webhooks.router)
```

**Step 7: Run all tests**

```bash
pytest tests/unit/api/v1/test_webhooks.py -v
```
Expected: All tests PASS

**Step 8: Commit**

```bash
git add app/api/v1/webhooks.py tests/unit/api/v1/test_webhooks.py app/core/config.py app/api/v1/__init__.py
git commit -m "feat(api): add webhook handlers for Stripe and Google Veo with signature verification"
```

---

## Task 4: Additional Webhook Tests

**Files:**
- Modify: `tests/unit/api/v1/test_webhooks.py` (add more edge cases)

**Step 1: Write tests for edge cases**

Add to `tests/unit/api/v1/test_webhooks.py`:

```python
@pytest.mark.asyncio
async def test_stripe_webhook_missing_signature():
    """Test Stripe webhook without signature header"""
    from fastapi.testclient import TestClient
    from app.main import app

    client = TestClient(app)
    response = client.post(
        "/api/v1/webhooks/stripe",
        json={"id": "evt_123", "type": "test"}
    )
    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert "Missing Stripe-Signature" in response.json()["detail"]


@pytest.mark.asyncio
async def test_stripe_webhook_invalid_json():
    """Test Stripe webhook with invalid JSON"""
    from fastapi.testclient import TestClient
    from app.main import app

    client = TestClient(app)
    response = client.post(
        "/api/v1/webhooks/stripe",
        content=b"invalid json",
        headers={"Stripe-Signature": "t=123,v1=sig"}
    )
    assert response.status_code == status.HTTP_400_BAD_REQUEST


@pytest.mark.asyncio
async def test_veo_webhook_missing_signature():
    """Test Veo webhook without signature header"""
    from fastapi.testclient import TestClient
    from app.main import app

    client = TestClient(app)
    response = client.post(
        "/api/v1/webhooks/veo",
        json={"event_id": "veo_123", "event_type": "test"}
    )
    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert "Missing X-Veo-Signature" in response.json()["detail"]


@pytest.mark.asyncio
async def test_stripe_webhook_unknown_event_type(test_client):
    """Test Stripe webhook with unknown event type"""
    payload = {
        "id": "evt_unknown_123",
        "type": "unknown.event.type",
        "data": {"object": {}}
    }

    payload_bytes = json.dumps(payload).encode()
    timestamp = "1234567890"
    secret = "whsec_test_secret"

    sig_payload = f"{timestamp}.{payload_bytes.decode()}"
    signature = hmac.new(
        secret.encode(),
        sig_payload.encode(),
        hashlib.sha256
    ).hexdigest()

    sig_header = f"t={timestamp},v1={signature}"

    with patch('app.core.config.settings.STRIPE_WEBHOOK_SECRET', secret):
        response = await test_client.post(
            "/api/v1/webhooks/stripe",
            content=payload_bytes,
            headers={"Stripe-Signature": sig_header}
        )

    # Unknown events should still return 200 OK
    assert response.status_code == status.HTTP_200_OK


@pytest.mark.asyncio
async def test_veo_webhook_job_completed_no_request_id(test_client):
    """Test Veo webhook with missing request_id"""
    payload = {
        "event_id": "veo_evt_123",
        "event_type": "job.completed",
        "data": {
            "status": "completed"
            # Missing request_id
        }
    }

    payload_bytes = json.dumps(payload).encode()
    secret = "veo_webhook_secret"

    signature = hmac.new(
        secret.encode(),
        payload_bytes,
        hashlib.sha256
    ).hexdigest()

    with patch('app.core.config.settings.GOOGLE_VEO_WEBHOOK_SECRET', secret):
        response = await test_client.post(
            "/api/v1/webhooks/veo",
            content=payload_bytes,
            headers={"X-Veo-Signature": signature}
        )

    # Should still return 200 OK even if request_id missing
    assert response.status_code == status.HTTP_200_OK


@pytest.mark.asyncio
async def test_stripe_webhook_payment_without_metadata(test_client):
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
        }
    }

    payload_bytes = json.dumps(payload).encode()
    timestamp = "1234567890"
    secret = "whsec_test_secret"

    sig_payload = f"{timestamp}.{payload_bytes.decode()}"
    signature = hmac.new(
        secret.encode(),
        sig_payload.encode(),
        hashlib.sha256
    ).hexdigest()

    sig_header = f"t={timestamp},v1={signature}"

    with patch('app.core.config.settings.STRIPE_WEBHOOK_SECRET', secret):
        response = await test_client.post(
            "/api/v1/webhooks/stripe",
            content=payload_bytes,
            headers={"Stripe-Signature": sig_header}
        )

    # Should handle gracefully
    assert response.status_code == status.HTTP_200_OK
```

**Step 2: Run new tests**

```bash
pytest tests/unit/api/v1/test_webhooks.py -v -k "missing_signature or invalid_json or unknown_event or no_request_id or without_metadata"
```
Expected: PASS (7 new tests)

**Step 3: Run all webhook tests**

```bash
pytest tests/unit/api/v1/test_webhooks.py -v
```
Expected: All 13 tests PASS

**Step 4: Commit**

```bash
git add tests/unit/api/v1/test_webhooks.py
git commit -m "test(webhooks): add edge case tests for webhooks (missing headers, invalid data, unknown events)"
```

---

## Task 5: Integration Test and Final Verification

**Files:**
- Test: `tests/integration/test_webhooks_integration.py` (optional, ~100 lines)
- Run: All unit tests
- Run: Coverage report

**Step 1: Run all webhook unit tests**

```bash
pytest tests/unit/api/v1/test_webhooks.py tests/unit/services/test_webhook.py tests/unit/models/test_webhook.py -v
```
Expected: All 20+ tests PASS

**Step 2: Run entire test suite**

```bash
pytest tests/ -v
```
Expected: All tests PASS, no regressions

**Step 3: Check test coverage**

```bash
pytest tests/ --cov=app.api.v1.webhooks --cov=app.services.webhook --cov=app.models.webhook --cov-report=term-missing
```
Expected: Coverage > 90%

**Step 4: Count lines of code**

```bash
wc -l app/api/v1/webhooks.py app/services/webhook.py app/models/webhook.py tests/unit/api/v1/test_webhooks.py tests/unit/services/test_webhook.py tests/unit/models/test_webhook.py
```
Expected: ~200 (webhooks.py) + ~150 (service) + ~80 (model) + ~250 (tests)

**Step 5: Final verification checklist**

- [ ] Webhook signature verification working (Stripe + Veo)
- [ ] Idempotency checks preventing duplicate processing
- [ ] Payment status updates on payment_intent events
- [ ] Video status updates on Veo job events
- [ ] All edge cases handled (missing headers, invalid JSON, unknown events)
- [ ] 20+ tests passing
- [ ] No test regressions
- [ ] Code coverage > 90%

**Step 6: Commit final changes**

```bash
git add .
git commit -m "feat(webhooks): complete webhook handlers implementation with 20+ tests"
```

---

## Verification Checklist

After completing all tasks, verify:

- [ ] `app/models/webhook.py` exists (~80 lines) with WebhookEvent model
- [ ] `app/services/webhook.py` exists (~150 lines) with signature verification
- [ ] `app/api/v1/webhooks.py` exists (~200 lines) with Stripe and Veo endpoints
- [ ] `tests/unit/models/test_webhook.py` exists with model tests
- [ ] `tests/unit/services/test_webhook.py` exists with service tests
- [ ] `tests/unit/api/v1/test_webhooks.py` exists with 13+ API tests
- [ ] All 20+ tests PASS
- [ ] Webhook signatures verified (HMAC-SHA256)
- [ ] Idempotency enforced (duplicate events ignored)
- [ ] Payment status updates working
- [ ] Video job status updates working
- [ ] No regressions in existing tests
- [ ] Test coverage > 90%

---

## Notes

- Webhook handlers MUST verify signatures before processing
- Idempotency is critical - use event_id as unique key
- Failed events should be logged but return 200 OK to external services
- Unknown event types should be accepted and logged
- Payment and video status updates must be atomic (within transaction)
