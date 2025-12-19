"""
VEO Server - System Schemas

관리자 액션, API 키, 웹훅, 시스템 설정 관련 스키마
"""

from pydantic import Field
from typing import Optional, Dict, Any, Literal
from uuid import UUID
from datetime import datetime
from .base import BaseSchema, UUIDTimestampedSchema


class AdminActionRead(UUIDTimestampedSchema):
    """Schema for admin action read response"""
    admin_id: UUID
    action_type: str = Field(..., max_length=100)
    target_resource: str = Field(..., max_length=50)
    target_id: str = Field(..., max_length=255)
    reason: Optional[str] = None


class APIKeyCreate(BaseSchema):
    """Schema for API key creation"""
    user_id: UUID
    name: str = Field(..., max_length=100)


class APIKeyRead(UUIDTimestampedSchema):
    """Schema for API key read response"""
    user_id: UUID
    name: str
    is_active: bool
    last_used_at: Optional[datetime] = None


class WebhookEventRead(UUIDTimestampedSchema):
    """Schema for webhook event read response"""
    event_type: str = Field(..., max_length=100)
    payload: Dict[str, Any]
    status: Literal["PENDING", "SENT", "FAILED"]
    retries: int = Field(default=0, ge=0)


class SystemConfigRead(UUIDTimestampedSchema):
    """Schema for system config read response"""
    key: str = Field(..., max_length=100)
    value: Dict[str, Any]
    description: Optional[str] = None


class FeatureFlagRead(UUIDTimestampedSchema):
    """Schema for feature flag read response"""
    name: str = Field(..., max_length=100)
    enabled: bool
    description: Optional[str] = None
