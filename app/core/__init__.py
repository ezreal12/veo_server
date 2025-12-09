"""
VEO Server - Core Module

핵심 인프라 모듈 (설정, 보안, 데이터베이스, 로깅, 예외처리)
"""

from app.core.config import settings
from app.core.database import Base, get_db, init_db, drop_db, close_db
from app.core.security import (
    hash_password,
    verify_password,
    create_access_token,
    create_refresh_token,
    verify_token,
    decode_token,
    is_token_expired,
)
from app.core.logging import setup_logging, get_logger
from app.core.dependencies import (
    get_current_user,
    get_current_admin,
    get_optional_user,
    verify_user_owns_resource,
)
from app.core.exceptions import (
    VeoException,
    Unauthorized,
    InvalidCredentials,
    TokenExpired,
    Forbidden,
    NotFound,
    InsufficientCredit,
)

__all__ = [
    "settings",
    "Base",
    "get_db",
    "init_db",
    "drop_db",
    "close_db",
    "hash_password",
    "verify_password",
    "create_access_token",
    "create_refresh_token",
    "verify_token",
    "decode_token",
    "is_token_expired",
    "setup_logging",
    "get_logger",
    "get_current_user",
    "get_current_admin",
    "get_optional_user",
    "verify_user_owns_resource",
    "VeoException",
    "Unauthorized",
    "InvalidCredentials",
    "TokenExpired",
    "Forbidden",
    "NotFound",
    "InsufficientCredit",
]
