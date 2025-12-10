import pytest
from datetime import datetime
from uuid import UUID
from pydantic import ValidationError
from app.schemas.credit import (
    CreditResponse,
    CreditTransactionResponse,
    CreditPurchaseRequest,
    CreditHistoryResponse
)


class TestCreditResponse:
    def test_valid_credit_response(self):
        """유효한 크레딧 응답"""
        data = {
            "user_id": "550e8400-e29b-41d4-a716-446655440000",
            "total_purchased": 10000,
            "total_spent": 3000,
            "total_refunded": 500,
            "current_balance": 7500,
            "reserved_credits": 1000
        }
        schema = CreditResponse(**data)
        assert schema.user_id == UUID("550e8400-e29b-41d4-a716-446655440000")
        assert schema.total_purchased == 10000
        assert schema.current_balance == 7500

    def test_negative_values_not_allowed(self):
        """음수 값 허용 안함"""
        data = {
            "user_id": "550e8400-e29b-41d4-a716-446655440000",
            "total_purchased": -1000,
            "total_spent": 0,
            "total_refunded": 0,
            "current_balance": 0,
            "reserved_credits": 0
        }
        with pytest.raises(ValidationError):
            CreditResponse(**data)

    def test_required_fields(self):
        """필수 필드 검증"""
        with pytest.raises(ValidationError):
            CreditResponse(user_id="550e8400-e29b-41d4-a716-446655440000")

    def test_zero_values_allowed(self):
        """0 값 허용"""
        data = {
            "user_id": "550e8400-e29b-41d4-a716-446655440000",
            "total_purchased": 0,
            "total_spent": 0,
            "total_refunded": 0,
            "current_balance": 0,
            "reserved_credits": 0
        }
        schema = CreditResponse(**data)
        assert schema.current_balance == 0


class TestCreditTransactionResponse:
    def test_valid_transaction_response(self):
        """유효한 거래 응답"""
        data = {
            "id": "550e8400-e29b-41d4-a716-446655440000",
            "user_id": "660e8400-e29b-41d4-a716-446655440001",
            "transaction_type": "charge",
            "amount": 5000,
            "reason": "Credit purchase",
            "reference_id": "pay_123",
            "reference_type": "payment",
            "status": "completed",
            "created_at": datetime.now().isoformat()
        }
        schema = CreditTransactionResponse(**data)
        assert schema.transaction_type == "charge"
        assert schema.amount == 5000

    def test_invalid_transaction_type(self):
        """잘못된 거래 타입"""
        data = {
            "id": "550e8400-e29b-41d4-a716-446655440000",
            "user_id": "660e8400-e29b-41d4-a716-446655440001",
            "transaction_type": "invalid_type",
            "amount": 5000,
            "status": "completed",
            "created_at": datetime.now().isoformat()
        }
        with pytest.raises(ValidationError):
            CreditTransactionResponse(**data)

    def test_negative_amount_not_allowed(self):
        """음수 금액 허용 안함"""
        data = {
            "id": "550e8400-e29b-41d4-a716-446655440000",
            "user_id": "660e8400-e29b-41d4-a716-446655440001",
            "transaction_type": "deduct",
            "amount": -1000,
            "status": "completed",
            "created_at": datetime.now().isoformat()
        }
        with pytest.raises(ValidationError):
            CreditTransactionResponse(**data)

    def test_optional_fields(self):
        """선택적 필드 테스트"""
        data = {
            "id": "550e8400-e29b-41d4-a716-446655440000",
            "user_id": "660e8400-e29b-41d4-a716-446655440001",
            "transaction_type": "bonus",
            "amount": 1000,
            "status": "completed",
            "created_at": datetime.now().isoformat()
        }
        schema = CreditTransactionResponse(**data)
        assert schema.reason is None
        assert schema.reference_id is None

    def test_all_transaction_types(self):
        """모든 거래 타입 테스트"""
        valid_types = ["charge", "deduct", "refund", "bonus", "admin_adjust", "reserve", "confirm", "release"]
        for txn_type in valid_types:
            data = {
                "id": "550e8400-e29b-41d4-a716-446655440000",
                "user_id": "660e8400-e29b-41d4-a716-446655440001",
                "transaction_type": txn_type,
                "amount": 1000,
                "status": "completed",
                "created_at": datetime.now().isoformat()
            }
            schema = CreditTransactionResponse(**data)
            assert schema.transaction_type == txn_type


class TestCreditPurchaseRequest:
    def test_valid_purchase_request(self):
        """유효한 구매 요청"""
        data = {
            "amount": 10000,
            "payment_intent_id": "pi_123456"
        }
        schema = CreditPurchaseRequest(**data)
        assert schema.amount == 10000
        assert schema.payment_intent_id == "pi_123456"

    def test_zero_amount_not_allowed(self):
        """0 금액 허용 안함"""
        data = {
            "amount": 0
        }
        with pytest.raises(ValidationError):
            CreditPurchaseRequest(**data)

    def test_negative_amount_not_allowed(self):
        """음수 금액 허용 안함"""
        data = {
            "amount": -5000
        }
        with pytest.raises(ValidationError):
            CreditPurchaseRequest(**data)

    def test_payment_intent_id_optional(self):
        """payment_intent_id는 선택사항"""
        data = {
            "amount": 5000
        }
        schema = CreditPurchaseRequest(**data)
        assert schema.amount == 5000
        assert schema.payment_intent_id is None

    def test_minimum_amount_1(self):
        """최소 금액 1"""
        data = {
            "amount": 1
        }
        schema = CreditPurchaseRequest(**data)
        assert schema.amount == 1


class TestCreditHistoryResponse:
    def test_valid_history_response(self):
        """유효한 거래 이력 응답"""
        transactions = [
            {
                "id": "550e8400-e29b-41d4-a716-446655440000",
                "user_id": "660e8400-e29b-41d4-a716-446655440001",
                "transaction_type": "charge",
                "amount": 5000,
                "status": "completed",
                "created_at": datetime.now().isoformat()
            },
            {
                "id": "770e8400-e29b-41d4-a716-446655440002",
                "user_id": "660e8400-e29b-41d4-a716-446655440001",
                "transaction_type": "deduct",
                "amount": 1000,
                "status": "completed",
                "created_at": datetime.now().isoformat()
            }
        ]
        data = {
            "transactions": transactions,
            "total_count": 2,
            "page": 1,
            "page_size": 10
        }
        schema = CreditHistoryResponse(**data)
        assert len(schema.transactions) == 2
        assert schema.total_count == 2

    def test_empty_transactions_list(self):
        """빈 거래 목록"""
        data = {
            "transactions": [],
            "total_count": 0,
            "page": 1,
            "page_size": 10
        }
        schema = CreditHistoryResponse(**data)
        assert len(schema.transactions) == 0
        assert schema.total_count == 0

    def test_pagination_fields(self):
        """페이지네이션 필드 검증"""
        data = {
            "transactions": [],
            "total_count": 100,
            "page": 3,
            "page_size": 20
        }
        schema = CreditHistoryResponse(**data)
        assert schema.page == 3
        assert schema.page_size == 20
        assert schema.total_count == 100

    def test_invalid_page_number(self):
        """잘못된 페이지 번호 (0 이하)"""
        data = {
            "transactions": [],
            "total_count": 0,
            "page": 0,
            "page_size": 10
        }
        with pytest.raises(ValidationError):
            CreditHistoryResponse(**data)

    def test_invalid_page_size(self):
        """잘못된 페이지 크기 (0 이하)"""
        data = {
            "transactions": [],
            "total_count": 0,
            "page": 1,
            "page_size": 0
        }
        with pytest.raises(ValidationError):
            CreditHistoryResponse(**data)
