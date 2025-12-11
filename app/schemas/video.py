"""Video schemas for API requests and responses.

This module provides:
- VideoCreateRequest: Video creation request
- VideoResponse: Basic video information response
- VideoListResponse: Simplified list response
- VideosListResponse: Paginated list response
- VideoJobResponse: Video job tracking response
- VideoDownloadResponse: Download tracking response
- VideoFilterRequest: Filter/search request
"""

from datetime import datetime
from typing import List, Optional
from uuid import UUID

from pydantic import BaseModel, Field

from app.models.base import (
    VideoModel,
    VideoResolution,
    VideoStatus,
    VideoJobStatus,
    VideoDownloadStatus,
)


class VideoCreateRequest(BaseModel):
    """Video creation request schema.

    Used when a user requests to generate a new video.
    """

    title: str = Field(..., min_length=1, max_length=255)
    prompt: str = Field(..., min_length=1, max_length=2048)
    model: VideoModel
    resolution: VideoResolution
    credit_cost: Optional[int] = Field(default=None, ge=0)

    class Config:
        json_schema_extra = {
            "example": {
                "title": "Beautiful Sunset",
                "prompt": "A beautiful sunset over the ocean with gentle waves",
                "model": "veo-2",
                "resolution": "720p",
                "credit_cost": 1000,
            }
        }


class VideoResponse(BaseModel):
    """Video response schema.

    Returns complete video information including status and metadata.
    """

    id: UUID
    user_id: UUID
    title: str
    prompt: str
    model: VideoModel
    resolution: VideoResolution
    status: VideoStatus
    s3_key: Optional[str] = None
    credit_cost: int
    created_at: datetime

    class Config:
        from_attributes = True
        json_schema_extra = {
            "example": {
                "id": "550e8400-e29b-41d4-a716-446655440000",
                "user_id": "550e8400-e29b-41d4-a716-446655440001",
                "title": "Beautiful Sunset",
                "prompt": "A beautiful sunset over the ocean",
                "model": "veo-2",
                "resolution": "720p",
                "status": "completed",
                "s3_key": "videos/550e8400-e29b-41d4-a716-446655440000.mp4",
                "credit_cost": 1000,
                "created_at": "2025-12-10T10:00:00Z",
            }
        }


class VideoListResponse(BaseModel):
    """Video list response schema.

    Simplified response for list/search operations.
    """

    id: UUID
    title: str
    status: VideoStatus
    created_at: datetime
    download_count: int

    class Config:
        from_attributes = True
        json_schema_extra = {
            "example": {
                "id": "550e8400-e29b-41d4-a716-446655440000",
                "title": "Beautiful Sunset",
                "status": "completed",
                "created_at": "2025-12-10T10:00:00Z",
                "download_count": 5,
            }
        }


class VideosListResponse(BaseModel):
    """Paginated video list response schema.

    Returns video list with pagination metadata.
    """

    videos: List[VideoResponse] = Field(default_factory=list, description="List of videos")
    total: int = Field(..., ge=0, description="Total number of videos")
    page: int = Field(..., gt=0, description="Current page number")
    page_size: int = Field(..., gt=0, description="Page size")

    class Config:
        json_schema_extra = {
            "example": {
                "videos": [
                    {
                        "id": "550e8400-e29b-41d4-a716-446655440000",
                        "user_id": "660e8400-e29b-41d4-a716-446655440001",
                        "title": "Beautiful Sunset",
                        "prompt": "A beautiful sunset over the ocean",
                        "model": "veo-2",
                        "resolution": "720p",
                        "status": "completed",
                        "s3_key": "videos/550e8400.mp4",
                        "credit_cost": 1000,
                        "created_at": "2025-12-10T10:00:00Z",
                    }
                ],
                "total": 10,
                "page": 1,
                "page_size": 10,
            }
        }


class VideoJobResponse(BaseModel):
    """Video job tracking response schema.

    Returns information about video generation job status and progress.
    """

    id: UUID
    video_id: UUID
    veo_api_request_id: str
    job_status: VideoJobStatus
    progress_percentage: int = Field(..., ge=0, le=100)
    retry_count: int = Field(..., ge=0)

    class Config:
        from_attributes = True
        json_schema_extra = {
            "example": {
                "id": "550e8400-e29b-41d4-a716-446655440000",
                "video_id": "550e8400-e29b-41d4-a716-446655440001",
                "veo_api_request_id": "req_12345",
                "job_status": "processing",
                "progress_percentage": 75,
                "retry_count": 0,
            }
        }


class VideoDownloadResponse(BaseModel):
    """Video download tracking response schema.

    Returns information about video download status and statistics.
    """

    id: UUID
    video_id: UUID
    user_id: UUID
    status: VideoDownloadStatus
    bytes_downloaded: int = Field(..., ge=0)

    class Config:
        from_attributes = True
        json_schema_extra = {
            "example": {
                "id": "550e8400-e29b-41d4-a716-446655440000",
                "video_id": "550e8400-e29b-41d4-a716-446655440001",
                "user_id": "550e8400-e29b-41d4-a716-446655440002",
                "status": "completed",
                "bytes_downloaded": 5242880,
            }
        }


class VideoFilterRequest(BaseModel):
    """Video filter/search request schema.

    Used for filtering and pagination in video list operations.
    """

    model: Optional[VideoModel] = None
    resolution: Optional[VideoResolution] = None
    status: Optional[VideoStatus] = None
    page: int = Field(..., gt=0)
    limit: int = Field(..., ge=1, le=100)

    class Config:
        json_schema_extra = {
            "example": {
                "model": "veo-2",
                "resolution": "1080p",
                "status": "completed",
                "page": 1,
                "limit": 50,
            }
        }
