"""
Video management API endpoints.
Routes:
  POST /api/v1/videos
  GET /api/v1/videos/{video_id}
  GET /api/v1/videos
  DELETE /api/v1/videos/{video_id}
"""

from fastapi import APIRouter, Depends, Query, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from uuid import UUID

from app.schemas.video import (
    VideoCreateRequest,
    VideoResponse,
    VideosListResponse
)
from app.services.video import VideoService
from app.core.dependencies import get_db, get_current_user
from app.core.exceptions import (
    InsufficientCredit,
    VideoNotFound,
    BadRequest,
    RateLimitExceeded
)

router = APIRouter(prefix="/api/v1/videos", tags=["videos"])


@router.post("", response_model=VideoResponse, status_code=201)
async def create_video(
    req: VideoCreateRequest,
    user_id: UUID = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Create a new video (immediately returns, processes in background)"""
    try:
        service = VideoService(db)
        return await service.create_video(user_id, req)
    except InsufficientCredit as e:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(e)
        )
    except RateLimitExceeded as e:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=str(e)
        )


@router.get("/{video_id}", response_model=VideoResponse)
async def get_video(
    video_id: UUID,
    user_id: UUID = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get video details"""
    try:
        service = VideoService(db)
        return await service.get_video(user_id, video_id)
    except VideoNotFound as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )


@router.get("", response_model=VideosListResponse)
async def list_videos(
    user_id: UUID = Depends(get_current_user),
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db)
):
    """List user's videos with pagination"""
    service = VideoService(db)
    return await service.list_videos(user_id, page, limit)


@router.delete("/{video_id}", response_model=VideoResponse)
async def cancel_video(
    video_id: UUID,
    user_id: UUID = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Cancel a video (only pending/queued status allowed)"""
    try:
        service = VideoService(db)
        return await service.cancel_video(user_id, video_id)
    except VideoNotFound as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except BadRequest as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
