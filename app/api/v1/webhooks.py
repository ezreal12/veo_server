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
from datetime import datetime
from uuid import UUID

from sqlalchemy import select

from app.services.webhook import WebhookService
from app.core.dependencies import get_db
from app.core.config import settings
from app.models.base import PaymentStatus, VideoStatus, VideoJobStatus
from app.models.payment import Payment
from app.models.video import VideoJob, Video

router = APIRouter(prefix="/api/v1/webhooks", tags=["webhooks"])


@router.post("/stripe")
async def stripe_webhook(request: Request, db: AsyncSession = Depends(get_db)) -> Dict[str, Any]:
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
            status_code=status.HTTP_400_BAD_REQUEST, detail="Missing Stripe-Signature header"
        )

    # Verify signature
    webhook_service = WebhookService(db)
    if not webhook_service.verify_stripe_signature(
        payload, signature, settings.STRIPE_WEBHOOK_SECRET
    ):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid signature")

    # Parse event
    try:
        event = json.loads(payload)
    except json.JSONDecodeError:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid JSON payload")

    event_id = event.get("id")
    event_type = event.get("type")

    if not event_id or not event_type:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Missing event id or type"
        )

    # Check idempotency
    if await webhook_service.check_event_processed(event_id):
        return {"status": "success", "message": f"Event {event_id} already processed"}

    # Create webhook event record
    await webhook_service.create_webhook_event(
        event_id=event_id, event_type=event_type, source="stripe", payload=event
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

        return {"status": "success", "event_id": event_id, "event_type": event_type}

    except Exception as e:
        # Mark event as failed
        await webhook_service.mark_event_failed(event_id, str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to process webhook: {str(e)}",
        )


@router.post("/veo")
async def veo_webhook(request: Request, db: AsyncSession = Depends(get_db)) -> Dict[str, Any]:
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
            status_code=status.HTTP_400_BAD_REQUEST, detail="Missing X-Veo-Signature header"
        )

    # Verify signature
    webhook_service = WebhookService(db)
    if not webhook_service.verify_veo_signature(
        payload, signature, settings.GOOGLE_VEO_WEBHOOK_SECRET
    ):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid signature")

    # Parse event
    try:
        event = json.loads(payload)
    except json.JSONDecodeError:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid JSON payload")

    event_id = event.get("event_id")
    event_type = event.get("event_type")

    if not event_id or not event_type:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Missing event_id or event_type"
        )

    # Check idempotency
    if await webhook_service.check_event_processed(event_id):
        return {"status": "success", "message": f"Event {event_id} already processed"}

    # Create webhook event record
    await webhook_service.create_webhook_event(
        event_id=event_id, event_type=event_type, source="veo", payload=event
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

        return {"status": "success", "event_id": event_id, "event_type": event_type}

    except Exception as e:
        # Mark event as failed
        await webhook_service.mark_event_failed(event_id, str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to process webhook: {str(e)}",
        )


async def _handle_payment_succeeded(event: Dict[str, Any], db: AsyncSession) -> None:
    """Handle payment_intent.succeeded event."""
    payment_intent = event["data"]["object"]
    payment_id = payment_intent.get("metadata", {}).get("payment_id")

    if not payment_id:
        return  # No payment_id in metadata, skip

    # Update payment status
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

    # Find video job by veo_api_request_id
    query = select(VideoJob).where(VideoJob.veo_api_request_id == request_id)
    result = await db.execute(query)
    video_job = result.scalar_one_or_none()

    if video_job:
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

    # Find video job by veo_api_request_id
    query = select(VideoJob).where(VideoJob.veo_api_request_id == request_id)
    result = await db.execute(query)
    video_job = result.scalar_one_or_none()

    if video_job:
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
