"""
VEO Server - Schemas Module

Pydantic 데이터 검증 및 직렬화 스키마
"""

from .auth import UserSignupRequest, UserLoginRequest, TokenResponse
from .user import (
    UserResponse,
    UserUpdateRequest,
    UserProfileResponse,
    UserListResponse
)
from .credit import (
    CreditResponse,
    CreditTransactionResponse,
    CreditPurchaseRequest,
    CreditHistoryResponse
)
from .payment import (
    PaymentCreateRequest,
    PaymentResponse,
    RefundRequestCreate,
    RefundRequestResponse,
    PaginatedPaymentResponse,
)
from .video import (
    VideoCreateRequest,
    VideoResponse,
    VideoListResponse,
    VideoJobResponse,
    VideoDownloadResponse,
    VideoFilterRequest,
)
from .admin import (
    AdminDashboardResponse,
    AdminUserListResponse,
    AdminVideoListResponse,
    AdminPaymentListResponse,
    AdminSystemStatsResponse,
    AdminAuditLogResponse,
)
from .common import (
    PaginatedResponse,
    ErrorResponse,
)

__all__ = [
    # Auth
    "UserSignupRequest",
    "UserLoginRequest",
    "TokenResponse",
    # User
    "UserResponse",
    "UserUpdateRequest",
    "UserProfileResponse",
    "UserListResponse",
    # Credit
    "CreditResponse",
    "CreditTransactionResponse",
    "CreditPurchaseRequest",
    "CreditHistoryResponse",
    # Payment
    "PaymentCreateRequest",
    "PaymentResponse",
    "RefundRequestCreate",
    "RefundRequestResponse",
    "PaginatedPaymentResponse",
    # Video
    "VideoCreateRequest",
    "VideoResponse",
    "VideoListResponse",
    "VideoJobResponse",
    "VideoDownloadResponse",
    "VideoFilterRequest",
    # Admin
    "AdminDashboardResponse",
    "AdminUserListResponse",
    "AdminVideoListResponse",
    "AdminPaymentListResponse",
    "AdminSystemStatsResponse",
    "AdminAuditLogResponse",
    # Common
    "PaginatedResponse",
    "ErrorResponse",
]
