"""Unit tests for payment schemas.

Tests for:
- PaymentCreateRequest
- PaymentResponse
- RefundRequestCreate
- RefundRequestResponse
- PaginatedPaymentResponse
"""
import pytest
from datetime import datetime
from decimal import Decimal
from uuid import UUID, uuid4
from pydantic import ValidationError

from app.schemas.payment import (
    PaymentCreateRequest,
    PaymentResponse,
    RefundRequestCreate,
    RefundRequestResponse,
    PaginatedPaymentResponse,
)


class TestPaymentCreateRequest:
    """Test PaymentCreateRequest schema."""

    def test_valid_payment_request(self):
        """유효한 결제 요청 - USD 금액"""
        data = {
            "amount_usd": "99.99",
            "credit_amount": 1000,
            "payment_method": "credit_card",
        }
        schema = PaymentCreateRequest(**data)
        assert schema.amount_usd == Decimal("99.99")
        assert schema.credit_amount == 1000
        assert schema.payment_method == "credit_card"

    def test_amount_must_be_positive(self):
        """금액은 양수여야 함"""
        data = {
            "amount_usd": "-10.00",
            "credit_amount": 100,
            "payment_method": "credit_card",
        }
        with pytest.raises(ValidationError) as exc_info:
            PaymentCreateRequest(**data)
        assert "greater than 0" in str(exc_info.value).lower()

    def test_amount_zero_invalid(self):
        """금액 0은 유효하지 않음"""
        data = {
            "amount_usd": "0.00",
            "credit_amount": 100,
            "payment_method": "credit_card",
        }
        with pytest.raises(ValidationError):
            PaymentCreateRequest(**data)

    def test_credit_amount_must_be_positive(self):
        """크레딧 수량은 양수여야 함"""
        data = {
            "amount_usd": "10.00",
            "credit_amount": 0,
            "payment_method": "credit_card",
        }
        with pytest.raises(ValidationError) as exc_info:
            PaymentCreateRequest(**data)
        assert "greater than 0" in str(exc_info.value).lower()

    def test_required_fields(self):
        """필수 필드 검증"""
        with pytest.raises(ValidationError):
            PaymentCreateRequest(amount_usd="10.00")

    def test_decimal_precision(self):
        """소수점 2자리까지 허용"""
        data = {
            "amount_usd": "10.99",
            "credit_amount": 100,
            "payment_method": "credit_card",
        }
        schema = PaymentCreateRequest(**data)
        assert schema.amount_usd == Decimal("10.99")


class TestPaymentResponse:
    """Test PaymentResponse schema."""

    def test_valid_payment_response(self):
        """유효한 결제 응답"""
        data = {
            "id": str(uuid4()),
            "user_id": str(uuid4()),
            "amount_usd": "99.99",
            "credit_amount": 1000,
            "status": "completed",
            "payment_method": "credit_card",
            "stripe_payment_intent_id": "pi_1234567890",
            "created_at": datetime.now().isoformat(),
        }
        schema = PaymentResponse(**data)
        assert schema.status == "completed"
        assert schema.amount_usd == Decimal("99.99")

    def test_status_enum_validation(self):
        """status는 유효한 Enum 값만 허용"""
        data = {
            "id": str(uuid4()),
            "user_id": str(uuid4()),
            "amount_usd": "99.99",
            "credit_amount": 1000,
            "status": "invalid_status",
            "payment_method": "credit_card",
            "created_at": datetime.now().isoformat(),
        }
        with pytest.raises(ValidationError):
            PaymentResponse(**data)

    def test_completed_payment_with_timestamp(self):
        """완료된 결제는 completed_at 포함 가능"""
        completed_time = datetime.now()
        data = {
            "id": str(uuid4()),
            "user_id": str(uuid4()),
            "amount_usd": "50.00",
            "credit_amount": 500,
            "status": "completed",
            "payment_method": "credit_card",
            "created_at": datetime.now().isoformat(),
            "completed_at": completed_time.isoformat(),
        }
        schema = PaymentResponse(**data)
        assert schema.completed_at is not None

    def test_optional_fields(self):
        """선택적 필드는 None 가능"""
        data = {
            "id": str(uuid4()),
            "user_id": str(uuid4()),
            "amount_usd": "10.00",
            "credit_amount": 100,
            "status": "pending",
            "payment_method": "credit_card",
            "created_at": datetime.now().isoformat(),
        }
        schema = PaymentResponse(**data)
        assert schema.stripe_payment_intent_id is None
        assert schema.completed_at is None


class TestRefundRequestCreate:
    """Test RefundRequestCreate schema."""

    def test_valid_refund_request(self):
        """유효한 환급 요청"""
        data = {
            "payment_id": str(uuid4()),
            "requested_amount_usd": "50.00",
            "reason": "technical_issue",
            "description": "Video generation failed",
        }
        schema = RefundRequestCreate(**data)
        assert schema.reason == "technical_issue"
        assert schema.requested_amount_usd == Decimal("50.00")

    def test_reason_enum_validation(self):
        """reason은 유효한 Enum 값만 허용"""
        data = {
            "payment_id": str(uuid4()),
            "requested_amount_usd": "50.00",
            "reason": "invalid_reason",
        }
        with pytest.raises(ValidationError):
            RefundRequestCreate(**data)

    def test_amount_must_be_positive(self):
        """환급 금액은 양수여야 함"""
        data = {
            "payment_id": str(uuid4()),
            "requested_amount_usd": "-10.00",
            "reason": "user_request",
        }
        with pytest.raises(ValidationError):
            RefundRequestCreate(**data)

    def test_description_optional(self):
        """description은 선택적"""
        data = {
            "payment_id": str(uuid4()),
            "requested_amount_usd": "50.00",
            "reason": "other",
        }
        schema = RefundRequestCreate(**data)
        assert schema.description is None


class TestRefundRequestResponse:
    """Test RefundRequestResponse schema."""

    def test_valid_refund_response(self):
        """유효한 환급 응답"""
        data = {
            "id": str(uuid4()),
            "payment_id": str(uuid4()),
            "user_id": str(uuid4()),
            "requested_amount_usd": "50.00",
            "reason": "technical_issue",
            "status": "pending",
            "created_at": datetime.now().isoformat(),
        }
        schema = RefundRequestResponse(**data)
        assert schema.status == "pending"

    def test_status_enum_validation(self):
        """status는 유효한 Enum 값만 허용"""
        data = {
            "id": str(uuid4()),
            "payment_id": str(uuid4()),
            "user_id": str(uuid4()),
            "requested_amount_usd": "50.00",
            "reason": "user_request",
            "status": "invalid_status",
            "created_at": datetime.now().isoformat(),
        }
        with pytest.raises(ValidationError):
            RefundRequestResponse(**data)

    def test_approved_refund_with_amount(self):
        """승인된 환급은 approved_amount_usd 포함"""
        data = {
            "id": str(uuid4()),
            "payment_id": str(uuid4()),
            "user_id": str(uuid4()),
            "requested_amount_usd": "50.00",
            "reason": "technical_issue",
            "status": "approved",
            "approved_amount_usd": "50.00",
            "created_at": datetime.now().isoformat(),
        }
        schema = RefundRequestResponse(**data)
        assert schema.approved_amount_usd == Decimal("50.00")

    def test_reviewed_refund_with_admin(self):
        """검토된 환급은 reviewed_by_admin_id 포함 가능"""
        data = {
            "id": str(uuid4()),
            "payment_id": str(uuid4()),
            "user_id": str(uuid4()),
            "requested_amount_usd": "50.00",
            "reason": "user_request",
            "status": "rejected",
            "reviewed_by_admin_id": str(uuid4()),
            "reviewed_at": datetime.now().isoformat(),
            "review_notes": "Refund rejected due to policy",
            "created_at": datetime.now().isoformat(),
        }
        schema = RefundRequestResponse(**data)
        assert schema.reviewed_by_admin_id is not None
        assert schema.review_notes is not None


class TestPaginatedPaymentResponse:
    """Test PaginatedPaymentResponse schema."""

    def test_valid_paginated_response(self):
        """유효한 페이지네이션 응답"""
        payment_data = {
            "id": str(uuid4()),
            "user_id": str(uuid4()),
            "amount_usd": "99.99",
            "credit_amount": 1000,
            "status": "completed",
            "payment_method": "credit_card",
            "created_at": datetime.now().isoformat(),
        }
        data = {
            "items": [payment_data],
            "page": 1,
            "limit": 10,
            "total": 1,
            "total_pages": 1,
        }
        schema = PaginatedPaymentResponse(**data)
        assert len(schema.items) == 1
        assert schema.total == 1

    def test_empty_list(self):
        """빈 목록도 유효"""
        data = {
            "items": [],
            "page": 1,
            "limit": 10,
            "total": 0,
            "total_pages": 0,
        }
        schema = PaginatedPaymentResponse(**data)
        assert len(schema.items) == 0

    def test_page_must_be_positive(self):
        """페이지 번호는 양수여야 함"""
        data = {
            "items": [],
            "page": 0,
            "limit": 10,
            "total": 0,
            "total_pages": 0,
        }
        with pytest.raises(ValidationError):
            PaginatedPaymentResponse(**data)

    def test_multiple_payments(self):
        """여러 결제 항목 포함 가능"""
        payment1 = {
            "id": str(uuid4()),
            "user_id": str(uuid4()),
            "amount_usd": "99.99",
            "credit_amount": 1000,
            "status": "completed",
            "payment_method": "credit_card",
            "created_at": datetime.now().isoformat(),
        }
        payment2 = {
            "id": str(uuid4()),
            "user_id": str(uuid4()),
            "amount_usd": "49.99",
            "credit_amount": 500,
            "status": "pending",
            "payment_method": "credit_card",
            "created_at": datetime.now().isoformat(),
        }
        data = {
            "items": [payment1, payment2],
            "page": 1,
            "limit": 10,
            "total": 2,
            "total_pages": 1,
        }
        schema = PaginatedPaymentResponse(**data)
        assert len(schema.items) == 2
