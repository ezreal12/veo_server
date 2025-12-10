"""
Payment management API endpoints.
Routes:
  POST /api/v1/payments
  GET /api/v1/payments/{payment_id}
  GET /api/v1/payments
  POST /api/v1/payments/{payment_id}/refund
"""

from fastapi import APIRouter, Depends, Query, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from uuid import UUID

from app.schemas.payment import (
    PaymentCreateRequest,
    PaymentResponse,
    RefundRequestCreate,
    RefundRequestResponse,
    PaginatedPaymentResponse
)
from app.services.payment import PaymentService
from app.core.dependencies import get_db, get_current_user
from app.core.exceptions import (
    PaymentProcessingError,
    PaymentNotFound,
    RefundRequestError
)

router = APIRouter(prefix="/api/v1/payments", tags=["payments"])


@router.post("", response_model=PaymentResponse, status_code=201)
async def create_payment(
    req: PaymentCreateRequest,
    user_id: UUID = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Create a new payment"""
    try:
        service = PaymentService(db)
        return await service.create_payment(user_id, req)
    except PaymentProcessingError as e:
        # Error handler will wrap this in proper format
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(e)
        )


@router.get("/{payment_id}", response_model=PaymentResponse)
async def get_payment(
    payment_id: UUID,
    user_id: UUID = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get payment details"""
    try:
        service = PaymentService(db)
        return await service.get_payment(user_id, payment_id)
    except PaymentNotFound as e:
        # Error handler will wrap this in proper format
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )


@router.get("", response_model=PaginatedPaymentResponse)
async def list_payments(
    user_id: UUID = Depends(get_current_user),
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db)
):
    """List user's payments with pagination"""
    service = PaymentService(db)
    return await service.list_payments(user_id, page, limit)


@router.post("/{payment_id}/refund", response_model=RefundRequestResponse, status_code=201)
async def request_refund(
    payment_id: UUID,
    req: RefundRequestCreate,
    user_id: UUID = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Request a refund for a payment"""
    try:
        service = PaymentService(db)
        return await service.request_refund(user_id, req)
    except PaymentNotFound as e:
        # Error handler will wrap this in proper format
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except RefundRequestError as e:
        # Error handler will wrap this in proper format
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
