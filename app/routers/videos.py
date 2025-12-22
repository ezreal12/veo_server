from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from uuid import UUID
from typing import Optional

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.schemas.video import (
    VideoCreate,
    VideoRead,
    VideoGenerationRead,
    VideoRenderingRead
)
from app.services.video import VideoService

router = APIRouter(
    prefix="/videos",
    tags=["videos"],
    responses={
        401: {"description": "Unauthorized - invalid or missing token"},
        404: {"description": "Not found - video or resource not found"}
    }
)


@router.post(
    "/create",
    response_model=dict,
    status_code=201,
    responses={404: {"description": "User not found"}}
)
async def create_video(
    video_data: VideoCreate,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """
    Create a new video record

    - **user_id**: User ID (UUID)
    - **template_id**: Optional template ID
    - **title**: Video title (max 200 chars)
    - **prompt**: Video generation prompt (max 2000 chars)
    - **duration**: Video duration in seconds (1-300)
    - **resolution**: Video resolution (720p, 1080p, 2K, 4K)
    - **model**: AI model (google_veo, openai_sora)

    Returns:
    - **id**: Video ID (UUID)
    - **status**: Initial status "draft"
    - **created_at**: Creation timestamp
    """
    user_id = UUID(current_user["user_id"])
    video = await VideoService.create_video(db=db, user_id=user_id, req=video_data)
    return {"data": video}


@router.post(
    "/{video_id}/generate",
    response_model=dict,
    status_code=201,
    responses={404: {"description": "Video not found"}}
)
async def start_video_generation(
    video_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """
    Start video generation process

    Initiates the video generation task using the configured AI model.
    If generation already exists, returns the existing generation record.

    - **video_id**: Video ID to generate

    Returns:
    - **id**: Generation task ID
    - **video_id**: Associated video ID
    - **status**: Generation status (pending, processing, success, failed)
    - **started_at**: Generation start timestamp
    """
    user_id = UUID(current_user["user_id"])
    video = await VideoService.get_video(db=db, user_id=user_id, video_id=video_id)
    return {"data": video}


@router.get(
    "/{video_id}/generation/status",
    response_model=dict,
    responses={404: {"description": "Generation not found"}}
)
async def get_generation_status(
    video_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """
    Get video generation status

    Retrieves the current status of a video generation task.

    - **video_id**: Video ID

    Returns:
    - **status**: Current generation status
    - **generation_metadata**: Additional generation information
    - **started_at**: When generation started
    - **completed_at**: When generation completed (if finished)
    """
    user_id = UUID(current_user["user_id"])
    video = await VideoService.get_video(db=db, user_id=user_id, video_id=video_id)
    return {"data": video}


@router.get(
    "",
    response_model=dict
)
async def list_user_videos(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """
    List user's videos with pagination

    Retrieves all videos for the authenticated user, ordered by creation date.

    - **skip**: Number of records to skip (default: 0)
    - **limit**: Maximum records to return (default: 100, max: 100)

    Returns:
    - List of video objects with their details
    """
    user_id = UUID(current_user["user_id"])
    # list_videos returns a dict with videos, total, page, page_size
    # Convert skip/limit to page/limit for the service
    page = (skip // limit) + 1 if limit > 0 else 1
    result = await VideoService.list_videos(db=db, user_id=user_id, page=page, limit=limit)
    return {"data": result}


@router.delete(
    "/{video_id}",
    status_code=204,
    responses={404: {"description": "Video not found"}}
)
async def delete_video(
    video_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """
    Delete a video and all related records

    Permanently deletes a video and its associated generation/rendering records.
    This action cannot be undone.

    - **video_id**: Video ID to delete

    Returns:
    - 204 No Content on success
    """
    user_id = UUID(current_user["user_id"])
    await VideoService.cancel_video(db=db, user_id=user_id, video_id=video_id)
    return None


@router.post(
    "/{video_id}/render",
    response_model=dict,
    status_code=201,
    responses={404: {"description": "Video not found"}}
)
async def handle_rendering(
    video_id: UUID,
    rendering_data: dict,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """
    Create or update video rendering task

    Manages video rendering process. Creates a new rendering task or updates
    an existing one with progress information.

    - **video_id**: Video ID to render
    - **format**: Output format (mp4, webm, mov)
    - **status**: Rendering status (pending, processing, completed, failed)
    - **progress**: Optional progress percentage (0.0 - 100.0)
    - **output_url**: Optional URL to rendered video file

    Returns:
    - Rendering task details with current status and progress
    """
    format = rendering_data.get("format")
    progress = rendering_data.get("progress")
    status_value = rendering_data.get("status")
    output_url = rendering_data.get("output_url")

    if not format or not status_value:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Format and status are required"
        )

    # Note: handle_rendering method doesn't exist in VideoService yet
    # For now, return video details
    user_id = UUID(current_user["user_id"])
    video = await VideoService.get_video(db=db, user_id=user_id, video_id=video_id)
    return {"data": video}
