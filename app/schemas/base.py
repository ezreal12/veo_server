"""
VEO Server - Base Schemas

Pydantic 기본 스키마 클래스
"""

from pydantic import BaseModel, ConfigDict
from datetime import datetime
from typing import Optional
from uuid import UUID


class BaseSchema(BaseModel):
    """Base schema with common configuration"""

    model_config = ConfigDict(
        from_attributes=True,  # SQLAlchemy model 호환성
        use_enum_values=True,  # Enum을 자동으로 값으로 변환
        json_schema_extra={"example": {}}
    )


class TimestampedSchema(BaseSchema):
    """Schema with created_at, updated_at timestamps"""
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


class UUIDSchema(BaseSchema):
    """Schema with UUID ID"""
    id: Optional[UUID] = None


class UUIDTimestampedSchema(UUIDSchema, TimestampedSchema):
    """Schema with UUID ID and timestamps"""
    pass
