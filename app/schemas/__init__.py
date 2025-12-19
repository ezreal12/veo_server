"""
VEO Server - Schemas Module

Pydantic 데이터 검증 및 직렬화 스키마
"""

from .base import (
    BaseSchema,
    TimestampedSchema,
    UUIDSchema,
    UUIDTimestampedSchema,
)
from .user import (
    UserCreate,
    UserRead,
    UserResponse,
    UserUpdate,
    UserProfileCreate,
    UserProfileRead,
    UserProfileUpdate,
    RoleRead,
    UserRoleCreate,
)
from .credit import (
    CreditRead,
    CreditUpdate,
    CreditTransactionCreate,
    CreditTransactionRead,
)
from .video import (
    VideoTemplateCreate,
    VideoTemplateRead,
    VideoTemplateUpdate,
    VideoCreate,
    VideoRead,
    VideoUpdate,
    VideoGenerationRead,
    VideoRenderingRead,
)
from .payment import (
    PaymentMethodCreate,
    PaymentMethodRead,
    PaymentMethodUpdate,
    PaymentCreate,
    PaymentRead,
    PaymentCreateRequest,
    PaymentResponse,
    InvoiceRead,
    SubscriptionCreate,
    SubscriptionRead,
    RefundRequestCreate,
    RefundRequestRead,
    RefundRequestResponse,
    PaginatedPaymentResponse,
)
from .system import (
    AdminActionRead,
    APIKeyCreate,
    APIKeyRead,
    WebhookEventRead,
    SystemConfigRead,
    FeatureFlagRead,
)

__all__ = [
    # Base schemas
    "BaseSchema",
    "TimestampedSchema",
    "UUIDSchema",
    "UUIDTimestampedSchema",
    # User schemas (9)
    "UserCreate",
    "UserRead",
    "UserResponse",
    "UserUpdate",
    "UserProfileCreate",
    "UserProfileRead",
    "UserProfileUpdate",
    "RoleRead",
    "UserRoleCreate",
    # Credit schemas (4)
    "CreditRead",
    "CreditUpdate",
    "CreditTransactionCreate",
    "CreditTransactionRead",
    # Video schemas (8)
    "VideoTemplateCreate",
    "VideoTemplateRead",
    "VideoTemplateUpdate",
    "VideoCreate",
    "VideoRead",
    "VideoUpdate",
    "VideoGenerationRead",
    "VideoRenderingRead",
    # Payment schemas (12)
    "PaymentMethodCreate",
    "PaymentMethodRead",
    "PaymentMethodUpdate",
    "PaymentCreate",
    "PaymentRead",
    "PaymentCreateRequest",
    "PaymentResponse",
    "InvoiceRead",
    "SubscriptionCreate",
    "SubscriptionRead",
    "RefundRequestCreate",
    "RefundRequestRead",
    "RefundRequestResponse",
    "PaginatedPaymentResponse",
    # System schemas (6)
    "AdminActionRead",
    "APIKeyCreate",
    "APIKeyRead",
    "WebhookEventRead",
    "SystemConfigRead",
    "FeatureFlagRead",
]
