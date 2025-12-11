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
from app.schemas.video import VideoCreateRequest, VideoResponse, VideosListResponse
from app.core.exceptions import VideoNotFound, BadRequest, VeoAPIError
from app.services.credit import CreditService
from app.integrations.google_veo import GoogleVeoClient


class VideoService:
    """Video management service

    Business logic for video operations including credit management.
    """

    def __init__(self, db: AsyncSession):
        """Initialize VideoService

        Args:
            db: Async database session
        """
        self.db = db

    async def create_video(self, user_id: UUID, req: VideoCreateRequest) -> VideoResponse:
        """Create a new video with credit deduction

        Args:
            user_id: User ID creating the video
            req: Video creation request

        Returns:
            Created video response

        Raises:
            InsufficientCredit: User has insufficient credits
        """
        # 1. Deduct credits first (will raise InsufficientCredit if not enough)
        credit_service = CreditService(self.db)
        await credit_service.deduct_credits(
            user_id=user_id, amount=req.credit_cost, reason="Video creation", reference_type="video"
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

        self.db.add(video)
        await self.db.commit()
        await self.db.refresh(video)

        # 3. Submit to Google Veo
        try:
            await self._submit_to_veo(video)
            # TODO: Store request_id for status polling
            # For now, just update status to queued
            video.status = VideoStatus.QUEUED
            await self.db.commit()
            await self.db.refresh(video)
        except VeoAPIError:
            # Video already marked as failed in _submit_to_veo
            await self.db.refresh(video)

        return VideoResponse.model_validate(video)

    async def _submit_to_veo(self, video: Video) -> str:
        """Submit video to Google Veo for generation.

        Args:
            video: Video model instance

        Returns:
            Google Veo request_id

        Raises:
            VeoAPIError: Submission failed
        """
        client = GoogleVeoClient()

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
            await self.db.commit()
            raise

    async def get_video(self, user_id: UUID, video_id: UUID) -> VideoResponse:
        """Get video details

        Args:
            user_id: User ID requesting the video
            video_id: Video ID to retrieve

        Returns:
            Video response

        Raises:
            VideoNotFound: Video not found or not owned by user
        """
        result = await self.db.execute(
            select(Video).where(Video.id == video_id, Video.user_id == user_id)
        )
        video = result.scalar_one_or_none()

        if video is None:
            raise VideoNotFound(f"Video {video_id} not found")

        return VideoResponse.model_validate(video)

    async def list_videos(
        self, user_id: UUID, page: int = 1, limit: int = 10
    ) -> VideosListResponse:
        """List user's videos with pagination

        Args:
            user_id: User ID
            page: Page number (starts from 1)
            limit: Items per page (1-100)

        Returns:
            Paginated video list response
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
        count_result = await self.db.execute(
            select(func.count()).select_from(Video).where(Video.user_id == user_id)
        )
        total = count_result.scalar()

        # Get paginated videos
        result = await self.db.execute(
            select(Video)
            .where(Video.user_id == user_id)
            .order_by(Video.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        videos = result.scalars().all()

        # Convert to response schemas
        video_responses = [VideoResponse.model_validate(v) for v in videos]

        return VideosListResponse(videos=video_responses, total=total, page=page, page_size=limit)

    async def cancel_video(self, user_id: UUID, video_id: UUID) -> VideoResponse:
        """Cancel a video generation

        Only pending or queued videos can be cancelled.

        Args:
            user_id: User ID
            video_id: Video ID to cancel

        Returns:
            Updated video response

        Raises:
            VideoNotFound: Video not found
            BadRequest: Video cannot be cancelled (invalid state)
        """
        # Get video
        result = await self.db.execute(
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
        await self.db.commit()
        await self.db.refresh(video)

        return VideoResponse.model_validate(video)
