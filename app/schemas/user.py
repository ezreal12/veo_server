"""
User Schemas

사용자 관련 Pydantic 스키마
"""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict, Field
from uuid import UUID


class UserResponse(BaseModel):
    """
    사용자 기본 응답 스키마

    API에서 사용자 정보를 반환할 때 사용
    """

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "id": "550e8400-e29b-41d4-a716-446655440000",
                "email": "user@example.com",
                "username": "johndoe",
                "role": "user",
                "is_email_verified": True,
                "created_at": "2025-12-10T10:30:00Z",
            }
        },
    )

    id: UUID
    email: str
    username: str
    role: str
    is_email_verified: bool
    created_at: datetime


class UserUpdateRequest(BaseModel):
    """
    사용자 업데이트 요청 스키마

    사용자 프로필 수정 시 사용
    모든 필드는 선택사항 (부분 업데이트 지원)
    """

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "first_name": "John",
                "last_name": "Doe",
                "avatar_url": "https://example.com/avatar.jpg",
            }
        }
    )

    first_name: Optional[str] = Field(None, max_length=128)
    last_name: Optional[str] = Field(None, max_length=128)
    avatar_url: Optional[str] = Field(None, max_length=512)


class UserProfileResponse(BaseModel):
    """
    사용자 프로필 응답 스키마

    상세 프로필 정보 (크레딧 포함)
    """

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "id": "550e8400-e29b-41d4-a716-446655440000",
                "email": "user@example.com",
                "username": "johndoe",
                "first_name": "John",
                "last_name": "Doe",
                "avatar_url": "https://example.com/avatar.jpg",
                "current_credits": 1000,
                "role": "user",
                "created_at": "2025-12-10T10:30:00Z",
            }
        },
    )

    id: UUID
    email: str
    username: str
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    avatar_url: Optional[str] = None
    current_credits: int
    role: str
    created_at: datetime


class UserListResponse(BaseModel):
    """
    사용자 목록 응답 스키마

    사용자 목록 조회 시 사용 (간단한 정보만 포함)
    """

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "id": "550e8400-e29b-41d4-a716-446655440000",
                "email": "user@example.com",
                "username": "johndoe",
                "role": "user",
                "created_at": "2025-12-10T10:30:00Z",
            }
        },
    )

    id: UUID
    email: str
    username: str
    role: str
    created_at: datetime
