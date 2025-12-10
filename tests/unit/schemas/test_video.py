"""Tests for video schemas.

This module tests:
- VideoCreateRequest: Video creation request validation
- VideoResponse: Basic video information response
- VideoListResponse: Simplified list response
- VideoJobResponse: Video job tracking response
- VideoDownloadResponse: Download tracking response
- VideoFilterRequest: Filter/search request validation
"""

import pytest
from datetime import datetime
from uuid import uuid4
from pydantic import ValidationError

from app.schemas.video import (
    VideoCreateRequest,
    VideoResponse,
    VideoListResponse,
    VideoJobResponse,
    VideoDownloadResponse,
    VideoFilterRequest
)


class TestVideoCreateRequest:
    """Tests for VideoCreateRequest schema."""

    def test_valid_video_create_request(self):
        """Valid video creation request with all required fields."""
        data = {
            "title": "Test Video",
            "prompt": "A beautiful sunset over the ocean",
            "model": "veo-2",
            "resolution": "720p"
        }
        schema = VideoCreateRequest(**data)
        assert schema.title == "Test Video"
        assert schema.prompt == "A beautiful sunset over the ocean"
        assert schema.model == "veo-2"
        assert schema.resolution == "720p"
        assert schema.credit_cost is None  # Optional field

    def test_video_create_with_credit_cost(self):
        """Video creation request with optional credit_cost."""
        data = {
            "title": "Test Video",
            "prompt": "Test prompt",
            "model": "veo-2",
            "resolution": "1080p",
            "credit_cost": 1000
        }
        schema = VideoCreateRequest(**data)
        assert schema.credit_cost == 1000

    def test_title_max_length(self):
        """Title must not exceed 255 characters."""
        data = {
            "title": "x" * 256,
            "prompt": "Test prompt",
            "model": "veo-2",
            "resolution": "720p"
        }
        with pytest.raises(ValidationError) as exc_info:
            VideoCreateRequest(**data)
        assert "title" in str(exc_info.value)

    def test_prompt_max_length(self):
        """Prompt must not exceed 2048 characters."""
        data = {
            "title": "Test Video",
            "prompt": "x" * 2049,
            "model": "veo-2",
            "resolution": "720p"
        }
        with pytest.raises(ValidationError) as exc_info:
            VideoCreateRequest(**data)
        assert "prompt" in str(exc_info.value)

    def test_invalid_model(self):
        """Invalid model value should fail."""
        data = {
            "title": "Test Video",
            "prompt": "Test prompt",
            "model": "invalid-model",
            "resolution": "720p"
        }
        with pytest.raises(ValidationError) as exc_info:
            VideoCreateRequest(**data)
        assert "model" in str(exc_info.value)

    def test_invalid_resolution(self):
        """Invalid resolution value should fail."""
        data = {
            "title": "Test Video",
            "prompt": "Test prompt",
            "model": "veo-2",
            "resolution": "invalid-resolution"
        }
        with pytest.raises(ValidationError) as exc_info:
            VideoCreateRequest(**data)
        assert "resolution" in str(exc_info.value)

    def test_required_fields(self):
        """All required fields must be provided."""
        data = {"title": "Test Video"}
        with pytest.raises(ValidationError) as exc_info:
            VideoCreateRequest(**data)
        errors = str(exc_info.value)
        assert "prompt" in errors
        assert "model" in errors
        assert "resolution" in errors


class TestVideoResponse:
    """Tests for VideoResponse schema."""

    def test_valid_video_response(self):
        """Valid video response with all fields."""
        data = {
            "id": str(uuid4()),
            "user_id": str(uuid4()),
            "title": "Test Video",
            "prompt": "Test prompt",
            "model": "veo-2",
            "resolution": "720p",
            "status": "pending",
            "s3_key": "videos/test.mp4",
            "credit_cost": 1000,
            "created_at": datetime.now().isoformat()
        }
        schema = VideoResponse(**data)
        assert schema.title == "Test Video"
        assert schema.model == "veo-2"
        assert schema.status == "pending"

    def test_video_response_nullable_s3_key(self):
        """s3_key can be None for pending videos."""
        data = {
            "id": str(uuid4()),
            "user_id": str(uuid4()),
            "title": "Test Video",
            "prompt": "Test prompt",
            "model": "veo-2",
            "resolution": "720p",
            "status": "pending",
            "s3_key": None,
            "credit_cost": 1000,
            "created_at": datetime.now().isoformat()
        }
        schema = VideoResponse(**data)
        assert schema.s3_key is None

    def test_video_response_invalid_status(self):
        """Invalid status value should fail."""
        data = {
            "id": str(uuid4()),
            "user_id": str(uuid4()),
            "title": "Test Video",
            "prompt": "Test prompt",
            "model": "veo-2",
            "resolution": "720p",
            "status": "invalid-status",
            "s3_key": None,
            "credit_cost": 1000,
            "created_at": datetime.now().isoformat()
        }
        with pytest.raises(ValidationError) as exc_info:
            VideoResponse(**data)
        assert "status" in str(exc_info.value)


class TestVideoListResponse:
    """Tests for VideoListResponse schema."""

    def test_valid_video_list_response(self):
        """Valid video list response with required fields."""
        data = {
            "id": str(uuid4()),
            "title": "Test Video",
            "status": "completed",
            "created_at": datetime.now().isoformat(),
            "download_count": 5
        }
        schema = VideoListResponse(**data)
        assert schema.title == "Test Video"
        assert schema.status == "completed"
        assert schema.download_count == 5

    def test_video_list_response_minimal(self):
        """Video list response with minimal fields."""
        data = {
            "id": str(uuid4()),
            "title": "Test Video",
            "status": "pending",
            "created_at": datetime.now().isoformat(),
            "download_count": 0
        }
        schema = VideoListResponse(**data)
        assert schema.download_count == 0


class TestVideoJobResponse:
    """Tests for VideoJobResponse schema."""

    def test_valid_video_job_response(self):
        """Valid video job response with all fields."""
        data = {
            "id": str(uuid4()),
            "video_id": str(uuid4()),
            "veo_api_request_id": "req_12345",
            "job_status": "processing",
            "progress_percentage": 50,
            "retry_count": 0
        }
        schema = VideoJobResponse(**data)
        assert schema.veo_api_request_id == "req_12345"
        assert schema.job_status == "processing"
        assert schema.progress_percentage == 50
        assert schema.retry_count == 0

    def test_video_job_progress_validation(self):
        """Progress percentage must be between 0 and 100."""
        # Test invalid progress > 100
        data = {
            "id": str(uuid4()),
            "video_id": str(uuid4()),
            "veo_api_request_id": "req_12345",
            "job_status": "processing",
            "progress_percentage": 150,
            "retry_count": 0
        }
        with pytest.raises(ValidationError) as exc_info:
            VideoJobResponse(**data)
        assert "progress_percentage" in str(exc_info.value)

        # Test invalid progress < 0
        data["progress_percentage"] = -10
        with pytest.raises(ValidationError) as exc_info:
            VideoJobResponse(**data)
        assert "progress_percentage" in str(exc_info.value)

    def test_video_job_invalid_status(self):
        """Invalid job_status value should fail."""
        data = {
            "id": str(uuid4()),
            "video_id": str(uuid4()),
            "veo_api_request_id": "req_12345",
            "job_status": "invalid-status",
            "progress_percentage": 50,
            "retry_count": 0
        }
        with pytest.raises(ValidationError) as exc_info:
            VideoJobResponse(**data)
        assert "job_status" in str(exc_info.value)


class TestVideoDownloadResponse:
    """Tests for VideoDownloadResponse schema."""

    def test_valid_video_download_response(self):
        """Valid video download response with all fields."""
        data = {
            "id": str(uuid4()),
            "video_id": str(uuid4()),
            "user_id": str(uuid4()),
            "status": "completed",
            "bytes_downloaded": 5242880  # 5MB
        }
        schema = VideoDownloadResponse(**data)
        assert schema.status == "completed"
        assert schema.bytes_downloaded == 5242880

    def test_video_download_invalid_status(self):
        """Invalid download status should fail."""
        data = {
            "id": str(uuid4()),
            "video_id": str(uuid4()),
            "user_id": str(uuid4()),
            "status": "invalid-status",
            "bytes_downloaded": 0
        }
        with pytest.raises(ValidationError) as exc_info:
            VideoDownloadResponse(**data)
        assert "status" in str(exc_info.value)

    def test_video_download_bytes_validation(self):
        """bytes_downloaded must be non-negative."""
        data = {
            "id": str(uuid4()),
            "video_id": str(uuid4()),
            "user_id": str(uuid4()),
            "status": "completed",
            "bytes_downloaded": -100
        }
        with pytest.raises(ValidationError) as exc_info:
            VideoDownloadResponse(**data)
        assert "bytes_downloaded" in str(exc_info.value)


class TestVideoFilterRequest:
    """Tests for VideoFilterRequest schema."""

    def test_valid_video_filter_all_fields(self):
        """Valid filter request with all optional filters."""
        data = {
            "model": "veo-2",
            "resolution": "1080p",
            "status": "completed",
            "page": 1,
            "limit": 50
        }
        schema = VideoFilterRequest(**data)
        assert schema.model == "veo-2"
        assert schema.resolution == "1080p"
        assert schema.status == "completed"
        assert schema.page == 1
        assert schema.limit == 50

    def test_video_filter_minimal(self):
        """Filter request with only required fields (page, limit)."""
        data = {
            "page": 1,
            "limit": 20
        }
        schema = VideoFilterRequest(**data)
        assert schema.page == 1
        assert schema.limit == 20
        assert schema.model is None
        assert schema.resolution is None
        assert schema.status is None

    def test_video_filter_page_validation(self):
        """Page must be greater than 0."""
        data = {
            "page": 0,
            "limit": 20
        }
        with pytest.raises(ValidationError) as exc_info:
            VideoFilterRequest(**data)
        assert "page" in str(exc_info.value)

    def test_video_filter_limit_validation(self):
        """Limit must be between 1 and 100."""
        # Test limit < 1
        data = {
            "page": 1,
            "limit": 0
        }
        with pytest.raises(ValidationError) as exc_info:
            VideoFilterRequest(**data)
        assert "limit" in str(exc_info.value)

        # Test limit > 100
        data["limit"] = 101
        with pytest.raises(ValidationError) as exc_info:
            VideoFilterRequest(**data)
        assert "limit" in str(exc_info.value)

    def test_video_filter_invalid_model(self):
        """Invalid model filter should fail."""
        data = {
            "model": "invalid-model",
            "page": 1,
            "limit": 20
        }
        with pytest.raises(ValidationError) as exc_info:
            VideoFilterRequest(**data)
        assert "model" in str(exc_info.value)

    def test_video_filter_invalid_resolution(self):
        """Invalid resolution filter should fail."""
        data = {
            "resolution": "invalid-resolution",
            "page": 1,
            "limit": 20
        }
        with pytest.raises(ValidationError) as exc_info:
            VideoFilterRequest(**data)
        assert "resolution" in str(exc_info.value)

    def test_video_filter_invalid_status(self):
        """Invalid status filter should fail."""
        data = {
            "status": "invalid-status",
            "page": 1,
            "limit": 20
        }
        with pytest.raises(ValidationError) as exc_info:
            VideoFilterRequest(**data)
        assert "status" in str(exc_info.value)
