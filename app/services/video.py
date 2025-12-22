"""Video service - Video management business logic

Handles:
- Video creation with credit deduction
- Video detail retrieval
- Video list with pagination
- Video cancellation with state validation
"""

from uuid import UUID

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Video
from app.models.base import VideoStatus
from app.schemas.video import VideoCreateRequest
from app.core.exceptions import VideoNotFound, BadRequest, VeoAPIError
from app.services.credit import CreditService
from app.integrations.google_veo import GoogleVeoClient


class VideoService:
    """Video management service

    Business logic for video operations including credit management.
    """

    @staticmethod
    async def create_video(db: AsyncSession, user_id: UUID, req: VideoCreateRequest) -> dict:
        """Create a new video with credit deduction

        Args:
            db: Async database session
            user_id: User ID creating the video
            req: Video creation request

        Returns:
            Created video response as dict

        Raises:
            InsufficientCredit: User has insufficient credits
        """
        # 1. Deduct credits first (will raise InsufficientCredit if not enough)
        await CreditService.use_credits(
            db=db,
            user_id=user_id,
            amount=req.credit_cost,
            reference_id=str(user_id)  # Use user_id as reference for now
        )

        # 2. Create video record
        video = Video(
            user_id=user_id,
            title=req.title,
            prompt=req.prompt,
            model=req.model,
            resolution=req.resolution,
            duration_seconds=10,  # Default duration
            status=VideoStatus.PENDING,
            credit_cost=req.credit_cost,
            s3_key=None,
        )

        db.add(video)
        await db.commit()
        await db.refresh(video)

        # 3. Submit to Google Veo (temporarily disabled for testing)
        # try:
        #     await VideoService._submit_to_veo(db, video)
        #     # TODO: Store request_id for status polling
        #     # For now, just update status to queued
        #     video.status = VideoStatus.QUEUED
        #     await db.commit()
        #     await db.refresh(video)
        # except VeoAPIError:
        #     # Video already marked as failed in _submit_to_veo
        #     await db.refresh(video)

        return {
            "id": str(video.id),
            "user_id": str(video.user_id),
            "title": video.title,
            "prompt": video.prompt,
            "model": video.model,
            "resolution": video.resolution,
            "duration_seconds": video.duration_seconds,
            "status": video.status.value,
            "credit_cost": video.credit_cost,
            "s3_key": video.s3_key,
            "created_at": video.created_at,
            "updated_at": video.updated_at,
        }

    @staticmethod
    async def _submit_to_veo(db: AsyncSession, video: Video) -> str:
        """Submit video to Google Veo for generation.

        Args:
            db: Async database session
            video: Video model instance

        Returns:
            Google Veo request_id

        Raises:
            VeoAPIError: Submission failed
        """
        try:
            client = GoogleVeoClient()
        except ValueError as e:
            # API key not configured - skip Veo submission in test mode
            video.status = VideoStatus.FAILED
            await db.commit()
            raise VeoAPIError(f"Google Veo client initialization failed: {str(e)}")

        try:
            response = await client.generate_video(
                video_id=video.id,
                prompt=video.prompt,
                model=video.model,
                resolution=video.resolution,
                duration_seconds=video.duration_seconds or 10,
            )

            request_id = response.get("request_id")
            if not request_id:
                raise VeoAPIError("No request_id in response")

            return request_id

        except VeoAPIError:
            # Update video status to failed
            video.status = VideoStatus.FAILED
            await db.commit()
            raise

    @staticmethod
    async def get_video(db: AsyncSession, user_id: UUID, video_id: UUID) -> dict:
        """Get video details

        Args:
            db: Async database session
            user_id: User ID requesting the video
            video_id: Video ID to retrieve

        Returns:
            Video response as dict

        Raises:
            VideoNotFound: Video not found or not owned by user
        """
        result = await db.execute(
            select(Video).where(Video.id == video_id, Video.user_id == user_id)
        )
        video = result.scalar_one_or_none()

        if video is None:
            raise VideoNotFound(f"Video {video_id} not found")

        return {
            "id": str(video.id),
            "user_id": str(video.user_id),
            "title": video.title,
            "prompt": video.prompt,
            "model": video.model,
            "resolution": video.resolution,
            "duration_seconds": video.duration_seconds,
            "status": video.status.value,
            "credit_cost": video.credit_cost,
            "s3_key": video.s3_key,
            "created_at": video.created_at,
            "updated_at": video.updated_at,
        }

    @staticmethod
    async def list_videos(
        db: AsyncSession, user_id: UUID, page: int = 1, limit: int = 10
    ) -> dict:
        """List user's videos with pagination

        Args:
            db: Async database session
            user_id: User ID
            page: Page number (starts from 1)
            limit: Items per page (1-100)

        Returns:
            Paginated video list response as dict
        """
        # Validate pagination params
        if page < 1:
            page = 1
        if limit < 1:
            limit = 1
        elif limit > 100:
            limit = 100

        offset = (page - 1) * limit

        # Get total count
        count_result = await db.execute(
            select(func.count()).select_from(Video).where(Video.user_id == user_id)
        )
        total = count_result.scalar()

        # Get paginated videos
        result = await db.execute(
            select(Video)
            .where(Video.user_id == user_id)
            .order_by(Video.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        videos = result.scalars().all()

        # Convert to dict list
        video_list = [
            {
                "id": str(v.id),
                "user_id": str(v.user_id),
                "title": v.title,
                "prompt": v.prompt,
                "model": v.model,
                "resolution": v.resolution,
                "duration_seconds": v.duration_seconds,
                "status": v.status.value,
                "credit_cost": v.credit_cost,
                "s3_key": v.s3_key,
                "created_at": v.created_at,
                "updated_at": v.updated_at,
            }
            for v in videos
        ]

        return {
            "videos": video_list,
            "total": total,
            "page": page,
            "page_size": limit,
        }

    @staticmethod
    async def cancel_video(db: AsyncSession, user_id: UUID, video_id: UUID) -> dict:
        """Cancel a video generation

        Only pending or queued videos can be cancelled.

        Args:
            db: Async database session
            user_id: User ID
            video_id: Video ID to cancel

        Returns:
            Updated video response as dict

        Raises:
            VideoNotFound: Video not found
            BadRequest: Video cannot be cancelled (invalid state)
        """
        # Get video
        result = await db.execute(
            select(Video).where(Video.id == video_id, Video.user_id == user_id)
        )
        video = result.scalar_one_or_none()

        if video is None:
            raise VideoNotFound(f"Video {video_id} not found")

        # Validate state: only pending/queued can be cancelled
        if video.status not in [VideoStatus.PENDING, VideoStatus.QUEUED]:
            raise BadRequest(
                f"Cannot cancel video in {video.status} state. "
                f"Only pending or queued videos can be cancelled."
            )

        # Update status
        video.status = VideoStatus.CANCELLED
        await db.commit()
        await db.refresh(video)

        return {
            "id": str(video.id),
            "user_id": str(video.user_id),
            "title": video.title,
            "prompt": video.prompt,
            "model": video.model,
            "resolution": video.resolution,
            "duration_seconds": video.duration_seconds,
            "status": video.status.value,
            "credit_cost": video.credit_cost,
            "s3_key": video.s3_key,
            "created_at": video.created_at,
            "updated_at": video.updated_at,
        }
