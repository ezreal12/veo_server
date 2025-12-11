"""Payment schemas for API requests/responses.

This module provides:
- PaymentCreateRequest: 결제 생성 요청
- PaymentResponse: 결제 응답
- RefundRequestCreate: 환급 요청 생성
- RefundRequestResponse: 환급 요청 응답
- PaginatedPaymentResponse: 페이지네이션된 결제 목록 응답
"""
from datetime import datetime
from decimal import Decimal
from typing import Annotated, List, Optional
from uuid import UUID

from pydantic import BaseModel, Field, field_validator, condecimal

from app.models.base import PaymentStatus, RefundRequestReason, RefundRequestStatus


class PaymentCreateRequest(BaseModel):
    """Payment creation request schema.

    사용자가 크레딧을 구매하기 위한 결제 요청을 생성합니다.
    """

    amount_usd: Annotated[Decimal, condecimal(max_digits=10, decimal_places=2)] = Field(
        ...,
        description="Payment amount in USD",
    )
    credit_amount: int = Field(
        ...,
        description="Amount of credits to purchase",
        gt=0,
    )
    payment_method: str = Field(
        ...,
        description="Payment method (e.g., credit_card, bank_transfer)",
        max_length=50,
    )

    @field_validator("amount_usd")
    @classmethod
    def validate_amount_positive(cls, v: Decimal) -> Decimal:
        """Validate that amount is greater than 0."""
        if v <= 0:
            raise ValueError("amount_usd must be greater than 0")
        return v

    model_config = {
        "json_schema_extra": {
            "example": {
                "amount_usd": "99.99",
                "credit_amount": 1000,
                "payment_method": "credit_card",
            }
        }
    }


class PaymentResponse(BaseModel):
    """Payment response schema.

    결제 정보를 반환합니다.
    """

    id: UUID
    user_id: UUID
    amount_usd: Annotated[Decimal, condecimal(max_digits=10, decimal_places=2)]
    credit_amount: int
    status: str = Field(
        description="Payment status (pending, completed, failed, refunded, canceled)"
    )
    payment_method: str
    stripe_payment_intent_id: Optional[str] = None
    completed_at: Optional[datetime] = None
    error_message: Optional[str] = None
    refund_amount_usd: Optional[
        Annotated[Decimal, condecimal(max_digits=10, decimal_places=2)]
    ] = None
    created_at: datetime

    @field_validator("status")
    @classmethod
    def validate_status(cls, v: str) -> str:
        """Validate that status is a valid PaymentStatus enum value."""
        try:
            PaymentStatus(v)
        except ValueError:
            raise ValueError(f"Invalid payment status: {v}")
        return v

    model_config = {
        "json_schema_extra": {
            "example": {
                "id": "550e8400-e29b-41d4-a716-446655440000",
                "user_id": "550e8400-e29b-41d4-a716-446655440001",
                "amount_usd": "99.99",
                "credit_amount": 1000,
                "status": "completed",
                "payment_method": "credit_card",
                "stripe_payment_intent_id": "pi_1234567890",
                "completed_at": "2024-01-01T00:00:00Z",
                "error_message": None,
                "refund_amount_usd": None,
                "created_at": "2024-01-01T00:00:00Z",
            }
        }
    }


class RefundRequestCreate(BaseModel):
    """Refund request creation schema.

    사용자가 결제에 대한 환급을 요청합니다.
    """

    payment_id: UUID = Field(..., description="Payment ID to request refund for")
    requested_amount_usd: Annotated[Decimal, condecimal(max_digits=10, decimal_places=2)] = Field(
        ...,
        description="Requested refund amount in USD",
    )
    reason: str = Field(
        ...,
        description="Refund reason (technical_issue, user_request, other)",
    )
    description: Optional[str] = Field(
        None,
        description="Detailed description of refund reason",
        max_length=2048,
    )

    @field_validator("requested_amount_usd")
    @classmethod
    def validate_amount_positive(cls, v: Decimal) -> Decimal:
        """Validate that refund amount is greater than 0."""
        if v <= 0:
            raise ValueError("requested_amount_usd must be greater than 0")
        return v

    @field_validator("reason")
    @classmethod
    def validate_reason(cls, v: str) -> str:
        """Validate that reason is a valid RefundRequestReason enum value."""
        try:
            RefundRequestReason(v)
        except ValueError:
            raise ValueError(f"Invalid refund reason: {v}")
        return v

    model_config = {
        "json_schema_extra": {
            "example": {
                "payment_id": "550e8400-e29b-41d4-a716-446655440000",
                "requested_amount_usd": "50.00",
                "reason": "technical_issue",
                "description": "Video generation failed",
            }
        }
    }


class RefundRequestResponse(BaseModel):
    """Refund request response schema.

    환급 요청 정보를 반환합니다.
    """

    id: UUID
    payment_id: UUID
    user_id: UUID
    requested_amount_usd: Annotated[Decimal, condecimal(max_digits=10, decimal_places=2)]
    reason: str = Field(description="Refund reason")
    description: Optional[str] = None
    status: str = Field(
        description="Refund request status (pending, approved, rejected, completed, failed)"
    )
    approved_amount_usd: Optional[
        Annotated[Decimal, condecimal(max_digits=10, decimal_places=2)]
    ] = None
    reviewed_by_admin_id: Optional[UUID] = None
    reviewed_at: Optional[datetime] = None
    review_notes: Optional[str] = None
    completed_at: Optional[datetime] = None
    created_at: datetime

    @field_validator("status")
    @classmethod
    def validate_status(cls, v: str) -> str:
        """Validate that status is a valid RefundRequestStatus enum value."""
        try:
            RefundRequestStatus(v)
        except ValueError:
            raise ValueError(f"Invalid refund status: {v}")
        return v

    @field_validator("reason")
    @classmethod
    def validate_reason(cls, v: str) -> str:
        """Validate that reason is a valid RefundRequestReason enum value."""
        try:
            RefundRequestReason(v)
        except ValueError:
            raise ValueError(f"Invalid refund reason: {v}")
        return v

    model_config = {
        "json_schema_extra": {
            "example": {
                "id": "550e8400-e29b-41d4-a716-446655440002",
                "payment_id": "550e8400-e29b-41d4-a716-446655440000",
                "user_id": "550e8400-e29b-41d4-a716-446655440001",
                "requested_amount_usd": "50.00",
                "reason": "technical_issue",
                "description": "Video generation failed",
                "status": "approved",
                "approved_amount_usd": "50.00",
                "reviewed_by_admin_id": "550e8400-e29b-41d4-a716-446655440003",
                "reviewed_at": "2024-01-02T00:00:00Z",
                "review_notes": "Approved due to technical issue",
                "completed_at": None,
                "created_at": "2024-01-01T00:00:00Z",
            }
        }
    }


class PaginatedPaymentResponse(BaseModel):
    """Paginated payment list response schema.

    페이지네이션된 결제 목록을 반환합니다.
    """

    items: List[PaymentResponse] = Field(default_factory=list, description="List of payments")
    page: int = Field(..., gt=0, description="Current page number")
    limit: int = Field(..., gt=0, description="Items per page")
    total: int = Field(..., ge=0, description="Total number of items")
    total_pages: int = Field(..., ge=0, description="Total number of pages")

    model_config = {
        "json_schema_extra": {
            "example": {
                "items": [
                    {
                        "id": "550e8400-e29b-41d4-a716-446655440000",
                        "user_id": "550e8400-e29b-41d4-a716-446655440001",
                        "amount_usd": "99.99",
                        "credit_amount": 1000,
                        "status": "completed",
                        "payment_method": "credit_card",
                        "stripe_payment_intent_id": "pi_1234567890",
                        "completed_at": "2024-01-01T00:00:00Z",
                        "error_message": None,
                        "refund_amount_usd": None,
                        "created_at": "2024-01-01T00:00:00Z",
                    }
                ],
                "page": 1,
                "limit": 10,
                "total": 1,
                "total_pages": 1,
            }
        }
    }
