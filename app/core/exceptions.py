"""
VEO Server - Custom Exception Classes

프로젝트 전역에서 사용하는 커스텀 예외 클래스 정의
HTTP 상태 코드와 매핑되는 구조화된 예외 처리
"""

from typing import Optional, Any


class VeoException(Exception):
    """
    Base exception class for all Veo Server exceptions.

    모든 커스텀 예외의 기본 클래스
    """
    status_code: int = 500
    detail: str = "Internal Server Error"
    error_code: str = "INTERNAL_ERROR"

    def __init__(
        self,
        detail: Optional[str] = None,
        error_code: Optional[str] = None,
        extra: Optional[dict[str, Any]] = None,
    ):
        self.detail = detail or self.detail
        self.error_code = error_code or self.error_code
        self.extra = extra or {}
        super().__init__(self.detail)


# 4xx Client Errors

class BadRequest(VeoException):
    """400 - Bad Request"""
    status_code = 400
    detail = "Bad Request"
    error_code = "BAD_REQUEST"


class Unauthorized(VeoException):
    """401 - Unauthorized"""
    status_code = 401
    detail = "Unauthorized"
    error_code = "UNAUTHORIZED"


class InvalidCredentials(VeoException):
    """401 - Invalid email or password"""
    status_code = 401
    detail = "Invalid email or password"
    error_code = "INVALID_CREDENTIALS"


class TokenExpired(VeoException):
    """401 - Token expired"""
    status_code = 401
    detail = "Token has expired"
    error_code = "TOKEN_EXPIRED"


class TokenRevoked(VeoException):
    """401 - Token revoked"""
    status_code = 401
    detail = "Token has been revoked"
    error_code = "TOKEN_REVOKED"


class Forbidden(VeoException):
    """403 - Forbidden"""
    status_code = 403
    detail = "Forbidden"
    error_code = "FORBIDDEN"


class InsufficientPermissions(VeoException):
    """403 - Insufficient permissions"""
    status_code = 403
    detail = "Insufficient permissions for this action"
    error_code = "INSUFFICIENT_PERMISSIONS"


class AccountSuspended(VeoException):
    """403 - Account suspended"""
    status_code = 403
    detail = "Account has been suspended"
    error_code = "ACCOUNT_SUSPENDED"


class NotFound(VeoException):
    """404 - Not Found"""
    status_code = 404
    detail = "Resource not found"
    error_code = "NOT_FOUND"


class ResourceNotFoundException(VeoException):
    """404 - Resource not found (generic)"""
    status_code = 404
    detail = "Resource not found"
    error_code = "RESOURCE_NOT_FOUND"


class UserNotFound(VeoException):
    """404 - User not found"""
    status_code = 404
    detail = "User not found"
    error_code = "USER_NOT_FOUND"


class VideoNotFound(VeoException):
    """404 - Video not found"""
    status_code = 404
    detail = "Video not found"
    error_code = "VIDEO_NOT_FOUND"


class PaymentNotFound(VeoException):
    """404 - Payment not found"""
    status_code = 404
    detail = "Payment not found"
    error_code = "PAYMENT_NOT_FOUND"


class CreditNotFound(VeoException):
    """404 - Credit not found"""
    status_code = 404
    detail = "Credit not found"
    error_code = "CREDIT_NOT_FOUND"


class Conflict(VeoException):
    """409 - Conflict"""
    status_code = 409
    detail = "Conflict with existing resource"
    error_code = "CONFLICT"


class DuplicateEmail(VeoException):
    """409 - Email already registered"""
    status_code = 409
    detail = "Email already registered"
    error_code = "DUPLICATE_EMAIL"


class DuplicateUsername(VeoException):
    """409 - Username already taken"""
    status_code = 409
    detail = "Username already taken"
    error_code = "DUPLICATE_USERNAME"


class InsufficientCredit(VeoException):
    """409 - Insufficient credit balance"""
    status_code = 409
    detail = "Insufficient credit balance"
    error_code = "INSUFFICIENT_CREDIT"


class ConcurrentModification(VeoException):
    """409 - Concurrent modification conflict"""
    status_code = 409
    detail = "Resource was modified by another request"
    error_code = "CONCURRENT_MODIFICATION"


class TooManyRequests(VeoException):
    """429 - Too Many Requests"""
    status_code = 429
    detail = "Too many requests"
    error_code = "TOO_MANY_REQUESTS"


class RateLimitExceeded(VeoException):
    """429 - Rate limit exceeded"""
    status_code = 429
    detail = "Rate limit exceeded"
    error_code = "RATE_LIMIT_EXCEEDED"


# 5xx Server Errors

class InternalServerError(VeoException):
    """500 - Internal Server Error"""
    status_code = 500
    detail = "Internal Server Error"
    error_code = "INTERNAL_ERROR"


class DatabaseError(VeoException):
    """500 - Database error"""
    status_code = 500
    detail = "Database error"
    error_code = "DATABASE_ERROR"


class ExternalAPIError(VeoException):
    """502 - External API error"""
    status_code = 502
    detail = "External API error"
    error_code = "EXTERNAL_API_ERROR"


class StripeError(VeoException):
    """502 - Stripe API error"""
    status_code = 502
    detail = "Payment processing error"
    error_code = "STRIPE_ERROR"


class VeoAPIError(VeoException):
    """502 - Google Veo API error"""
    status_code = 502
    detail = "Video generation service error"
    error_code = "VEO_API_ERROR"


class SoraAPIError(VeoException):
    """502 - OpenAI Sora API error"""
    status_code = 502
    detail = "Video generation service error"
    error_code = "SORA_API_ERROR"


class ServiceUnavailable(VeoException):
    """503 - Service Unavailable"""
    status_code = 503
    detail = "Service unavailable"
    error_code = "SERVICE_UNAVAILABLE"


class RedisConnectionError(VeoException):
    """503 - Redis connection error"""
    status_code = 503
    detail = "Cache service unavailable"
    error_code = "REDIS_ERROR"


# Business Logic Exceptions

class CreditTransactionError(VeoException):
    """Credit transaction error"""
    status_code = 400
    detail = "Credit transaction failed"
    error_code = "CREDIT_TRANSACTION_ERROR"


class RefundRequestError(VeoException):
    """Refund request error"""
    status_code = 400
    detail = "Refund request failed"
    error_code = "REFUND_ERROR"


class VideoGenerationError(VeoException):
    """Video generation error"""
    status_code = 502
    detail = "Video generation failed"
    error_code = "VIDEO_GENERATION_ERROR"


class PaymentProcessingError(VeoException):
    """Payment processing error"""
    status_code = 502
    detail = "Payment processing failed"
    error_code = "PAYMENT_PROCESSING_ERROR"


class AdminActionError(VeoException):
    """Admin action error"""
    status_code = 400
    detail = "Admin action failed"
    error_code = "ADMIN_ACTION_ERROR"


# Aliases for compatibility with Phase 10 plan
AppException = VeoException
UserAlreadyExists = DuplicateEmail
InsufficientCredits = InsufficientCredit
