"""Credit schemas"""

from pydantic import Field
from typing import Optional, List
from uuid import UUID
from datetime import datetime
from .base import UUIDTimestampedSchema, BaseSchema


class CreditRead(UUIDTimestampedSchema):
    """Schema for credit balance read response."""
    user_id: UUID
    total_purchased: int = Field(..., ge=0, description="총 구매 크레딧")
    total_spent: int = Field(..., ge=0, description="총 사용 크레딧")
    total_refunded: int = Field(..., ge=0, description="총 환불 크레딧")
    current_balance: int = Field(..., ge=0, description="현재 잔액")
    reserved_credits: int = Field(..., ge=0, description="예약된 크레딧")


class CreditUpdate(BaseSchema):
    """Schema for credit balance update."""
    total_purchased: Optional[int] = Field(None, ge=0)
    total_spent: Optional[int] = Field(None, ge=0)
    current_balance: Optional[int] = Field(None, ge=0)


class CreditTransactionCreate(BaseSchema):
    """Schema for credit transaction creation."""
    amount: int = Field(..., gt=0)
    reason: Optional[str] = Field(None, max_length=255)


class CreditTransactionRead(UUIDTimestampedSchema):
    """Schema for credit transaction read response."""
    user_id: UUID
    transaction_type: str
    amount: int
    reason: Optional[str]
    reference_id: Optional[str]


# Aliases for backward compatibility
CreditResponse = CreditRead
CreditHistoryResponse = List[CreditTransactionRead]
CreditTransactionResponse = CreditTransactionRead
