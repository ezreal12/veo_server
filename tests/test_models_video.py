"""
Tests for app.models.video module.

Video models: VideoTemplate, Video, VideoGeneration, VideoRendering
"""

import pytest
from datetime import datetime
from uuid import uuid4

from app.models.video import (
    VideoTemplate,
    Video,
    VideoGeneration,
    VideoRendering,
    VideoStatus,
    VideoGenerationStatus,
    VideoRenderingStatus,
)


@pytest.mark.unit
class TestVideoTemplateModel:
    """Test VideoTemplate model."""

    def test_video_template_creation(self):
        """Test VideoTemplate model instance creation.

        Test: model creation
        Given: valid template data
        When: creating VideoTemplate instance
        Then: instance created with correct attributes
        """
        template = VideoTemplate(
            id=uuid4(),
            name="Test Template",
            description="A test video template",
            thumbnail_url="https://example.com/thumb.jpg",
            is_public=True,
        )

        assert template.name == "Test Template"
        assert template.description == "A test video template"
        assert template.thumbnail_url == "https://example.com/thumb.jpg"
        assert template.is_public is True
        assert template.id is not None

    def test_video_template_defaults(self):
        """Test VideoTemplate model default values.

        Test: default values
        Given: minimal template data
        When: creating VideoTemplate instance
        Then: default values are set correctly
        """
        template = VideoTemplate(id=uuid4(), name="Minimal Template")

        # Note: Default values in SQLAlchemy are applied at DB insert time, not at model instantiation
        # So we expect None for unset fields
        assert template.description is None
        assert template.thumbnail_url is None

    def test_video_template_repr(self):
        """Test VideoTemplate model __repr__ method.

        Test: string representation
        Given: VideoTemplate instance
        When: calling repr()
        Then: returns expected string format
        """
        template = VideoTemplate(
            name="Test Template",
            is_public=False,
        )

        repr_str = repr(template)
        assert "VideoTemplate" in repr_str
        assert "Test Template" in repr_str
        assert "is_public=False" in repr_str


@pytest.mark.unit
class TestVideoModel:
    """Test Video model."""

    def test_video_creation(self):
        """Test Video model instance creation.

        Test: model creation
        Given: valid video data
        When: creating Video instance
        Then: instance created with correct attributes
        """
        video = Video(
            id=uuid4(),
            user_id=uuid4(),
            title="Test Video",
            prompt="Generate a video of a sunset",
            duration=30,
            resolution="1080p",
            model="google-veo-2",
            status=VideoStatus.DRAFT,
        )

        assert video.title == "Test Video"
        assert video.prompt == "Generate a video of a sunset"
        assert video.duration == 30
        assert video.resolution == "1080p"
        assert video.model == "google-veo-2"
        assert video.status == VideoStatus.DRAFT
        assert video.id is not None

    def test_video_defaults(self):
        """Test Video model default values.

        Test: default values
        Given: minimal video data
        When: creating Video instance
        Then: default values are set correctly
        """
        video = Video(
            id=uuid4(),
            user_id=uuid4(),
            title="Minimal Video",
            prompt="Test prompt",
            duration=10,
            resolution="720p",
            model="openai-sora",
        )

        # Note: Default values in SQLAlchemy are applied at DB insert time, not at model instantiation
        # So we expect None for unset fields
        assert video.video_metadata is None
        assert video.template_id is None

    def test_video_with_metadata(self):
        """Test Video model with JSON metadata.

        Test: JSON metadata field
        Given: video with metadata
        When: creating Video instance
        Then: metadata is stored correctly
        """
        metadata = {
            "aspect_ratio": "16:9",
            "fps": 30,
            "codec": "h264",
        }
        video = Video(
            user_id=uuid4(),
            title="Video with Metadata",
            prompt="Test prompt",
            duration=60,
            resolution="4k",
            model="google-veo-2",
            video_metadata=metadata,
        )

        assert video.video_metadata == metadata
        assert video.video_metadata["aspect_ratio"] == "16:9"
        assert video.video_metadata["fps"] == 30

    def test_video_status_enum(self):
        """Test Video model status enum values.

        Test: status enum
        Given: different status values
        When: creating Video instances
        Then: status values are valid enum members
        """
        statuses = [
            VideoStatus.DRAFT,
            VideoStatus.QUEUED,
            VideoStatus.PROCESSING,
            VideoStatus.COMPLETED,
            VideoStatus.FAILED,
        ]

        for status in statuses:
            video = Video(
                user_id=uuid4(),
                title="Test",
                prompt="Test",
                duration=10,
                resolution="720p",
                model="google-veo-2",
                status=status,
            )
            assert video.status == status

    def test_video_repr(self):
        """Test Video model __repr__ method.

        Test: string representation
        Given: Video instance
        When: calling repr()
        Then: returns expected string format
        """
        video = Video(
            id=uuid4(),
            user_id=uuid4(),
            title="Test Video",
            prompt="Test prompt",
            duration=10,
            resolution="720p",
            model="google-veo-2",
            status=VideoStatus.PROCESSING,
        )

        repr_str = repr(video)
        assert "Video" in repr_str
        assert "Test Video" in repr_str
        assert "PROCESSING" in repr_str


@pytest.mark.unit
class TestVideoGenerationModel:
    """Test VideoGeneration model."""

    def test_video_generation_creation(self):
        """Test VideoGeneration model instance creation.

        Test: model creation
        Given: valid generation data
        When: creating VideoGeneration instance
        Then: instance created with correct attributes
        """
        video_id = uuid4()
        generation = VideoGeneration(
            id=uuid4(),
            video_id=video_id,
            status=VideoGenerationStatus.PENDING,
        )

        assert generation.video_id == video_id
        assert generation.status == VideoGenerationStatus.PENDING
        assert generation.id is not None

    def test_video_generation_defaults(self):
        """Test VideoGeneration model default values.

        Test: default values
        Given: minimal generation data
        When: creating VideoGeneration instance
        Then: default values are set correctly
        """
        generation = VideoGeneration(id=uuid4(), video_id=uuid4())

        # Note: Default values in SQLAlchemy are applied at DB insert time, not at model instantiation
        assert generation.generation_metadata is None
        assert generation.started_at is None
        assert generation.completed_at is None

    def test_video_generation_status_enum(self):
        """Test VideoGeneration model status enum values.

        Test: status enum
        Given: different status values
        When: creating VideoGeneration instances
        Then: status values are valid enum members
        """
        statuses = [
            VideoGenerationStatus.PENDING,
            VideoGenerationStatus.PROCESSING,
            VideoGenerationStatus.SUCCESS,
            VideoGenerationStatus.FAILED,
        ]

        for status in statuses:
            generation = VideoGeneration(
                video_id=uuid4(),
                status=status,
            )
            assert generation.status == status

    def test_video_generation_with_metadata(self):
        """Test VideoGeneration model with JSON metadata.

        Test: JSON metadata field
        Given: generation with metadata
        When: creating VideoGeneration instance
        Then: metadata is stored correctly
        """
        metadata = {
            "external_job_id": "veo_123456",
            "api_version": "v2",
            "retry_count": 0,
        }
        generation = VideoGeneration(
            video_id=uuid4(),
            generation_metadata=metadata,
        )

        assert generation.generation_metadata == metadata
        assert generation.generation_metadata["external_job_id"] == "veo_123456"

    def test_video_generation_with_timestamps(self):
        """Test VideoGeneration model with timestamp fields.

        Test: timestamp fields
        Given: generation with timestamps
        When: creating VideoGeneration instance
        Then: timestamps are stored correctly
        """
        now = datetime.utcnow()
        generation = VideoGeneration(
            video_id=uuid4(),
            started_at=now,
            completed_at=now,
        )

        assert generation.started_at == now
        assert generation.completed_at == now

    def test_video_generation_repr(self):
        """Test VideoGeneration model __repr__ method.

        Test: string representation
        Given: VideoGeneration instance
        When: calling repr()
        Then: returns expected string format
        """
        video_id = uuid4()
        generation = VideoGeneration(
            id=uuid4(),
            video_id=video_id,
            status=VideoGenerationStatus.PROCESSING,
        )

        repr_str = repr(generation)
        assert "VideoGeneration" in repr_str
        assert str(video_id) in repr_str
        assert "PROCESSING" in repr_str


@pytest.mark.unit
class TestVideoRenderingModel:
    """Test VideoRendering model."""

    def test_video_rendering_creation(self):
        """Test VideoRendering model instance creation.

        Test: model creation
        Given: valid rendering data
        When: creating VideoRendering instance
        Then: instance created with correct attributes
        """
        video_id = uuid4()
        rendering = VideoRendering(
            id=uuid4(),
            video_id=video_id,
            format="mp4",
            status=VideoRenderingStatus.PENDING,
            progress=0.0,
        )

        assert rendering.video_id == video_id
        assert rendering.format == "mp4"
        assert rendering.status == VideoRenderingStatus.PENDING
        assert rendering.progress == 0.0
        assert rendering.id is not None

    def test_video_rendering_defaults(self):
        """Test VideoRendering model default values.

        Test: default values
        Given: minimal rendering data
        When: creating VideoRendering instance
        Then: default values are set correctly
        """
        rendering = VideoRendering(
            id=uuid4(),
            video_id=uuid4(),
            format="webm",
        )

        # Note: Default values in SQLAlchemy are applied at DB insert time, not at model instantiation
        assert rendering.output_url is None

    def test_video_rendering_status_enum(self):
        """Test VideoRendering model status enum values.

        Test: status enum
        Given: different status values
        When: creating VideoRendering instances
        Then: status values are valid enum members
        """
        statuses = [
            VideoRenderingStatus.PENDING,
            VideoRenderingStatus.PROCESSING,
            VideoRenderingStatus.COMPLETED,
            VideoRenderingStatus.FAILED,
        ]

        for status in statuses:
            rendering = VideoRendering(
                video_id=uuid4(),
                format="mp4",
                status=status,
            )
            assert rendering.status == status

    def test_video_rendering_progress_values(self):
        """Test VideoRendering model progress field values.

        Test: progress field
        Given: different progress values
        When: creating VideoRendering instances
        Then: progress values are stored correctly
        """
        progress_values = [0.0, 25.5, 50.0, 75.3, 100.0]

        for progress in progress_values:
            rendering = VideoRendering(
                video_id=uuid4(),
                format="mp4",
                progress=progress,
            )
            assert rendering.progress == progress

    def test_video_rendering_with_output_url(self):
        """Test VideoRendering model with output URL.

        Test: output URL field
        Given: rendering with output URL
        When: creating VideoRendering instance
        Then: output URL is stored correctly
        """
        output_url = "https://cdn.example.com/videos/12345.mp4"
        rendering = VideoRendering(
            video_id=uuid4(),
            format="mp4",
            status=VideoRenderingStatus.COMPLETED,
            progress=100.0,
            output_url=output_url,
        )

        assert rendering.output_url == output_url

    def test_video_rendering_different_formats(self):
        """Test VideoRendering model with different formats.

        Test: format field
        Given: different video formats
        When: creating VideoRendering instances
        Then: format values are stored correctly
        """
        formats = ["mp4", "webm", "mov", "avi"]

        for fmt in formats:
            rendering = VideoRendering(
                video_id=uuid4(),
                format=fmt,
            )
            assert rendering.format == fmt

    def test_video_rendering_repr(self):
        """Test VideoRendering model __repr__ method.

        Test: string representation
        Given: VideoRendering instance
        When: calling repr()
        Then: returns expected string format
        """
        video_id = uuid4()
        rendering = VideoRendering(
            id=uuid4(),
            video_id=video_id,
            format="mp4",
            status=VideoRenderingStatus.PROCESSING,
            progress=45.5,
        )

        repr_str = repr(rendering)
        assert "VideoRendering" in repr_str
        assert str(video_id) in repr_str
        assert "mp4" in repr_str
        assert "PROCESSING" in repr_str
        assert "45.5" in repr_str


@pytest.mark.unit
class TestVideoModelsEnums:
    """Test Video models enum types."""

    def test_video_status_enum_values(self):
        """Test VideoStatus enum has all expected values.

        Test: enum values
        Given: VideoStatus enum
        When: checking enum members
        Then: all expected values exist
        """
        expected_values = ["draft", "queued", "processing", "completed", "failed"]
        actual_values = [status.value for status in VideoStatus]

        assert set(actual_values) == set(expected_values)

    def test_video_generation_status_enum_values(self):
        """Test VideoGenerationStatus enum has all expected values.

        Test: enum values
        Given: VideoGenerationStatus enum
        When: checking enum members
        Then: all expected values exist
        """
        expected_values = ["pending", "processing", "success", "failed"]
        actual_values = [status.value for status in VideoGenerationStatus]

        assert set(actual_values) == set(expected_values)

    def test_video_rendering_status_enum_values(self):
        """Test VideoRenderingStatus enum has all expected values.

        Test: enum values
        Given: VideoRenderingStatus enum
        When: checking enum members
        Then: all expected values exist
        """
        expected_values = ["pending", "processing", "completed", "failed"]
        actual_values = [status.value for status in VideoRenderingStatus]

        assert set(actual_values) == set(expected_values)
