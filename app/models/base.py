"""Base model class and enum types for VEO Server.

This module provides:
- Base: SQLAlchemy declarative base
- BaseModel: Abstract base class with UUID id and timestamps
- All enum types used across models
"""
from enum import Enum
from uuid import UUID, uuid4

from sqlalchemy import Column, DateTime, func, TypeDecorator, CHAR, UUID as SQLA_UUID
from sqlalchemy.dialects.postgresql import UUID as PG_UUID

# UUID imported from base.GUID
from sqlalchemy.orm import declarative_base

# SQLAlchemy declarative base
Base = declarative_base()


class GUID(TypeDecorator):
    """Platform-independent GUID type.

    Uses PostgreSQL's UUID type, otherwise uses CHAR(36) for SQLite compatibility.
    """

    impl = CHAR
    cache_ok = True

    def load_dialect_impl(self, dialect):
        if dialect.name == "postgresql":
            return dialect.type_descriptor(PG_UUID())
        else:
            return dialect.type_descriptor(CHAR(36))

    def process_bind_param(self, value, dialect):
        if value is None:
            return value
        elif dialect.name == "postgresql":
            return str(value) if not isinstance(value, UUID) else value
        else:
            return str(value) if not isinstance(value, str) else value

    def process_result_value(self, value, dialect):
        if value is None:
            return value
        else:
            if not isinstance(value, UUID):
                value = UUID(value)
            return value


class BaseModel(Base):
    """Abstract base model that all models inherit from.

    Provides:
    - UUID primary key (id)
    - Automatic timestamps (created_at, updated_at)
    - UTC timezone support
    """

    __abstract__ = True

    id = Column(GUID, primary_key=True, default=uuid4)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )


# ============================================================================
# Enum Types
# ============================================================================


class UserRole(str, Enum):
    """User role enumeration."""

    USER = "user"
    PREMIUM = "premium"
    ADMIN = "admin"


class UserStatus(str, Enum):
    """User account status enumeration."""

    ACTIVE = "active"
    INACTIVE = "inactive"
    SUSPENDED = "suspended"
    DELETED = "deleted"


class VideoModel(str, Enum):
    """Video generation model enumeration."""

    VEO_2 = "veo-2"
    VEO_1 = "veo-1"
    SORA = "sora"


class VideoResolution(str, Enum):
    """Video resolution enumeration."""

    P720 = "720p"
    P1080 = "1080p"
    P4K = "4k"


class VideoJobStatus(str, Enum):
    """Video job status enumeration."""

    PENDING = "pending"
    QUEUED = "queued"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELED = "canceled"
    RESERVED = "reserved"


class VideoStatus(str, Enum):
    """Video status enumeration."""

    PENDING = "pending"
    QUEUED = "queued"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class VideoDownloadStatus(str, Enum):
    """Video download status enumeration."""

    REQUESTED = "requested"
    DOWNLOADING = "downloading"
    COMPLETED = "completed"
    FAILED = "failed"


class PaymentStatus(str, Enum):
    """Payment status enumeration."""

    PENDING = "pending"
    COMPLETED = "completed"
    FAILED = "failed"
    REFUNDED = "refunded"
    CANCELED = "canceled"


class CreditTransactionType(str, Enum):
    """Credit transaction type enumeration."""

    CHARGE = "charge"
    DEDUCT = "deduct"
    REFUND = "refund"
    BONUS = "bonus"
    ADMIN_ADJUST = "admin_adjust"
    RESERVE = "reserve"
    CONFIRM = "confirm"
    RELEASE = "release"


class AuditAction(str, Enum):
    """Audit log action enumeration."""

    LOGIN = "login"
    LOGOUT = "logout"
    CREDIT_DEDUCT = "credit_deduct"
    PAYMENT = "payment"
    ADMIN_ACTION = "admin_action"
    VIDEO_CREATE = "video_create"
    VIDEO_CANCEL = "video_cancel"


class RefundRequestReason(str, Enum):
    """Refund request reason enumeration."""

    TECHNICAL_ISSUE = "technical_issue"
    USER_REQUEST = "user_request"
    OTHER = "other"


class RefundRequestStatus(str, Enum):
    """Refund request status enumeration."""

    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    COMPLETED = "completed"
    FAILED = "failed"


class SystemEventSeverity(str, Enum):
    """System event severity enumeration."""

    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


class WebhookEventStatus(str, Enum):
    """Webhook event processing status enumeration."""

    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
