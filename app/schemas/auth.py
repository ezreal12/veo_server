"""Authentication schemas"""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, EmailStr, Field, field_validator
from uuid import UUID


class UserSignupRequest(BaseModel):
    """사용자 회원가입 요청"""
    email: EmailStr
    username: str = Field(..., min_length=3, max_length=32)
    password: str = Field(..., min_length=8, max_length=128)
    first_name: Optional[str] = Field(None, max_length=128)
    last_name: Optional[str] = Field(None, max_length=128)

    class Config:
        json_schema_extra = {
            "example": {
                "email": "user@example.com",
                "username": "johndoe",
                "password": "SecurePass123!",
                "first_name": "John",
                "last_name": "Doe"
            }
        }


class UserLoginRequest(BaseModel):
    """사용자 로그인 요청"""
    email: EmailStr
    password: str = Field(..., min_length=1)

    class Config:
        json_schema_extra = {
            "example": {
                "email": "user@example.com",
                "password": "SecurePass123!"
            }
        }


class UserResponse(BaseModel):
    """사용자 응답 (민감 정보 제외)"""
    id: UUID
    email: EmailStr
    username: str
    role: str
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    is_email_verified: bool
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True
        json_schema_extra = {
            "example": {
                "id": "550e8400-e29b-41d4-a716-446655440000",
                "email": "user@example.com",
                "username": "johndoe",
                "role": "user",
                "first_name": "John",
                "last_name": "Doe",
                "is_email_verified": True,
                "created_at": "2024-01-01T00:00:00Z",
                "updated_at": "2024-01-01T00:00:00Z"
            }
        }


class TokenResponse(BaseModel):
    """토큰 응답"""
    access_token: str
    token_type: str = Field(default="bearer")
    expires_in: int = Field(..., gt=0)
    user_id: UUID

    @field_validator('token_type')
    @classmethod
    def validate_token_type(cls, v: str) -> str:
        if v != "bearer":
            raise ValueError("token_type must be 'bearer'")
        return v

    class Config:
        json_schema_extra = {
            "example": {
                "access_token": "eyJhbGciOiJIUzI1NiIs...",
                "token_type": "bearer",
                "expires_in": 3600,
                "user_id": "550e8400-e29b-41d4-a716-446655440000"
            }
        }
