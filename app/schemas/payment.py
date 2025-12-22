"""
VEO Server - Payment Schemas

결제, 구독, 인보이스 관련 스키마
"""

from pydantic import Field
from typing import Optional, Literal, List
from uuid import UUID
from decimal import Decimal
from datetime import datetime
from .base import BaseSchema, UUIDTimestampedSchema


class PaymentMethodCreate(BaseSchema):
    """Schema for payment method creation"""
    user_id: UUID
    payment_type: Literal["CARD", "BANK_ACCOUNT", "PAYPAL"]
    provider: str = Field(..., max_length=50)
    provider_id: str = Field(..., max_length=255)
    is_default: bool = False


class PaymentMethodRead(UUIDTimestampedSchema):
    """Schema for payment method read response"""
    user_id: UUID
    payment_type: str
    provider: str
    last_four: Optional[str] = Field(None, max_length=4)
    is_default: bool


class PaymentMethodUpdate(BaseSchema):
    """Schema for payment method update"""
    is_default: Optional[bool] = None
    provider_id: Optional[str] = Field(None, max_length=255)


class PaymentCreate(BaseSchema):
    """Schema for payment creation"""
    amount_usd: Decimal = Field(
        ...,
        gt=0,
        description="Payment amount in USD (2 decimal places)"
    )
    credit_amount: int = Field(
        ...,
        gt=0,
        description="Amount of credits to purchase"
    )
    payment_method: str = Field(
        default="card",
        max_length=50,
        description="Payment method type (e.g., 'card', 'bank_transfer')"
    )


class PaymentRead(UUIDTimestampedSchema):
    """Schema for payment read response - matches Payment model and PaymentService return values"""
    user_id: UUID
    amount_usd: Decimal = Field(..., description="Payment amount in USD (2 decimal places)")
    credit_amount: int = Field(..., description="Amount of credits purchased")
    payment_method: str = Field(..., max_length=50, description="Payment method type (e.g., 'card', 'bank_transfer')")
    status: Literal["PENDING", "COMPLETED", "FAILED", "REFUNDED"]
    stripe_payment_intent_id: Optional[str] = Field(None, max_length=128)
    completed_at: Optional[datetime] = None
    error_message: Optional[str] = Field(None, max_length=512)
    refund_amount_usd: Optional[Decimal] = Field(None, description="Refund amount in USD (2 decimal places)")


class InvoiceRead(UUIDTimestampedSchema):
    """Schema for invoice read response"""
    payment_id: UUID
    invoice_number: str = Field(..., max_length=100)
    total_amount: Decimal
    tax: Optional[Decimal] = None


class SubscriptionCreate(BaseSchema):
    """Schema for subscription creation"""
    user_id: UUID
    plan_type: Literal["FREE", "PRO", "ENTERPRISE"]


class SubscriptionRead(UUIDTimestampedSchema):
    """Schema for subscription read response"""
    user_id: UUID
    plan_type: str
    status: Literal["ACTIVE", "CANCELLED", "EXPIRED", "TRIAL"]
    current_period_end: Optional[datetime] = None


class RefundRequestCreate(BaseSchema):
    """Schema for refund request creation"""
    payment_id: UUID
    requested_amount_usd: Decimal = Field(..., gt=0, description="Requested refund amount in USD (2 decimal places)")
    reason: Literal["TECHNICAL_ISSUE", "USER_REQUEST", "OTHER"]
    description: Optional[str] = Field(None, max_length=2048)


class RefundRequestRead(UUIDTimestampedSchema):
    """Schema for refund request read response"""
    payment_id: UUID
    user_id: UUID
    requested_amount_usd: Decimal
    reason: str
    description: Optional[str]
    status: Literal["PENDING", "APPROVED", "REJECTED", "COMPLETED", "FAILED"]
    approved_amount_usd: Optional[Decimal] = None
    reviewed_by_admin_id: Optional[UUID] = None
    reviewed_at: Optional[datetime] = None
    review_notes: Optional[str] = None
    completed_at: Optional[datetime] = None


class PaginatedPaymentResponse(BaseSchema):
    """Schema for paginated payment response"""
    items: List['PaymentRead']
    total: int
    page: int = Field(..., ge=1)
    page_size: int = Field(..., ge=1, le=100)
    total_pages: int = Field(..., ge=0)


# Aliases for backward compatibility
PaymentCreateRequest = PaymentCreate
PaymentResponse = PaymentRead
RefundRequestResponse = RefundRequestRead
