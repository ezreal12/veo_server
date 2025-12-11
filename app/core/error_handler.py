"""
VEO Server - Global Exception Handler

FastAPI 글로벌 예외 핸들러
"""

import logging
from datetime import datetime
from uuid import uuid4

from fastapi import FastAPI, Request, status, HTTPException
from fastapi.responses import JSONResponse
from pydantic import ValidationError

from app.core.exceptions import VeoException


logger = logging.getLogger(__name__)


def register_exception_handlers(app: FastAPI) -> None:
    """
    Register all exception handlers to the FastAPI app.

    Args:
        app: FastAPI application instance
    """

    @app.exception_handler(HTTPException)
    async def http_exception_handler(request: Request, exc: HTTPException):
        """Handle HTTPException and return ErrorResponse format."""
        from datetime import timezone

        return JSONResponse(
            status_code=exc.status_code,
            content={
                "status_code": exc.status_code,
                "message": exc.detail,
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "details": None,
            },
        )

    @app.exception_handler(VeoException)
    async def veo_exception_handler(request: Request, exc: VeoException):
        """Handle VeoException and return formatted error response."""
        trace_id = str(uuid4())
        logger.error(
            f"VeoException: {exc.error_code} - {exc.detail}",
            extra={"trace_id": trace_id, "path": request.url.path},
        )

        return JSONResponse(
            status_code=exc.status_code,
            content={
                "status": "error",
                "error": {
                    "code": exc.error_code,
                    "message": exc.detail,
                    "details": exc.extra,
                },
                "meta": {
                    "timestamp": datetime.utcnow().isoformat(),
                    "trace_id": trace_id,
                },
            },
        )

    @app.exception_handler(ValidationError)
    async def validation_exception_handler(request: Request, exc: ValidationError):
        """Handle Pydantic ValidationError."""
        trace_id = str(uuid4())
        logger.warning(
            f"Validation error on {request.url.path}",
            extra={"trace_id": trace_id, "errors": exc.errors()},
        )

        errors = []
        for error in exc.errors():
            errors.append(
                {
                    "field": ".".join(str(x) for x in error["loc"]),
                    "message": error["msg"],
                    "type": error["type"],
                }
            )

        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={
                "status": "error",
                "error": {
                    "code": "VALIDATION_ERROR",
                    "message": "Request validation failed",
                    "details": {"errors": errors},
                },
                "meta": {
                    "timestamp": datetime.utcnow().isoformat(),
                    "trace_id": trace_id,
                },
            },
        )

    @app.exception_handler(Exception)
    async def general_exception_handler(request: Request, exc: Exception):
        """Handle uncaught exceptions."""
        trace_id = str(uuid4())
        logger.exception(
            f"Unhandled exception on {request.url.path}: {str(exc)}",
            extra={"trace_id": trace_id},
        )

        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={
                "status": "error",
                "error": {
                    "code": "INTERNAL_ERROR",
                    "message": "Internal server error",
                    "details": {},
                },
                "meta": {
                    "timestamp": datetime.utcnow().isoformat(),
                    "trace_id": trace_id,
                },
            },
        )


# Alias for backward compatibility
setup_error_handlers = register_exception_handlers
