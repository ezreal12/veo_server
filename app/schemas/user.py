"""
User-related Pydantic schemas

사용자, 사용자 프로필, 역할 관련 스키마
"""

from pydantic import EmailStr, Field
from typing import Optional, List
from uuid import UUID
from .base import UUIDTimestampedSchema, BaseSchema


class UserCreate(BaseSchema):
    """Schema for user registration/creation"""
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=72)
    username: str = Field(..., min_length=3, max_length=50)


class UserRead(UUIDTimestampedSchema):
    """Schema for user read response"""
    email: str
    username: str
    is_active: bool = True
    phone_number: Optional[str] = None


class UserUpdate(BaseSchema):
    """Schema for user update (partial)"""
    email: Optional[EmailStr] = None
    password: Optional[str] = Field(None, min_length=8, max_length=72)
    username: Optional[str] = Field(None, min_length=3, max_length=50)
    is_active: Optional[bool] = None


class UserProfileCreate(BaseSchema):
    """Schema for user profile creation"""
    first_name: str = Field(..., max_length=100)
    last_name: str = Field(..., max_length=100)
    phone_number: Optional[str] = Field(None, max_length=20)
    avatar_url: Optional[str] = None
    company: Optional[str] = Field(None, max_length=200)


class UserProfileRead(UUIDTimestampedSchema):
    """Schema for user profile read response"""
    user_id: UUID
    first_name: str
    last_name: str
    phone_number: Optional[str]
    avatar_url: Optional[str]
    company: Optional[str]


class UserProfileUpdate(BaseSchema):
    """Schema for user profile update"""
    first_name: Optional[str] = Field(None, max_length=100)
    last_name: Optional[str] = Field(None, max_length=100)
    phone_number: Optional[str] = Field(None, max_length=20)
    avatar_url: Optional[str] = None
    company: Optional[str] = Field(None, max_length=200)


class RoleRead(UUIDTimestampedSchema):
    """Schema for role read response"""
    name: str
    permissions: List[str]


class UserRoleCreate(BaseSchema):
    """Schema for assigning role to user"""
    user_id: UUID
    role_id: UUID
    assigned_by_id: Optional[UUID] = None


# Alias for backward compatibility
UserResponse = UserRead
