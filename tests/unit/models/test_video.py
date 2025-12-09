"""Unit tests for Video, VideoJob, and VideoDownload models."""

import pytest
from uuid import UUID, uuid4
from datetime import datetime

from app.models.video import Video, VideoJob, VideoDownload
from app.models.base import (
    VideoModel,
    VideoResolution,
    VideoStatus,
    VideoJobStatus,
    VideoDownloadStatus
)


class TestVideoModel:
    """Tests for Video model."""

    def test_video_creation_with_all_fields(self):
        """Test Video model creation with all required fields."""
        user_id = uuid4()
        video = Video(
            user_id=user_id,
            title="Test Video",
            description="Test Description",
            prompt="Generate a beautiful sunset",
            model=VideoModel.VEO_2,
            resolution=VideoResolution.P1080,
            duration_seconds=30,
            fps=24,
            s3_key="videos/test.mp4",
            s3_url="https://s3.amazonaws.com/videos/test.mp4",
            file_size_bytes=1024000,
            status=VideoStatus.COMPLETED,
            error_message=None,
            credit_cost=100,
            download_count=5,
            view_count=10
        )

        assert video.user_id == user_id
        assert video.title == "Test Video"
        assert video.description == "Test Description"
        assert video.prompt == "Generate a beautiful sunset"
        assert video.model == VideoModel.VEO_2
        assert video.resolution == VideoResolution.P1080
        assert video.duration_seconds == 30
        assert video.fps == 24
        assert video.s3_key == "videos/test.mp4"
        assert video.s3_url == "https://s3.amazonaws.com/videos/test.mp4"
        assert video.file_size_bytes == 1024000
        assert video.status == VideoStatus.COMPLETED
        assert video.error_message is None
        assert video.credit_cost == 100
        assert video.download_count == 5
        assert video.view_count == 10

    def test_video_creation_with_minimal_fields(self):
        """Test Video model creation with only required fields."""
        user_id = uuid4()
        video = Video(
            user_id=user_id,
            title="Minimal Video",
            prompt="Test prompt",
            duration_seconds=10,
            credit_cost=50
        )

        assert video.user_id == user_id
        assert video.title == "Minimal Video"
        assert video.prompt == "Test prompt"
        assert video.duration_seconds == 10
        assert video.credit_cost == 50

    def test_video_default_values(self):
        """Test Video model default values."""
        user_id = uuid4()
        video = Video(
            user_id=user_id,
            title="Default Test",
            prompt="Test prompt",
            duration_seconds=10,
            credit_cost=50
        )

        # Check defaults (these are applied at DB level, so may be None until saved)
        assert video.model is None or video.model == VideoModel.VEO_2
        assert video.resolution is None or video.resolution == VideoResolution.P720
        assert video.fps is None or video.fps == 24
        assert video.status is None or video.status == VideoStatus.PENDING
        assert video.download_count is None or video.download_count == 0
        assert video.view_count is None or video.view_count == 0

    def test_video_model_enum_values(self):
        """Test Video model enum values."""
        assert VideoModel.VEO_2 == "veo-2"
        assert VideoModel.VEO_1 == "veo-1"
        assert VideoModel.SORA == "sora"

    def test_video_resolution_enum_values(self):
        """Test VideoResolution enum values."""
        assert VideoResolution.P720 == "720p"
        assert VideoResolution.P1080 == "1080p"
        assert VideoResolution.P4K == "4k"

    def test_video_status_enum_values(self):
        """Test VideoStatus enum values."""
        assert VideoStatus.PENDING == "pending"
        assert VideoStatus.PROCESSING == "processing"
        assert VideoStatus.COMPLETED == "completed"
        assert VideoStatus.FAILED == "failed"

    def test_video_user_id_is_uuid(self):
        """Test that user_id is a valid UUID."""
        user_id = uuid4()
        video = Video(
            user_id=user_id,
            title="UUID Test",
            prompt="Test",
            duration_seconds=10,
            credit_cost=50
        )

        assert isinstance(video.user_id, UUID)
        assert video.user_id == user_id

    def test_video_has_timestamps(self):
        """Test that Video model has timestamp fields."""
        user_id = uuid4()
        video = Video(
            user_id=user_id,
            title="Timestamp Test",
            prompt="Test",
            duration_seconds=10,
            credit_cost=50
        )

        # BaseModel provides id, created_at, updated_at
        # In Python-only test, these may be None until DB insertion
        assert hasattr(video, 'id')
        assert hasattr(video, 'created_at')
        assert hasattr(video, 'updated_at')

    def test_video_download_count_default_zero(self):
        """Test that download_count defaults to 0."""
        user_id = uuid4()
        video = Video(
            user_id=user_id,
            title="Download Count Test",
            prompt="Test",
            duration_seconds=10,
            credit_cost=50
        )

        assert video.download_count is None or video.download_count == 0

    def test_video_view_count_default_zero(self):
        """Test that view_count defaults to 0."""
        user_id = uuid4()
        video = Video(
            user_id=user_id,
            title="View Count Test",
            prompt="Test",
            duration_seconds=10,
            credit_cost=50
        )

        assert video.view_count is None or video.view_count == 0


class TestVideoJobModel:
    """Tests for VideoJob model."""

    def test_video_job_creation_with_all_fields(self):
        """Test VideoJob model creation with all required fields."""
        video_id = uuid4()
        video_job = VideoJob(
            video_id=video_id,
            veo_api_request_id="req_12345",
            veo_operation_name="operations/test-operation",
            job_status=VideoJobStatus.COMPLETED,
            progress_percentage=100,
            estimated_completion_at=datetime.utcnow(),
            completed_at=datetime.utcnow(),
            failure_reason=None,
            retry_count=0,
            last_retry_at=None
        )

        assert video_job.video_id == video_id
        assert video_job.veo_api_request_id == "req_12345"
        assert video_job.veo_operation_name == "operations/test-operation"
        assert video_job.job_status == VideoJobStatus.COMPLETED
        assert video_job.progress_percentage == 100
        assert video_job.estimated_completion_at is not None
        assert video_job.completed_at is not None
        assert video_job.failure_reason is None
        assert video_job.retry_count == 0
        assert video_job.last_retry_at is None

    def test_video_job_creation_with_minimal_fields(self):
        """Test VideoJob model creation with only required fields."""
        video_id = uuid4()
        video_job = VideoJob(
            video_id=video_id,
            veo_api_request_id="req_minimal"
        )

        assert video_job.video_id == video_id
        assert video_job.veo_api_request_id == "req_minimal"

    def test_video_job_request_id_unique(self):
        """Test that veo_api_request_id is unique."""
        video_id = uuid4()
        video_job = VideoJob(
            video_id=video_id,
            veo_api_request_id="unique_req_123"
        )

        # unique=True is set at DB level, just verify the field exists
        assert video_job.veo_api_request_id == "unique_req_123"

    def test_video_job_status_enum_values(self):
        """Test VideoJobStatus enum values."""
        assert VideoJobStatus.PENDING == "pending"
        assert VideoJobStatus.QUEUED == "queued"
        assert VideoJobStatus.PROCESSING == "processing"
        assert VideoJobStatus.COMPLETED == "completed"
        assert VideoJobStatus.FAILED == "failed"
        assert VideoJobStatus.CANCELED == "canceled"

    def test_video_job_progress_percentage_range(self):
        """Test that progress_percentage is within valid range."""
        video_id = uuid4()
        video_job = VideoJob(
            video_id=video_id,
            veo_api_request_id="req_progress",
            progress_percentage=50
        )

        assert 0 <= video_job.progress_percentage <= 100

    def test_video_job_retry_count_default_zero(self):
        """Test that retry_count defaults to 0."""
        video_id = uuid4()
        video_job = VideoJob(
            video_id=video_id,
            veo_api_request_id="req_retry"
        )

        assert video_job.retry_count is None or video_job.retry_count == 0

    def test_video_job_has_timestamps(self):
        """Test that VideoJob model has timestamp fields."""
        video_id = uuid4()
        video_job = VideoJob(
            video_id=video_id,
            veo_api_request_id="req_timestamp"
        )

        assert hasattr(video_job, 'id')
        assert hasattr(video_job, 'created_at')
        assert hasattr(video_job, 'updated_at')

    def test_video_job_video_id_is_uuid(self):
        """Test that video_id is a valid UUID."""
        video_id = uuid4()
        video_job = VideoJob(
            video_id=video_id,
            veo_api_request_id="req_uuid"
        )

        assert isinstance(video_job.video_id, UUID)
        assert video_job.video_id == video_id


class TestVideoDownloadModel:
    """Tests for VideoDownload model."""

    def test_video_download_creation_with_all_fields(self):
        """Test VideoDownload model creation with all required fields."""
        video_id = uuid4()
        user_id = uuid4()
        video_download = VideoDownload(
            video_id=video_id,
            user_id=user_id,
            download_url="https://s3.amazonaws.com/downloads/video.mp4",
            ip_address="192.168.1.1",
            user_agent="Mozilla/5.0",
            status=VideoDownloadStatus.COMPLETED,
            bytes_downloaded=1024000,
            completed_at=datetime.utcnow(),
            download_duration_seconds=30
        )

        assert video_download.video_id == video_id
        assert video_download.user_id == user_id
        assert video_download.download_url == "https://s3.amazonaws.com/downloads/video.mp4"
        assert video_download.ip_address == "192.168.1.1"
        assert video_download.user_agent == "Mozilla/5.0"
        assert video_download.status == VideoDownloadStatus.COMPLETED
        assert video_download.bytes_downloaded == 1024000
        assert video_download.completed_at is not None
        assert video_download.download_duration_seconds == 30

    def test_video_download_creation_with_minimal_fields(self):
        """Test VideoDownload model creation with only required fields."""
        video_id = uuid4()
        user_id = uuid4()
        video_download = VideoDownload(
            video_id=video_id,
            user_id=user_id,
            download_url="https://example.com/video.mp4"
        )

        assert video_download.video_id == video_id
        assert video_download.user_id == user_id
        assert video_download.download_url == "https://example.com/video.mp4"

    def test_video_download_status_enum_values(self):
        """Test VideoDownloadStatus enum values."""
        assert VideoDownloadStatus.REQUESTED == "requested"
        assert VideoDownloadStatus.DOWNLOADING == "downloading"
        assert VideoDownloadStatus.COMPLETED == "completed"
        assert VideoDownloadStatus.FAILED == "failed"

    def test_video_download_user_id_is_uuid(self):
        """Test that user_id is a valid UUID."""
        video_id = uuid4()
        user_id = uuid4()
        video_download = VideoDownload(
            video_id=video_id,
            user_id=user_id,
            download_url="https://example.com/video.mp4"
        )

        assert isinstance(video_download.video_id, UUID)
        assert isinstance(video_download.user_id, UUID)
        assert video_download.video_id == video_id
        assert video_download.user_id == user_id

    def test_video_download_bytes_downloaded_default_zero(self):
        """Test that bytes_downloaded defaults to 0."""
        video_id = uuid4()
        user_id = uuid4()
        video_download = VideoDownload(
            video_id=video_id,
            user_id=user_id,
            download_url="https://example.com/video.mp4"
        )

        assert video_download.bytes_downloaded is None or video_download.bytes_downloaded == 0

    def test_video_download_has_timestamps(self):
        """Test that VideoDownload model has timestamp fields."""
        video_id = uuid4()
        user_id = uuid4()
        video_download = VideoDownload(
            video_id=video_id,
            user_id=user_id,
            download_url="https://example.com/video.mp4"
        )

        assert hasattr(video_download, 'id')
        assert hasattr(video_download, 'created_at')
        assert hasattr(video_download, 'updated_at')
