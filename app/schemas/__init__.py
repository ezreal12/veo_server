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
    UserUpdate,
    UserProfileCreate,
    UserProfileRead,
    UserProfileUpdate,
    RoleRead,
    UserRoleCreate,
)

__all__ = [
    # Base schemas
    "BaseSchema",
    "TimestampedSchema",
    "UUIDSchema",
    "UUIDTimestampedSchema",
    # User schemas (8)
    "UserCreate",
    "UserRead",
    "UserUpdate",
    "UserProfileCreate",
    "UserProfileRead",
    "UserProfileUpdate",
    "RoleRead",
    "UserRoleCreate",
]
