"""
Tests for VideoService

비디오 생성, 관리, 렌더링 등 비디오 서비스 테스트
"""

import pytest
from uuid import uuid4, UUID
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List

from app.services.video import VideoService
from app.schemas.video import VideoCreate, VideoRead, VideoGenerationRead, VideoRenderingRead
from app.models.video import Video, VideoGeneration, VideoRendering, VideoStatus, VideoGenerationStatus, VideoRenderingStatus
from app.models.user import User
from app.core.exceptions import NotFound, UserNotFound, VideoNotFound


# ========================================
# create_video() Tests (3 tests)
# ========================================

@pytest.mark.asyncio
async def test_create_video_success(db_session: AsyncSession):
    """Test successful video creation"""
    # Create test user first
    user = User(
        id=uuid4(),
        email="videouser@example.com",
        password_hash="hashed_password_123"
    )
    db_session.add(user)
    await db_session.commit()

    video_data = VideoCreate(
        user_id=user.id,
        template_id=None,
        title="Test Video",
        prompt="A beautiful sunset over the ocean",
        duration=10,
        resolution="1080p",
        model="google_veo"
    )

    result = await VideoService.create_video(db_session, video_data)

    assert result.title == "Test Video"
    assert result.prompt == "A beautiful sunset over the ocean"
    assert result.duration == 10
    assert result.resolution == "1080p"
    assert result.model == "google_veo"
    assert result.status == "draft"
    assert result.user_id == user.id
    assert isinstance(result.id, UUID)


@pytest.mark.asyncio
async def test_create_video_with_template(db_session: AsyncSession):
    """Test video creation with template"""
    from app.models.video import VideoTemplate

    # Create test user
    user = User(
        id=uuid4(),
        email="templateuser@example.com",
        password_hash="hashed_password_123"
    )
    db_session.add(user)

    # Create test template
    template = VideoTemplate(
        id=uuid4(),
        name="Sunset Template",
        description="Beautiful sunset scenes",
        is_public=True
    )
    db_session.add(template)
    await db_session.commit()

    video_data = VideoCreate(
        user_id=user.id,
        template_id=template.id,
        title="Templated Video",
        prompt="Apply sunset template",
        duration=15,
        resolution="4K",
        model="google_veo"
    )

    result = await VideoService.create_video(db_session, video_data)

    assert result.title == "Templated Video"
    assert result.template_id == template.id
    assert result.user_id == user.id
    assert result.status == "draft"


@pytest.mark.asyncio
async def test_create_video_invalid_user(db_session: AsyncSession):
    """Test video creation with invalid user_id"""
    invalid_user_id = uuid4()

    video_data = VideoCreate(
        user_id=invalid_user_id,
        template_id=None,
        title="Invalid User Video",
        prompt="Test prompt",
        duration=10,
        resolution="1080p",
        model="google_veo"
    )

    with pytest.raises(UserNotFound, match="User not found"):
        await VideoService.create_video(db_session, video_data)


# ========================================
# start_video_generation() Tests (3 tests)
# ========================================

@pytest.mark.asyncio
async def test_start_video_generation_success(db_session: AsyncSession):
    """Test starting video generation"""
    # Create test user and video
    user = User(
        id=uuid4(),
        email="genuser@example.com",
        password_hash="hashed_password_123"
    )
    db_session.add(user)
    await db_session.commit()

    video = Video(
        id=uuid4(),
        user_id=user.id,
        title="Generation Test",
        prompt="Test generation prompt",
        duration=10,
        resolution="1080p",
        model="google_veo",
        status=VideoStatus.DRAFT
    )
    db_session.add(video)
    await db_session.commit()

    result = await VideoService.start_video_generation(db_session, video.id)

    assert result.video_id == video.id
    assert result.status == "pending"
    assert isinstance(result.id, UUID)
    assert result.started_at is None  # Not started yet, just queued


@pytest.mark.asyncio
async def test_start_video_generation_already_exists(db_session: AsyncSession):
    """Test starting generation when already exists"""
    # Create test user and video
    user = User(
        id=uuid4(),
        email="existuser@example.com",
        password_hash="hashed_password_123"
    )
    db_session.add(user)
    await db_session.commit()

    video = Video(
        id=uuid4(),
        user_id=user.id,
        title="Existing Gen",
        prompt="Test prompt",
        duration=10,
        resolution="1080p",
        model="google_veo",
        status=VideoStatus.DRAFT
    )
    db_session.add(video)
    await db_session.commit()

    # Create existing generation
    generation = VideoGeneration(
        id=uuid4(),
        video_id=video.id,
        status=VideoGenerationStatus.PROCESSING
    )
    db_session.add(generation)
    await db_session.commit()

    # Should return existing generation
    result = await VideoService.start_video_generation(db_session, video.id)

    assert result.video_id == video.id
    assert result.status == "processing"


@pytest.mark.asyncio
async def test_start_video_generation_video_not_found(db_session: AsyncSession):
    """Test starting generation for non-existent video"""
    invalid_video_id = uuid4()

    with pytest.raises(VideoNotFound, match="Video not found"):
        await VideoService.start_video_generation(db_session, invalid_video_id)


# ========================================
# get_generation_status() Tests (2 tests)
# ========================================

@pytest.mark.asyncio
async def test_get_generation_status_success(db_session: AsyncSession):
    """Test getting generation status"""
    # Create test user, video, and generation
    user = User(
        id=uuid4(),
        email="statususer@example.com",
        password_hash="hashed_password_123"
    )
    db_session.add(user)
    await db_session.commit()

    video = Video(
        id=uuid4(),
        user_id=user.id,
        title="Status Test",
        prompt="Test prompt",
        duration=10,
        resolution="1080p",
        model="google_veo",
        status=VideoStatus.PROCESSING
    )
    db_session.add(video)
    await db_session.commit()

    generation = VideoGeneration(
        id=uuid4(),
        video_id=video.id,
        status=VideoGenerationStatus.PROCESSING,
        started_at=datetime.utcnow()
    )
    db_session.add(generation)
    await db_session.commit()

    result = await VideoService.get_generation_status(db_session, video.id)

    assert result.video_id == video.id
    assert result.status == "processing"
    assert result.started_at is not None


@pytest.mark.asyncio
async def test_get_generation_status_not_found(db_session: AsyncSession):
    """Test getting status for non-existent generation"""
    # Create video without generation
    user = User(
        id=uuid4(),
        email="nogenstatus@example.com",
        password_hash="hashed_password_123"
    )
    db_session.add(user)
    await db_session.commit()

    video = Video(
        id=uuid4(),
        user_id=user.id,
        title="No Gen",
        prompt="Test prompt",
        duration=10,
        resolution="1080p",
        model="google_veo",
        status=VideoStatus.DRAFT
    )
    db_session.add(video)
    await db_session.commit()

    with pytest.raises(NotFound, match="Video generation not found"):
        await VideoService.get_generation_status(db_session, video.id)


# ========================================
# list_user_videos() Tests (2 tests)
# ========================================

@pytest.mark.asyncio
async def test_list_user_videos_success(db_session: AsyncSession):
    """Test listing user's videos"""
    # Create test user
    user = User(
        id=uuid4(),
        email="listuser@example.com",
        password_hash="hashed_password_123"
    )
    db_session.add(user)
    await db_session.commit()

    # Create multiple videos
    video1 = Video(
        id=uuid4(),
        user_id=user.id,
        title="Video 1",
        prompt="Prompt 1",
        duration=10,
        resolution="1080p",
        model="google_veo",
        status=VideoStatus.COMPLETED
    )
    video2 = Video(
        id=uuid4(),
        user_id=user.id,
        title="Video 2",
        prompt="Prompt 2",
        duration=15,
        resolution="4K",
        model="google_veo",
        status=VideoStatus.PROCESSING
    )
    db_session.add(video1)
    db_session.add(video2)
    await db_session.commit()

    result = await VideoService.list_user_videos(db_session, user.id)

    assert len(result) == 2
    assert isinstance(result, list)
    assert all(isinstance(v, VideoRead) for v in result)
    titles = [v.title for v in result]
    assert "Video 1" in titles
    assert "Video 2" in titles


@pytest.mark.asyncio
async def test_list_user_videos_empty(db_session: AsyncSession):
    """Test listing videos for user with no videos"""
    # Create test user with no videos
    user = User(
        id=uuid4(),
        email="emptylist@example.com",
        password_hash="hashed_password_123"
    )
    db_session.add(user)
    await db_session.commit()

    result = await VideoService.list_user_videos(db_session, user.id)

    assert len(result) == 0
    assert isinstance(result, list)


# ========================================
# delete_video() Tests (2 tests)
# ========================================

@pytest.mark.asyncio
async def test_delete_video_success(db_session: AsyncSession):
    """Test successful video deletion"""
    # Create test user and video
    user = User(
        id=uuid4(),
        email="deleteuser@example.com",
        password_hash="hashed_password_123"
    )
    db_session.add(user)
    await db_session.commit()

    video = Video(
        id=uuid4(),
        user_id=user.id,
        title="To Delete",
        prompt="Test prompt",
        duration=10,
        resolution="1080p",
        model="google_veo",
        status=VideoStatus.DRAFT
    )
    db_session.add(video)
    await db_session.commit()

    # Delete should succeed
    await VideoService.delete_video(db_session, video.id)

    # Verify deletion
    from sqlalchemy import select
    stmt = select(Video).where(Video.id == video.id)
    result = await db_session.execute(stmt)
    deleted_video = result.scalars().first()

    assert deleted_video is None


@pytest.mark.asyncio
async def test_delete_video_not_found(db_session: AsyncSession):
    """Test deleting non-existent video"""
    invalid_video_id = uuid4()

    with pytest.raises(VideoNotFound, match="Video not found"):
        await VideoService.delete_video(db_session, invalid_video_id)


# ========================================
# handle_rendering() Tests (3 tests)
# ========================================

@pytest.mark.asyncio
async def test_handle_rendering_create_new(db_session: AsyncSession):
    """Test creating new rendering task"""
    # Create test user and video
    user = User(
        id=uuid4(),
        email="renderuser@example.com",
        password_hash="hashed_password_123"
    )
    db_session.add(user)
    await db_session.commit()

    video = Video(
        id=uuid4(),
        user_id=user.id,
        title="Render Test",
        prompt="Test prompt",
        duration=10,
        resolution="1080p",
        model="google_veo",
        status=VideoStatus.COMPLETED
    )
    db_session.add(video)
    await db_session.commit()

    result = await VideoService.handle_rendering(
        db_session,
        video.id,
        format="mp4"
    )

    assert result.video_id == video.id
    assert result.format == "mp4"
    assert result.status == "pending"
    assert result.progress == 0


@pytest.mark.asyncio
async def test_handle_rendering_update_progress(db_session: AsyncSession):
    """Test updating rendering progress"""
    # Create test user, video, and rendering
    user = User(
        id=uuid4(),
        email="updaterender@example.com",
        password_hash="hashed_password_123"
    )
    db_session.add(user)
    await db_session.commit()

    video = Video(
        id=uuid4(),
        user_id=user.id,
        title="Progress Test",
        prompt="Test prompt",
        duration=10,
        resolution="1080p",
        model="google_veo",
        status=VideoStatus.COMPLETED
    )
    db_session.add(video)
    await db_session.commit()

    rendering = VideoRendering(
        id=uuid4(),
        video_id=video.id,
        format="mp4",
        status=VideoRenderingStatus.PROCESSING,
        progress=50.0
    )
    db_session.add(rendering)
    await db_session.commit()

    result = await VideoService.handle_rendering(
        db_session,
        video.id,
        format="mp4",
        progress=75.0,
        status="processing"
    )

    assert result.video_id == video.id
    assert result.progress == 75
    assert result.status == "processing"


@pytest.mark.asyncio
async def test_handle_rendering_video_not_found(db_session: AsyncSession):
    """Test rendering for non-existent video"""
    invalid_video_id = uuid4()

    with pytest.raises(VideoNotFound, match="Video not found"):
        await VideoService.handle_rendering(
            db_session,
            invalid_video_id,
            format="mp4"
        )
