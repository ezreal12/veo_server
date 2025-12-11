"""VideoService unit tests

Tests cover:
- create_video: Video creation with credit deduction
- get_video: Video detail retrieval
- list_videos: Video list with pagination
- cancel_video: Video cancellation with state validation
"""

import pytest
from unittest.mock import AsyncMock, patch
from uuid import uuid4
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.services.video import VideoService
from app.models import Video, Credit
from app.schemas.video import VideoCreateRequest, VideoResponse
from app.models.base import VideoModel, VideoResolution, VideoStatus
from app.core.exceptions import InsufficientCredit, VideoNotFound


class TestVideoServiceCreate:
    """Video creation tests"""

    @pytest.mark.asyncio
    async def test_create_video_valid(self, db: AsyncSession, user):
        """Valid video creation with credit deduction"""
        # Setup: Give user enough credits
        result = await db.execute(select(Credit).where(Credit.user_id == user.id))
        credit = result.scalar_one()
        credit.current_balance = 10000
        await db.commit()

        # Mock CreditService.deduct_credits and GoogleVeoClient
        with patch("app.services.video.CreditService") as mock_credit_service, patch(
            "app.services.video.GoogleVeoClient"
        ) as mock_veo_client:
            mock_instance = AsyncMock()
            mock_instance.deduct_credits = AsyncMock()
            mock_credit_service.return_value = mock_instance

            # Mock GoogleVeoClient
            mock_veo_instance = AsyncMock()
            mock_veo_instance.generate_video = AsyncMock(
                return_value={"request_id": "req_123", "status": "pending"}
            )
            mock_veo_client.return_value = mock_veo_instance

            service = VideoService(db)
            req = VideoCreateRequest(
                title="Test Video",
                prompt="A beautiful sunset over the ocean",
                model=VideoModel.VEO_2,
                resolution=VideoResolution.P720,
                credit_cost=1000,
            )

            result = await service.create_video(user.id, req)

            # Assertions
            assert isinstance(result, VideoResponse)
            assert result.user_id == user.id
            assert result.title == "Test Video"
            assert result.prompt == "A beautiful sunset over the ocean"
            assert result.model == VideoModel.VEO_2
            assert result.resolution == VideoResolution.P720
            assert result.status == VideoStatus.QUEUED  # Changed to QUEUED after Veo submission
            assert result.credit_cost == 1000
            assert result.s3_key is None

            # Verify credit deduction was called
            mock_instance.deduct_credits.assert_called_once_with(
                user_id=user.id, amount=1000, reason="Video creation", reference_type="video"
            )

    @pytest.mark.asyncio
    async def test_create_video_insufficient_credits(self, db: AsyncSession, user):
        """Video creation fails with insufficient credits"""
        # Setup: Give user low credits
        result = await db.execute(select(Credit).where(Credit.user_id == user.id))
        credit = result.scalar_one()
        credit.current_balance = 500
        await db.commit()

        # Mock CreditService.deduct_credits to raise InsufficientCredit
        with patch("app.services.video.CreditService") as mock_credit_service:
            mock_instance = AsyncMock()
            mock_instance.deduct_credits = AsyncMock(
                side_effect=InsufficientCredit("Insufficient credit balance")
            )
            mock_credit_service.return_value = mock_instance

            service = VideoService(db)
            req = VideoCreateRequest(
                title="Test Video",
                prompt="A beautiful sunset",
                model=VideoModel.VEO_2,
                resolution=VideoResolution.P720,
                credit_cost=1000,
            )

            with pytest.raises(InsufficientCredit):
                await service.create_video(user.id, req)

    @pytest.mark.asyncio
    async def test_create_video_transaction_recorded(self, db: AsyncSession, user):
        """Video creation records transaction in database"""
        # Setup credits
        result = await db.execute(select(Credit).where(Credit.user_id == user.id))
        credit = result.scalar_one()
        credit.current_balance = 10000
        await db.commit()

        # Mock CreditService and GoogleVeoClient
        with patch("app.services.video.CreditService") as mock_credit_service, patch(
            "app.services.video.GoogleVeoClient"
        ) as mock_veo_client:
            mock_instance = AsyncMock()
            mock_instance.deduct_credits = AsyncMock()
            mock_credit_service.return_value = mock_instance

            # Mock GoogleVeoClient
            mock_veo_instance = AsyncMock()
            mock_veo_instance.generate_video = AsyncMock(
                return_value={"request_id": "req_456", "status": "pending"}
            )
            mock_veo_client.return_value = mock_veo_instance

            service = VideoService(db)
            req = VideoCreateRequest(
                title="Test Video",
                prompt="A beautiful sunset",
                model=VideoModel.VEO_2,
                resolution=VideoResolution.P720,
                credit_cost=1000,
            )

            await service.create_video(user.id, req)

            # Verify video was saved to DB
            result = await db.execute(select(Video).where(Video.user_id == user.id))
            video = result.scalar_one()
            assert video.title == "Test Video"
            assert video.status == VideoStatus.QUEUED  # Changed to QUEUED after Veo submission


class TestVideoServiceGet:
    """Video detail retrieval tests"""

    @pytest.mark.asyncio
    async def test_get_video_valid(self, db: AsyncSession, user):
        """Valid video retrieval"""
        # Create a video
        video = Video(
            user_id=user.id,
            title="Test Video",
            prompt="Test prompt",
            model=VideoModel.VEO_2,
            resolution=VideoResolution.P720,
            duration_seconds=10,
            status=VideoStatus.PENDING,
            credit_cost=1000,
        )
        db.add(video)
        await db.commit()
        await db.refresh(video)

        service = VideoService(db)
        result = await service.get_video(user.id, video.id)

        assert isinstance(result, VideoResponse)
        assert result.id == video.id
        assert result.user_id == user.id
        assert result.title == "Test Video"

    @pytest.mark.asyncio
    async def test_get_video_not_found(self, db: AsyncSession, user):
        """Video not found error"""
        service = VideoService(db)
        non_existent_id = uuid4()

        with pytest.raises(VideoNotFound):
            await service.get_video(user.id, non_existent_id)


class TestVideoServiceList:
    """Video list retrieval tests"""

    @pytest.mark.asyncio
    async def test_list_videos_valid(self, db: AsyncSession, user):
        """Valid video list retrieval"""
        # Create multiple videos
        for i in range(3):
            video = Video(
                user_id=user.id,
                title=f"Video {i}",
                prompt=f"Prompt {i}",
                model=VideoModel.VEO_2,
                resolution=VideoResolution.P720,
                duration_seconds=10,
                status=VideoStatus.PENDING,
                credit_cost=1000,
            )
            db.add(video)
        await db.commit()

        service = VideoService(db)
        result = await service.list_videos(user.id, page=1, limit=10)

        assert result.total == 3
        assert len(result.videos) == 3
        assert result.page == 1
        assert result.page_size == 10

    @pytest.mark.asyncio
    async def test_list_videos_pagination(self, db: AsyncSession, user):
        """Video list pagination"""
        # Create 5 videos
        for i in range(5):
            video = Video(
                user_id=user.id,
                title=f"Video {i}",
                prompt=f"Prompt {i}",
                model=VideoModel.VEO_2,
                resolution=VideoResolution.P720,
                duration_seconds=10,
                status=VideoStatus.PENDING,
                credit_cost=1000,
            )
            db.add(video)
        await db.commit()

        service = VideoService(db)

        # Page 1: 3 items
        result = await service.list_videos(user.id, page=1, limit=3)
        assert len(result.videos) == 3
        assert result.total == 5
        assert result.page == 1

        # Page 2: 2 items
        result = await service.list_videos(user.id, page=2, limit=3)
        assert len(result.videos) == 2
        assert result.total == 5
        assert result.page == 2

        # Edge cases: invalid page/limit
        result = await service.list_videos(user.id, page=0, limit=10)
        assert result.page == 1  # page < 1 corrected to 1

        result = await service.list_videos(user.id, page=1, limit=0)
        assert result.page_size == 1  # limit < 1 corrected to 1

        result = await service.list_videos(user.id, page=1, limit=200)
        assert result.page_size == 100  # limit > 100 corrected to 100


class TestVideoServiceCancel:
    """Video cancellation tests"""

    @pytest.mark.asyncio
    async def test_cancel_video_valid(self, db: AsyncSession, user):
        """Valid video cancellation (pending state)"""
        # Create pending video
        video = Video(
            user_id=user.id,
            title="Test Video",
            prompt="Test prompt",
            model=VideoModel.VEO_2,
            resolution=VideoResolution.P720,
            duration_seconds=10,
            status=VideoStatus.PENDING,
            credit_cost=1000,
        )
        db.add(video)
        await db.commit()
        await db.refresh(video)

        service = VideoService(db)
        result = await service.cancel_video(user.id, video.id)

        assert result.status == VideoStatus.CANCELLED

        # Verify DB update
        await db.refresh(video)
        assert video.status == VideoStatus.CANCELLED

    @pytest.mark.asyncio
    async def test_cancel_video_not_found(self, db: AsyncSession, user):
        """Cancel non-existent video"""
        service = VideoService(db)
        non_existent_id = uuid4()

        with pytest.raises(VideoNotFound):
            await service.cancel_video(user.id, non_existent_id)

    @pytest.mark.asyncio
    async def test_cancel_video_invalid_state(self, db: AsyncSession, user):
        """Cancel video in completed state (invalid)"""
        # Create completed video
        video = Video(
            user_id=user.id,
            title="Completed Video",
            prompt="Test prompt",
            model=VideoModel.VEO_2,
            resolution=VideoResolution.P720,
            duration_seconds=10,
            status=VideoStatus.COMPLETED,
            credit_cost=1000,
        )
        db.add(video)
        await db.commit()
        await db.refresh(video)

        service = VideoService(db)

        from app.core.exceptions import BadRequest

        with pytest.raises(BadRequest):
            await service.cancel_video(user.id, video.id)
