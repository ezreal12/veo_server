"""
VEO Server - Payment Schemas

결제, 구독, 인보이스 관련 스키마
"""

from pydantic import Field
from typing import Optional, Literal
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
    user_id: UUID
    payment_method_id: UUID
    amount: Decimal = Field(..., decimal_places=2, gt=0)
    currency: Literal["USD", "EUR", "KRW"] = "USD"


class PaymentRead(UUIDTimestampedSchema):
    """Schema for payment read response"""
    user_id: UUID
    payment_method_id: Optional[UUID] = None
    amount: Decimal
    currency: str
    status: Literal["PENDING", "COMPLETED", "FAILED", "REFUNDED"]
    stripe_payment_intent_id: Optional[str] = None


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
