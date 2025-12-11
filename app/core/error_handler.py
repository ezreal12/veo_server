# app/core/error_handler.py
from datetime import datetime, timezone
from uuid import uuid4
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from jose.exceptions import JWTError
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

def setup_error_handlers(app: FastAPI):
    """Register all error handlers"""

    @app.exception_handler(NotFound)
    async def not_found_handler(request: Request, exc: NotFound):
        return create_error_response(
            status_code=404,
            error_code="NOT_FOUND",
            message=str(exc.detail),
            details={"error": str(exc.detail)}
        )

    @app.exception_handler(UserNotFound)
    async def user_not_found_handler(request: Request, exc: UserNotFound):
        return create_error_response(
            status_code=404,
            error_code="USER_NOT_FOUND",
            message=str(exc.detail),
            details={"error": str(exc.detail)}
        )

    @app.exception_handler(UserAlreadyExists)
    async def user_already_exists_handler(request: Request, exc: UserAlreadyExists):
        return create_error_response(
            status_code=409,
            error_code="USER_ALREADY_EXISTS",
            message=str(exc.detail),
            details={"email": exc.extra.get("email", "")}
        )

    @app.exception_handler(DuplicateEmail)
    async def duplicate_email_handler(request: Request, exc: DuplicateEmail):
        return create_error_response(
            status_code=409,
            error_code="USER_ALREADY_EXISTS",
            message=str(exc.detail),
            details={"email": exc.extra.get("email", "")}
        )

    @app.exception_handler(InvalidCredentials)
    async def invalid_credentials_handler(request: Request, exc: InvalidCredentials):
        return create_error_response(
            status_code=401,
            error_code="INVALID_CREDENTIALS",
            message=str(exc.detail),
            details={}
        )

    @app.exception_handler(Unauthorized)
    async def unauthorized_handler(request: Request, exc: Unauthorized):
        return create_error_response(
            status_code=401,
            error_code="UNAUTHORIZED",
            message=str(exc.detail),
            details={}
        )

    @app.exception_handler(InsufficientPermissions)
    async def insufficient_permissions_handler(request: Request, exc: InsufficientPermissions):
        return create_error_response(
            status_code=403,
            error_code="INSUFFICIENT_PERMISSIONS",
            message=str(exc.detail),
            details={}
        )

    @app.exception_handler(TokenExpired)
    async def token_expired_handler(request: Request, exc: TokenExpired):
        return create_error_response(
            status_code=401,
            error_code="TOKEN_EXPIRED",
            message=str(exc.detail),
            details={}
        )

    @app.exception_handler(JWTError)
    async def jwt_error_handler(request: Request, exc: JWTError):
        return create_error_response(
            status_code=401,
            error_code="INVALID_TOKEN",
            message="Invalid or malformed token",
            details={}
        )

    @app.exception_handler(InsufficientCredits)
    async def insufficient_credits_handler(request: Request, exc: InsufficientCredits):
        return create_error_response(
            status_code=409,
            error_code="INSUFFICIENT_CREDIT",
            message=str(exc.detail),
            details={"available": exc.extra.get("available", 0)}
        )

    @app.exception_handler(CreditNotFound)
    async def credit_not_found_handler(request: Request, exc: CreditNotFound):
        return create_error_response(
            status_code=404,
            error_code="CREDIT_NOT_FOUND",
            message=str(exc.detail),
            details={}
        )

    @app.exception_handler(PaymentNotFound)
    async def payment_not_found_handler(request: Request, exc: PaymentNotFound):
        return create_error_response(
            status_code=404,
            error_code="PAYMENT_NOT_FOUND",
            message=str(exc.detail),
            details={"payment_id": exc.extra.get("payment_id", "")}
        )

    @app.exception_handler(VideoNotFound)
    async def video_not_found_handler(request: Request, exc: VideoNotFound):
        return create_error_response(
            status_code=404,
            error_code="VIDEO_NOT_FOUND",
            message=str(exc.detail),
            details={"video_id": exc.extra.get("video_id", "")}
        )

    @app.exception_handler(AdminActionError)
    async def admin_action_error_handler(request: Request, exc: AdminActionError):
        return create_error_response(
            status_code=400,
            error_code="ADMIN_ACTION_ERROR",
            message=str(exc.detail),
            details={}
        )

    @app.exception_handler(PaymentProcessingError)
    async def payment_processing_error_handler(request: Request, exc: PaymentProcessingError):
        return create_error_response(
            status_code=502,
            error_code="PAYMENT_PROCESSING_ERROR",
            message=str(exc.detail),
            details={}
        )

    @app.exception_handler(RefundRequestError)
    async def refund_request_error_handler(request: Request, exc: RefundRequestError):
        return create_error_response(
            status_code=400,
            error_code="REFUND_ERROR",
            message=str(exc.detail),
            details={}
        )

def create_error_response(status_code: int, error_code: str, message: str, details: dict):
    """Create structured error response"""
    return JSONResponse(
        status_code=status_code,
        content={
            "error": {
                "code": error_code,
                "message": message,
                "details": details
            },
            "timestamp": datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z'),
            "request_id": f"req_{uuid4().hex[:12]}"
        }
    )
