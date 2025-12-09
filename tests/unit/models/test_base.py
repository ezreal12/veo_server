"""Unit tests for base model and enum types.

Tests:
- BaseModel has UUID id field
- BaseModel has timestamp fields
- All Enum values match specification
"""
import pytest
from datetime import datetime
from uuid import UUID

from app.models import (
    BaseModel,
    UserRole,
    UserStatus,
    VideoModel,
    VideoResolution,
    VideoJobStatus,
    PaymentStatus,
    CreditTransactionType,
    AuditAction,
    RefundRequestReason,
    RefundRequestStatus,
    SystemEventSeverity,
)


def test_base_model_has_id():
    """BaseModel should have a UUID id field."""
    # Note: BaseModel is abstract, so we can't instantiate it directly
    # We verify it has the id column definition
    assert hasattr(BaseModel, 'id')
    assert BaseModel.id is not None


def test_base_model_has_timestamps():
    """BaseModel should have created_at and updated_at timestamp fields."""
    assert hasattr(BaseModel, 'created_at')
    assert hasattr(BaseModel, 'updated_at')
    assert BaseModel.created_at is not None
    assert BaseModel.updated_at is not None


# ============================================================================
# Enum Value Tests
# ============================================================================

def test_user_role_enum_values():
    """UserRole enum should have correct values."""
    assert UserRole.USER.value == "user"
    assert UserRole.PREMIUM.value == "premium"
    assert UserRole.ADMIN.value == "admin"
    assert len(UserRole.__members__) == 3


def test_user_status_enum_values():
    """UserStatus enum should have correct values."""
    assert UserStatus.ACTIVE.value == "active"
    assert UserStatus.INACTIVE.value == "inactive"
    assert UserStatus.SUSPENDED.value == "suspended"
    assert UserStatus.DELETED.value == "deleted"
    assert len(UserStatus.__members__) == 4


def test_video_model_enum_values():
    """VideoModel enum should have correct values."""
    assert VideoModel.VEO_2.value == "veo-2"
    assert VideoModel.VEO_1.value == "veo-1"
    assert VideoModel.SORA.value == "sora"
    assert len(VideoModel.__members__) == 3


def test_video_resolution_enum_values():
    """VideoResolution enum should have correct values."""
    assert VideoResolution.P720.value == "720p"
    assert VideoResolution.P1080.value == "1080p"
    assert VideoResolution.P4K.value == "4k"
    assert len(VideoResolution.__members__) == 3


def test_video_job_status_enum_values():
    """VideoJobStatus enum should have correct values."""
    assert VideoJobStatus.PENDING.value == "pending"
    assert VideoJobStatus.QUEUED.value == "queued"
    assert VideoJobStatus.PROCESSING.value == "processing"
    assert VideoJobStatus.COMPLETED.value == "completed"
    assert VideoJobStatus.FAILED.value == "failed"
    assert VideoJobStatus.CANCELED.value == "canceled"
    assert VideoJobStatus.RESERVED.value == "reserved"
    assert len(VideoJobStatus.__members__) == 7


def test_payment_status_enum_values():
    """PaymentStatus enum should have correct values."""
    assert PaymentStatus.PENDING.value == "pending"
    assert PaymentStatus.COMPLETED.value == "completed"
    assert PaymentStatus.FAILED.value == "failed"
    assert PaymentStatus.REFUNDED.value == "refunded"
    assert PaymentStatus.CANCELED.value == "canceled"
    assert len(PaymentStatus.__members__) == 5


def test_credit_transaction_type_enum_values():
    """CreditTransactionType enum should have correct values."""
    assert CreditTransactionType.CHARGE.value == "charge"
    assert CreditTransactionType.DEDUCT.value == "deduct"
    assert CreditTransactionType.REFUND.value == "refund"
    assert CreditTransactionType.BONUS.value == "bonus"
    assert CreditTransactionType.ADMIN_ADJUST.value == "admin_adjust"
    assert CreditTransactionType.RESERVE.value == "reserve"
    assert CreditTransactionType.CONFIRM.value == "confirm"
    assert CreditTransactionType.RELEASE.value == "release"
    assert len(CreditTransactionType.__members__) == 8


def test_audit_action_enum_values():
    """AuditAction enum should have correct values."""
    assert AuditAction.LOGIN.value == "login"
    assert AuditAction.LOGOUT.value == "logout"
    assert AuditAction.CREDIT_DEDUCT.value == "credit_deduct"
    assert AuditAction.PAYMENT.value == "payment"
    assert AuditAction.ADMIN_ACTION.value == "admin_action"
    assert AuditAction.VIDEO_CREATE.value == "video_create"
    assert AuditAction.VIDEO_CANCEL.value == "video_cancel"
    assert len(AuditAction.__members__) == 7


def test_refund_request_reason_enum_values():
    """RefundRequestReason enum should have correct values."""
    assert RefundRequestReason.TECHNICAL_ISSUE.value == "technical_issue"
    assert RefundRequestReason.USER_REQUEST.value == "user_request"
    assert RefundRequestReason.OTHER.value == "other"
    assert len(RefundRequestReason.__members__) == 3


def test_refund_request_status_enum_values():
    """RefundRequestStatus enum should have correct values."""
    assert RefundRequestStatus.PENDING.value == "pending"
    assert RefundRequestStatus.APPROVED.value == "approved"
    assert RefundRequestStatus.REJECTED.value == "rejected"
    assert RefundRequestStatus.COMPLETED.value == "completed"
    assert RefundRequestStatus.FAILED.value == "failed"
    assert len(RefundRequestStatus.__members__) == 5


def test_system_event_severity_enum_values():
    """SystemEventSeverity enum should have correct values."""
    assert SystemEventSeverity.INFO.value == "info"
    assert SystemEventSeverity.WARNING.value == "warning"
    assert SystemEventSeverity.ERROR.value == "error"
    assert SystemEventSeverity.CRITICAL.value == "critical"
    assert len(SystemEventSeverity.__members__) == 4
