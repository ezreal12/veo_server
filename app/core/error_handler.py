# app/core/error_handler.py
from datetime import datetime, timezone
from uuid import uuid4
from fastapi import FastAPI, Request, status, HTTPException
from fastapi.responses import JSONResponse
from jose.exceptions import JWTError
import logging

from app.core.exceptions import (
    AppException,
    NotFound,
    UserNotFound,
    UserAlreadyExists,
    Unauthorized,
    InsufficientPermissions,
    TokenExpired,
    PaymentNotFound,
    VideoNotFound,
    InsufficientCredits,
    CreditNotFound,
    DuplicateEmail,
    InvalidCredentials,
    AdminActionError,
    PaymentProcessingError,
    RefundRequestError,
)

logger = logging.getLogger(__name__)


def create_error_response(
    status_code: int,
    error_code: str,
    message: str,
    details: dict,
    trace_id: str = None
) -> JSONResponse:
    """Create structured error response with tracing.

    Args:
        status_code: HTTP status code
        error_code: Application error code
        message: Human-readable error message
        details: Additional error details
        trace_id: Optional trace ID for logging

    Returns:
        JSONResponse with formatted error
    """
    if not trace_id:
        trace_id = str(uuid4())

    # Log the error with trace ID
    logger.error(
        f"{error_code}: {message}",
        extra={"trace_id": trace_id, "status_code": status_code}
    )

    return JSONResponse(
        status_code=status_code,
        content={
            "error": {
                "code": error_code,
                "message": message,
                "details": details
            },
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "request_id": f"req_{uuid4().hex[:12]}"
        }
    )


def register_exception_handlers(app: FastAPI) -> None:
    """Register all exception handlers to the FastAPI app.

    Args:
        app: FastAPI application instance
    """

    @app.exception_handler(HTTPException)
    async def http_exception_handler(request: Request, exc: HTTPException):
        """Handle HTTPException and return ErrorResponse format."""
        return create_error_response(
            status_code=exc.status_code,
            error_code="HTTP_ERROR",
            message=exc.detail,
            details=None,
        )

    @app.exception_handler(NotFound)
    async def not_found_handler(request: Request, exc: NotFound):
        """Handle NotFound exceptions."""
        return create_error_response(
            status_code=404,
            error_code="NOT_FOUND",
            message=str(exc.detail),
            details={"error": str(exc.detail)}
        )

    @app.exception_handler(UserNotFound)
    async def user_not_found_handler(request: Request, exc: UserNotFound):
        """Handle UserNotFound exceptions."""
        return create_error_response(
            status_code=404,
            error_code="USER_NOT_FOUND",
            message=str(exc.detail),
            details={"error": str(exc.detail)}
        )

    @app.exception_handler(UserAlreadyExists)
    async def user_already_exists_handler(request: Request, exc: UserAlreadyExists):
        """Handle UserAlreadyExists exceptions."""
        return create_error_response(
            status_code=409,
            error_code="USER_ALREADY_EXISTS",
            message=str(exc.detail),
            details={"email": exc.extra.get("email", "")}
        )

    @app.exception_handler(DuplicateEmail)
    async def duplicate_email_handler(request: Request, exc: DuplicateEmail):
        """Handle DuplicateEmail exceptions."""
        return create_error_response(
            status_code=409,
            error_code="USER_ALREADY_EXISTS",
            message=str(exc.detail),
            details={"email": exc.extra.get("email", "")}
        )

    @app.exception_handler(InvalidCredentials)
    async def invalid_credentials_handler(request: Request, exc: InvalidCredentials):
        """Handle InvalidCredentials exceptions."""
        return create_error_response(
            status_code=401,
            error_code="INVALID_CREDENTIALS",
            message=str(exc.detail),
            details={}
        )

    @app.exception_handler(Unauthorized)
    async def unauthorized_handler(request: Request, exc: Unauthorized):
        """Handle Unauthorized exceptions."""
        return create_error_response(
            status_code=401,
            error_code="UNAUTHORIZED",
            message=str(exc.detail),
            details={}
        )

    @app.exception_handler(InsufficientPermissions)
    async def insufficient_permissions_handler(request: Request, exc: InsufficientPermissions):
        """Handle InsufficientPermissions exceptions."""
        return create_error_response(
            status_code=403,
            error_code="INSUFFICIENT_PERMISSIONS",
            message=str(exc.detail),
            details={}
        )

    @app.exception_handler(TokenExpired)
    async def token_expired_handler(request: Request, exc: TokenExpired):
        """Handle TokenExpired exceptions."""
        return create_error_response(
            status_code=401,
            error_code="TOKEN_EXPIRED",
            message=str(exc.detail),
            details={}
        )

    @app.exception_handler(JWTError)
    async def jwt_error_handler(request: Request, exc: JWTError):
        """Handle JWT errors."""
        return create_error_response(
            status_code=401,
            error_code="INVALID_TOKEN",
            message="Invalid or malformed token",
            details={}
        )

    @app.exception_handler(InsufficientCredits)
    async def insufficient_credits_handler(request: Request, exc: InsufficientCredits):
        """Handle InsufficientCredits exceptions."""
        return create_error_response(
            status_code=409,
            error_code="INSUFFICIENT_CREDIT",
            message=str(exc.detail),
            details={"available": exc.extra.get("available", 0)}
        )

    @app.exception_handler(CreditNotFound)
    async def credit_not_found_handler(request: Request, exc: CreditNotFound):
        """Handle CreditNotFound exceptions."""
        return create_error_response(
            status_code=404,
            error_code="CREDIT_NOT_FOUND",
            message=str(exc.detail),
            details={}
        )

    @app.exception_handler(PaymentNotFound)
    async def payment_not_found_handler(request: Request, exc: PaymentNotFound):
        """Handle PaymentNotFound exceptions."""
        return create_error_response(
            status_code=404,
            error_code="PAYMENT_NOT_FOUND",
            message=str(exc.detail),
            details={"payment_id": exc.extra.get("payment_id", "")}
        )

    @app.exception_handler(VideoNotFound)
    async def video_not_found_handler(request: Request, exc: VideoNotFound):
        """Handle VideoNotFound exceptions."""
        return create_error_response(
            status_code=404,
            error_code="VIDEO_NOT_FOUND",
            message=str(exc.detail),
            details={"video_id": exc.extra.get("video_id", "")}
        )

    @app.exception_handler(AdminActionError)
    async def admin_action_error_handler(request: Request, exc: AdminActionError):
        """Handle AdminActionError exceptions."""
        return create_error_response(
            status_code=400,
            error_code="ADMIN_ACTION_ERROR",
            message=str(exc.detail),
            details={}
        )

    @app.exception_handler(PaymentProcessingError)
    async def payment_processing_error_handler(request: Request, exc: PaymentProcessingError):
        """Handle PaymentProcessingError exceptions."""
        return create_error_response(
            status_code=502,
            error_code="PAYMENT_PROCESSING_ERROR",
            message=str(exc.detail),
            details={}
        )

    @app.exception_handler(RefundRequestError)
    async def refund_request_error_handler(request: Request, exc: RefundRequestError):
        """Handle RefundRequestError exceptions."""
        return create_error_response(
            status_code=400,
            error_code="REFUND_ERROR",
            message=str(exc.detail),
            details={}
        )

    @app.exception_handler(Exception)
    async def general_exception_handler(request: Request, exc: Exception):
        """Handle uncaught exceptions."""
        trace_id = str(uuid4())
        logger.exception(
            f"Unhandled exception on {request.url.path}: {str(exc)}",
            extra={"trace_id": trace_id, "path": request.url.path}
        )

        return create_error_response(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            error_code="INTERNAL_ERROR",
            message="Internal server error",
            details={},
            trace_id=trace_id
        )


# Alias for backward compatibility
setup_error_handlers = register_exception_handlers
