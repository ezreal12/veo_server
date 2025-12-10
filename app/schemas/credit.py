"""Credit schemas"""

from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field
from uuid import UUID
from enum import Enum


class CreditTransactionType(str, Enum):
    """Credit transaction type enumeration for schema validation"""
    CHARGE = "charge"
    DEDUCT = "deduct"
    REFUND = "refund"
    BONUS = "bonus"
    ADMIN_ADJUST = "admin_adjust"
    RESERVE = "reserve"
    CONFIRM = "confirm"
    RELEASE = "release"


class CreditResponse(BaseModel):
    """크레딧 잔액 응답 스키마"""
    user_id: UUID
    total_purchased: int = Field(..., ge=0, description="총 구매 크레딧")
    total_spent: int = Field(..., ge=0, description="총 사용 크레딧")
    total_refunded: int = Field(..., ge=0, description="총 환불 크레딧")
    current_balance: int = Field(..., ge=0, description="현재 잔액")
    reserved_credits: int = Field(..., ge=0, description="예약된 크레딧")

    class Config:
        json_schema_extra = {
            "example": {
                "user_id": "550e8400-e29b-41d4-a716-446655440000",
                "total_purchased": 10000,
                "total_spent": 3000,
                "total_refunded": 500,
                "current_balance": 7500,
                "reserved_credits": 1000
            }
        }


class CreditTransactionResponse(BaseModel):
    """크레딧 거래 응답 스키마"""
    id: UUID
    user_id: UUID
    transaction_type: CreditTransactionType
    amount: int = Field(..., gt=0, description="거래 금액 (항상 양수)")
    reason: Optional[str] = Field(None, max_length=255, description="거래 사유")
    reference_id: Optional[str] = Field(None, max_length=128, description="참조 ID")
    reference_type: Optional[str] = Field(None, max_length=50, description="참조 타입")
    status: str = Field(..., max_length=50, description="거래 상태")
    created_at: datetime

    class Config:
        json_schema_extra = {
            "example": {
                "id": "550e8400-e29b-41d4-a716-446655440000",
                "user_id": "660e8400-e29b-41d4-a716-446655440001",
                "transaction_type": "charge",
                "amount": 5000,
                "reason": "Credit purchase",
                "reference_id": "pay_123",
                "reference_type": "payment",
                "status": "completed",
                "created_at": "2025-12-10T10:00:00Z"
            }
        }


class CreditPurchaseRequest(BaseModel):
    """크레딧 구매 요청 스키마"""
    amount: int = Field(..., gt=0, description="구매할 크레딧 금액 (양수만 허용)")
    payment_intent_id: Optional[str] = Field(None, max_length=128, description="결제 인텐트 ID (선택사항)")

    class Config:
        json_schema_extra = {
            "example": {
                "amount": 10000,
                "payment_intent_id": "pi_123456"
            }
        }


class CreditHistoryResponse(BaseModel):
    """크레딧 거래 이력 응답 스키마"""
    transactions: List[CreditTransactionResponse] = Field(
        default_factory=list,
        description="거래 목록"
    )
    total_count: int = Field(..., ge=0, description="전체 거래 수")
    page: int = Field(..., gt=0, description="현재 페이지 번호 (1부터 시작)")
    page_size: int = Field(..., gt=0, description="페이지 크기")

    class Config:
        json_schema_extra = {
            "example": {
                "transactions": [
                    {
                        "id": "550e8400-e29b-41d4-a716-446655440000",
                        "user_id": "660e8400-e29b-41d4-a716-446655440001",
                        "transaction_type": "charge",
                        "amount": 5000,
                        "reason": "Credit purchase",
                        "reference_id": "pay_123",
                        "reference_type": "payment",
                        "status": "completed",
                        "created_at": "2025-12-10T10:00:00Z"
                    }
                ],
                "total_count": 1,
                "page": 1,
                "page_size": 10
            }
        }
