"""
VEO Server - Video Schemas

Video template, video generation, and rendering validation schemas.
"""

from pydantic import Field
from typing import Optional, Literal, Dict, Any, List
from uuid import UUID
from datetime import datetime
from .base import UUIDTimestampedSchema, BaseSchema


class VideoTemplateCreate(BaseSchema):
    """Schema for video template creation.

    Used in POST /video-templates requests.
    """
    name: str = Field(..., max_length=200)
    description: Optional[str] = None
    thumbnail_url: Optional[str] = None
    is_public: bool = True


class VideoTemplateRead(UUIDTimestampedSchema):
    """Schema for video template read response.

    Used in GET /video-templates/{id} responses.
    """
    name: str
    description: Optional[str]
    thumbnail_url: Optional[str]
    is_public: bool


class VideoTemplateUpdate(BaseSchema):
    """Schema for video template update.

    Used in PATCH /video-templates/{id} requests.
    All fields are optional for partial updates.
    """
    name: Optional[str] = Field(None, max_length=200)
    description: Optional[str] = None
    thumbnail_url: Optional[str] = None
    is_public: Optional[bool] = None


class VideoCreate(BaseSchema):
    """Schema for video creation.

    Used in POST /videos requests.
    """
    user_id: Optional[UUID] = None  # Optional - will be set from auth token
    template_id: Optional[UUID] = None
    title: str = Field(..., max_length=200)
    prompt: str = Field(..., max_length=2000)
    duration: int = Field(..., ge=1, le=300)
    resolution: Literal["720p", "1080p", "2K", "4K"]
    model: Literal["google_veo", "openai_sora"]
    credit_cost: int = Field(..., gt=0, description="Credit cost for video generation")


class VideoRead(UUIDTimestampedSchema):
    """Schema for video read response.

    Used in GET /videos/{id} responses.
    """
    user_id: UUID
    template_id: Optional[UUID] = None
    title: str
    prompt: str
    duration: int
    resolution: str
    model: str
    status: Literal["draft", "queued", "processing", "completed", "failed"]
    video_metadata: Optional[Dict[str, Any]] = None


class VideoUpdate(BaseSchema):
    """Schema for video update.

    Used in PATCH /videos/{id} requests.
    All fields are optional for partial updates.
    """
    title: Optional[str] = Field(None, max_length=200)
    prompt: Optional[str] = Field(None, max_length=2000)
    status: Optional[Literal["draft", "queued", "processing", "completed", "failed"]] = None


class VideoGenerationRead(UUIDTimestampedSchema):
    """Schema for video generation read response.

    Used in GET /video-generations/{id} responses.
    """
    video_id: UUID
    status: Literal["pending", "processing", "success", "failed"]
    generation_metadata: Optional[Dict[str, Any]] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None


class VideoRenderingRead(UUIDTimestampedSchema):
    """Schema for video rendering read response.

    Used in GET /video-renderings/{id} responses.
    """
    video_id: UUID
    format: Literal["mp4", "webm", "mov"]
    status: Literal["pending", "processing", "completed", "failed"]
    progress: int = Field(..., ge=0, le=100)
    output_url: Optional[str] = None


# Aliases for backward compatibility
VideoResponse = VideoRead
VideosListResponse = List[VideoRead]
VideoCreateRequest = VideoCreate
