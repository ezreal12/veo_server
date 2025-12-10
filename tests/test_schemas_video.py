"""
Tests for video schemas.

Video template, video, generation, and rendering schemas.
"""

import pytest
from pydantic import ValidationError
from uuid import UUID
from datetime import datetime


@pytest.mark.unit
def test_video_template_create_valid():
    """Test valid VideoTemplateCreate schema.

    Test: VideoTemplateCreate validation
    Given: valid template data
    When: creating VideoTemplateCreate
    Then: all fields validated correctly
    """
    from app.schemas.video import VideoTemplateCreate

    data = {
        "name": "Product Demo",
        "description": "Professional product demo template",
        "thumbnail_url": "https://example.com/thumb.jpg",
        "is_public": True
    }
    template = VideoTemplateCreate(**data)
    assert template.name == "Product Demo"
    assert template.description == "Professional product demo template"
    assert template.is_public is True


@pytest.mark.unit
def test_video_template_create_name_too_long():
    """Test VideoTemplateCreate rejects name > 200 chars.

    Test: max_length validation
    Given: name with 201 characters
    When: creating VideoTemplateCreate
    Then: ValidationError raised
    """
    from app.schemas.video import VideoTemplateCreate

    data = {
        "name": "A" * 201,
        "is_public": True
    }
    with pytest.raises(ValidationError):
        VideoTemplateCreate(**data)


@pytest.mark.unit
def test_video_template_read_valid():
    """Test valid VideoTemplateRead schema.

    Test: VideoTemplateRead validation
    Given: valid template read data
    When: creating VideoTemplateRead
    Then: all fields validated correctly
    """
    from app.schemas.video import VideoTemplateRead

    data = {
        "id": "550e8400-e29b-41d4-a716-446655440000",
        "name": "Product Demo",
        "description": "Professional product demo template",
        "thumbnail_url": "https://example.com/thumb.jpg",
        "is_public": True,
        "created_at": datetime.now(),
        "updated_at": datetime.now()
    }
    template = VideoTemplateRead(**data)
    assert template.name == "Product Demo"
    assert template.is_public is True


@pytest.mark.unit
def test_video_template_update_partial():
    """Test VideoTemplateUpdate with partial fields.

    Test: partial update
    Given: only name field
    When: creating VideoTemplateUpdate
    Then: only name is set, others None
    """
    from app.schemas.video import VideoTemplateUpdate

    data = {"name": "Updated Name"}
    update = VideoTemplateUpdate(**data)
    assert update.name == "Updated Name"
    assert update.description is None
    assert update.is_public is None


@pytest.mark.unit
def test_video_create_valid():
    """Test valid VideoCreate schema.

    Test: VideoCreate validation
    Given: valid video data
    When: creating VideoCreate
    Then: all fields validated correctly
    """
    from app.schemas.video import VideoCreate

    data = {
        "user_id": "550e8400-e29b-41d4-a716-446655440000",
        "title": "My Video",
        "prompt": "Create a video about...",
        "duration": 30,
        "resolution": "1080p",
        "model": "google_veo"
    }
    video = VideoCreate(**data)
    assert video.title == "My Video"
    assert video.duration == 30
    assert video.resolution == "1080p"
    assert video.model == "google_veo"


@pytest.mark.unit
def test_video_create_invalid_resolution():
    """Test VideoCreate rejects invalid resolution.

    Test: resolution Literal validation
    Given: invalid resolution value
    When: creating VideoCreate
    Then: ValidationError raised
    """
    from app.schemas.video import VideoCreate

    data = {
        "user_id": "550e8400-e29b-41d4-a716-446655440000",
        "title": "My Video",
        "prompt": "Create a video about...",
        "duration": 30,
        "resolution": "8K",  # Invalid
        "model": "google_veo"
    }
    with pytest.raises(ValidationError):
        VideoCreate(**data)


@pytest.mark.unit
def test_video_create_duration_out_of_range():
    """Test VideoCreate rejects duration out of range.

    Test: duration range validation
    Given: duration > 300 seconds
    When: creating VideoCreate
    Then: ValidationError raised
    """
    from app.schemas.video import VideoCreate

    data = {
        "user_id": "550e8400-e29b-41d4-a716-446655440000",
        "title": "My Video",
        "prompt": "Create a video about...",
        "duration": 301,  # > 300
        "resolution": "1080p",
        "model": "google_veo"
    }
    with pytest.raises(ValidationError):
        VideoCreate(**data)


@pytest.mark.unit
def test_video_read_valid():
    """Test valid VideoRead schema.

    Test: VideoRead validation
    Given: valid video read data
    When: creating VideoRead
    Then: all fields validated correctly
    """
    from app.schemas.video import VideoRead

    data = {
        "id": "550e8400-e29b-41d4-a716-446655440000",
        "user_id": "550e8400-e29b-41d4-a716-446655440001",
        "title": "My Video",
        "prompt": "Create a video about...",
        "duration": 30,
        "resolution": "1080p",
        "model": "google_veo",
        "status": "COMPLETED",
        "video_metadata": {"fps": 30, "codec": "h264"},
        "created_at": datetime.now(),
        "updated_at": datetime.now()
    }
    video = VideoRead(**data)
    assert video.status == "COMPLETED"
    assert video.status in ["DRAFT", "QUEUED", "PROCESSING", "COMPLETED", "FAILED"]
    assert video.video_metadata == {"fps": 30, "codec": "h264"}


@pytest.mark.unit
def test_video_update_status_only():
    """Test VideoUpdate with status only.

    Test: partial update
    Given: only status field
    When: creating VideoUpdate
    Then: only status is set
    """
    from app.schemas.video import VideoUpdate

    data = {"status": "PROCESSING"}
    update = VideoUpdate(**data)
    assert update.status == "PROCESSING"
    assert update.title is None
    assert update.prompt is None


@pytest.mark.unit
def test_video_generation_read_valid():
    """Test valid VideoGenerationRead schema.

    Test: VideoGenerationRead validation
    Given: valid generation data
    When: creating VideoGenerationRead
    Then: all fields validated correctly
    """
    from app.schemas.video import VideoGenerationRead

    data = {
        "id": "550e8400-e29b-41d4-a716-446655440000",
        "video_id": "550e8400-e29b-41d4-a716-446655440001",
        "status": "SUCCESS",
        "generation_metadata": {"seed": 12345},
        "started_at": datetime.now(),
        "completed_at": datetime.now(),
        "created_at": datetime.now(),
        "updated_at": datetime.now()
    }
    gen = VideoGenerationRead(**data)
    assert gen.status == "SUCCESS"
    assert gen.status in ["PENDING", "PROCESSING", "SUCCESS", "FAILED"]
    assert gen.generation_metadata == {"seed": 12345}


@pytest.mark.unit
def test_video_rendering_read_valid():
    """Test valid VideoRenderingRead schema.

    Test: VideoRenderingRead validation
    Given: valid rendering data
    When: creating VideoRenderingRead
    Then: all fields validated correctly
    """
    from app.schemas.video import VideoRenderingRead

    data = {
        "id": "550e8400-e29b-41d4-a716-446655440000",
        "video_id": "550e8400-e29b-41d4-a716-446655440001",
        "format": "mp4",
        "status": "COMPLETED",
        "progress": 100,
        "output_url": "https://example.com/video.mp4",
        "created_at": datetime.now(),
        "updated_at": datetime.now()
    }
    render = VideoRenderingRead(**data)
    assert render.format == "mp4"
    assert render.format in ["mp4", "webm", "mov"]
    assert render.progress == 100
    assert render.output_url == "https://example.com/video.mp4"


@pytest.mark.unit
def test_video_rendering_read_invalid_progress():
    """Test VideoRenderingRead rejects invalid progress.

    Test: progress range validation
    Given: progress > 100
    When: creating VideoRenderingRead
    Then: ValidationError raised
    """
    from app.schemas.video import VideoRenderingRead

    data = {
        "id": "550e8400-e29b-41d4-a716-446655440000",
        "video_id": "550e8400-e29b-41d4-a716-446655440001",
        "format": "mp4",
        "status": "COMPLETED",
        "progress": 101,  # > 100
        "output_url": "https://example.com/video.mp4"
    }
    with pytest.raises(ValidationError):
        VideoRenderingRead(**data)
