"""
VEO Server - Video Service

비디오 생성, 관리, 렌더링 등 비디오 관련 비즈니스 로직
"""

from typing import List, Optional
from uuid import UUID
from datetime import datetime
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.video import (
    Video,
    VideoGeneration,
    VideoRendering,
    VideoStatus,
    VideoGenerationStatus,
    VideoRenderingStatus
)
from app.models.user import User
from app.schemas.video import (
    VideoCreate,
    VideoRead,
    VideoGenerationRead,
    VideoRenderingRead
)
from app.core.exceptions import NotFound, UserNotFound, VideoNotFound


class VideoService:
    """Video management service"""

    @staticmethod
    async def create_video(
        db: AsyncSession,
        video_data: VideoCreate
    ) -> VideoRead:
        """
        Create a new video record

        Args:
            db: Database session
            video_data: Video creation data

        Returns:
            VideoRead: Created video information

        Raises:
            UserNotFound: If user not found

        Note:
            - Initial status is always DRAFT
            - Validates user existence before creation
        """
        # Verify user exists
        user_stmt = select(User).where(User.id == video_data.user_id)
        user_result = await db.execute(user_stmt)
        user = user_result.scalars().first()

        if not user:
            raise UserNotFound("User not found")

        # Create video
        video = Video(
            user_id=video_data.user_id,
            template_id=video_data.template_id,
            title=video_data.title,
            prompt=video_data.prompt,
            duration=video_data.duration,
            resolution=video_data.resolution,
            model=video_data.model,
            status=VideoStatus.DRAFT
        )

        db.add(video)
        await db.commit()
        await db.refresh(video)

        # Convert Enum to value for Pydantic validation
        video_dict = {
            "id": video.id,
            "user_id": video.user_id,
            "template_id": video.template_id,
            "title": video.title,
            "prompt": video.prompt,
            "duration": video.duration,
            "resolution": video.resolution,
            "model": video.model,
            "status": video.status.value,
            "video_metadata": video.video_metadata,
            "created_at": video.created_at,
            "updated_at": video.updated_at
        }
        return VideoRead(**video_dict)

    @staticmethod
    async def start_video_generation(
        db: AsyncSession,
        video_id: UUID
    ) -> VideoGenerationRead:
        """
        Start video generation process

        Args:
            db: Database session
            video_id: Video ID to generate

        Returns:
            VideoGenerationRead: Generation task information

        Raises:
            VideoNotFound: If video not found

        Note:
            - External API integration point: Google Veo API
            - Creates VideoGeneration record with PENDING status
            - If generation already exists, returns existing one
            - Actual API call happens in background worker (not implemented here)
        """
        # Verify video exists
        video_stmt = select(Video).where(Video.id == video_id)
        video_result = await db.execute(video_stmt)
        video = video_result.scalars().first()

        if not video:
            raise VideoNotFound("Video not found")

        # Check if generation already exists
        gen_stmt = select(VideoGeneration).where(VideoGeneration.video_id == video_id)
        gen_result = await db.execute(gen_stmt)
        existing_generation = gen_result.scalars().first()

        if existing_generation:
            gen_dict = {
                "id": existing_generation.id,
                "video_id": existing_generation.video_id,
                "status": existing_generation.status.value,
                "generation_metadata": existing_generation.generation_metadata,
                "started_at": existing_generation.started_at,
                "completed_at": existing_generation.completed_at,
                "created_at": existing_generation.created_at,
                "updated_at": existing_generation.updated_at
            }
            return VideoGenerationRead(**gen_dict)

        # Create new generation task
        generation = VideoGeneration(
            video_id=video_id,
            status=VideoGenerationStatus.PENDING
        )

        db.add(generation)
        await db.commit()
        await db.refresh(generation)

        # TODO: Queue background job to call Google Veo API
        # This is where external API integration happens:
        # - Send video.prompt to Google Veo API
        # - Store job ID in generation.generation_metadata
        # - Background worker polls API for completion

        gen_dict = {
            "id": generation.id,
            "video_id": generation.video_id,
            "status": generation.status.value,
            "generation_metadata": generation.generation_metadata,
            "started_at": generation.started_at,
            "completed_at": generation.completed_at,
            "created_at": generation.created_at,
            "updated_at": generation.updated_at
        }
        return VideoGenerationRead(**gen_dict)

    @staticmethod
    async def get_generation_status(
        db: AsyncSession,
        video_id: UUID
    ) -> VideoGenerationRead:
        """
        Get video generation status

        Args:
            db: Database session
            video_id: Video ID

        Returns:
            VideoGenerationRead: Current generation status

        Raises:
            NotFound: If generation not found
        """
        stmt = select(VideoGeneration).where(VideoGeneration.video_id == video_id)
        result = await db.execute(stmt)
        generation = result.scalars().first()

        if not generation:
            raise NotFound("Video generation not found")

        gen_dict = {
            "id": generation.id,
            "video_id": generation.video_id,
            "status": generation.status.value,
            "generation_metadata": generation.generation_metadata,
            "started_at": generation.started_at,
            "completed_at": generation.completed_at,
            "created_at": generation.created_at,
            "updated_at": generation.updated_at
        }
        return VideoGenerationRead(**gen_dict)

    @staticmethod
    async def list_user_videos(
        db: AsyncSession,
        user_id: UUID,
        skip: int = 0,
        limit: int = 100
    ) -> List[VideoRead]:
        """
        List user's videos

        Args:
            db: Database session
            user_id: User ID
            skip: Number of records to skip (pagination)
            limit: Maximum number of records to return

        Returns:
            List[VideoRead]: List of user's videos
        """
        stmt = (
            select(Video)
            .where(Video.user_id == user_id)
            .offset(skip)
            .limit(limit)
            .order_by(Video.created_at.desc())
        )
        result = await db.execute(stmt)
        videos = result.scalars().all()

        return [
            VideoRead(**{
                "id": v.id,
                "user_id": v.user_id,
                "template_id": v.template_id,
                "title": v.title,
                "prompt": v.prompt,
                "duration": v.duration,
                "resolution": v.resolution,
                "model": v.model,
                "status": v.status.value,
                "video_metadata": v.video_metadata,
                "created_at": v.created_at,
                "updated_at": v.updated_at
            })
            for v in videos
        ]

    @staticmethod
    async def delete_video(
        db: AsyncSession,
        video_id: UUID
    ) -> None:
        """
        Delete video and all related records

        Args:
            db: Database session
            video_id: Video ID to delete

        Raises:
            VideoNotFound: If video not found

        Note:
            - Cascade delete handles VideoGeneration and VideoRendering
            - Defined in Video model relationships
        """
        stmt = select(Video).where(Video.id == video_id)
        result = await db.execute(stmt)
        video = result.scalars().first()

        if not video:
            raise VideoNotFound("Video not found")

        await db.delete(video)
        await db.commit()

    @staticmethod
    async def handle_rendering(
        db: AsyncSession,
        video_id: UUID,
        format: str,
        progress: Optional[float] = None,
        status: Optional[str] = None,
        output_url: Optional[str] = None
    ) -> VideoRenderingRead:
        """
        Create or update video rendering task

        Args:
            db: Database session
            video_id: Video ID
            format: Output format (mp4, webm, mov)
            progress: Rendering progress (0.0 - 100.0)
            status: Rendering status (PENDING, PROCESSING, COMPLETED, FAILED)
            output_url: URL to rendered video file

        Returns:
            VideoRenderingRead: Rendering task information

        Raises:
            VideoNotFound: If video not found

        Note:
            - If rendering exists for this video+format, updates it
            - Otherwise creates new rendering task
        """
        # Verify video exists
        video_stmt = select(Video).where(Video.id == video_id)
        video_result = await db.execute(video_stmt)
        video = video_result.scalars().first()

        if not video:
            raise VideoNotFound("Video not found")

        # Check if rendering exists for this format
        render_stmt = select(VideoRendering).where(
            VideoRendering.video_id == video_id,
            VideoRendering.format == format
        )
        render_result = await db.execute(render_stmt)
        rendering = render_result.scalars().first()

        if rendering:
            # Update existing rendering
            if progress is not None:
                rendering.progress = progress
            if status is not None:
                rendering.status = VideoRenderingStatus[status.upper()]
            if output_url is not None:
                rendering.output_url = output_url
            rendering.updated_at = datetime.utcnow()

            await db.commit()
            await db.refresh(rendering)
        else:
            # Create new rendering
            rendering = VideoRendering(
                video_id=video_id,
                format=format,
                status=VideoRenderingStatus[status.upper()] if status else VideoRenderingStatus.PENDING,
                progress=progress if progress is not None else 0.0,
                output_url=output_url
            )

            db.add(rendering)
            await db.commit()
            await db.refresh(rendering)

        render_dict = {
            "id": rendering.id,
            "video_id": rendering.video_id,
            "format": rendering.format,
            "status": rendering.status.value,
            "progress": int(rendering.progress),
            "output_url": rendering.output_url,
            "created_at": rendering.created_at,
            "updated_at": rendering.updated_at
        }
        return VideoRenderingRead(**render_dict)
