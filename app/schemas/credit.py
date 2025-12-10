"""
VEO Server - Credit Schemas

Credit balance and transaction validation schemas.
"""

from pydantic import Field, field_serializer
from typing import Optional, Literal
from uuid import UUID
from datetime import datetime
from .base import UUIDTimestampedSchema, BaseSchema
from app.models.credit import TransactionType


class CreditRead(UUIDTimestampedSchema):
    """Schema for credit balance read response.

    Used in GET /credits/{id} responses.
    """
    user_id: UUID
    available_credits: float = Field(..., ge=0)
    reserved_credits: float = Field(..., ge=0)
    total_spent: float = Field(..., ge=0)


class CreditUpdate(BaseSchema):
    """Schema for credit balance update.

    Used in PATCH /credits/{id} requests.
    All fields are optional for partial updates.
    """
    available_credits: Optional[float] = Field(None, ge=0)
    reserved_credits: Optional[float] = Field(None, ge=0)
    total_spent: Optional[float] = Field(None, ge=0)


class CreditTransactionCreate(BaseSchema):
    """Schema for credit transaction creation.

    Used in POST /credits/transactions requests.
    """
    credit_id: UUID
    amount: float = Field(..., gt=0)
    type: Literal["PURCHASE", "USAGE", "REFUND"]
    reference_id: Optional[str] = Field(None, max_length=255)


class CreditTransactionRead(UUIDTimestampedSchema):
    """Schema for credit transaction read response.

    Used in GET /credits/transactions/{id} responses.
    """
    credit_id: UUID
    amount: float
    type: Literal["PURCHASE", "USAGE", "REFUND"]
    reference_id: Optional[str]
    timestamp: datetime

    @field_serializer('type')
    def serialize_type(self, value):
        """Serialize TransactionType enum to string"""
        if isinstance(value, TransactionType):
            return value.value
        return value
