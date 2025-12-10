"""
Video management endpoint tests.
Tests: create, get, list, cancel video endpoints
"""

import pytest
from uuid import uuid4, UUID
from unittest.mock import AsyncMock, patch


class TestCreateVideo:
    """Test POST /api/v1/videos endpoint"""

    @pytest.mark.asyncio
    async def test_create_video_valid(self, async_client, test_user, mock_db_session):
        """Test successful video creation"""
        video_data = {
            "title": "Test Video",
            "prompt": "A beautiful sunset over the ocean",
            "model": "veo-2",
            "resolution": "720p",
            "credit_cost": 1000
        }

        # Mock video service
        with patch('app.api.v1.videos.VideoService') as mock_service:
            mock_video_response = {
                "id": str(uuid4()),
                "user_id": str(test_user.id),
                "title": video_data["title"],
                "prompt": video_data["prompt"],
                "model": video_data["model"],
                "resolution": video_data["resolution"],
                "status": "pending",
                "s3_key": None,
                "credit_cost": video_data["credit_cost"],
                "created_at": "2025-12-10T10:00:00Z"
            }
            mock_service.return_value.create_video = AsyncMock(return_value=mock_video_response)

            response = await async_client.post(
                "/api/v1/videos",
                json=video_data,
                headers={"Authorization": f"Bearer {test_user.token}"}
            )

        assert response.status_code == 201
        data = response.json()
        assert data["title"] == video_data["title"]
        assert data["status"] == "pending"
        assert data["credit_cost"] == video_data["credit_cost"]
        assert "id" in data

    @pytest.mark.asyncio
    async def test_create_video_insufficient_credits(self, async_client, test_user):
        """Test video creation with insufficient credits"""
        video_data = {
            "title": "Test Video",
            "prompt": "A beautiful sunset",
            "model": "veo-2",
            "resolution": "1080p",
            "credit_cost": 999999  # Very high cost
        }

        with patch('app.api.v1.videos.VideoService') as mock_service:
            from app.core.exceptions import InsufficientCredit
            mock_service.return_value.create_video = AsyncMock(
                side_effect=InsufficientCredit("Insufficient credits")
            )

            response = await async_client.post(
                "/api/v1/videos",
                json=video_data,
                headers={"Authorization": f"Bearer {test_user.token}"}
            )

        assert response.status_code == 409
        data = response.json()
        assert "insufficient" in data["message"].lower() or "credit" in data["message"].lower()

    @pytest.mark.asyncio
    async def test_create_video_rate_limit(self, async_client, test_user):
        """Test video creation rate limiting"""
        video_data = {
            "title": "Test Video",
            "prompt": "A test prompt",
            "model": "veo-2",
            "resolution": "720p",
            "credit_cost": 1000
        }

        # Mock rate limiter to trigger 429
        with patch('app.api.v1.videos.VideoService') as mock_service:
            from app.core.exceptions import RateLimitExceeded
            mock_service.return_value.create_video = AsyncMock(
                side_effect=RateLimitExceeded("Rate limit exceeded")
            )

            response = await async_client.post(
                "/api/v1/videos",
                json=video_data,
                headers={"Authorization": f"Bearer {test_user.token}"}
            )

        assert response.status_code == 429


class TestGetVideo:
    """Test GET /api/v1/videos/{video_id} endpoint"""

    @pytest.mark.asyncio
    async def test_get_video_valid(self, async_client, test_user):
        """Test successful video retrieval"""
        video_id = uuid4()

        with patch('app.api.v1.videos.VideoService') as mock_service:
            mock_video_response = {
                "id": str(video_id),
                "user_id": str(test_user.id),
                "title": "Test Video",
                "prompt": "Test prompt",
                "model": "veo-2",
                "resolution": "720p",
                "status": "completed",
                "s3_key": f"videos/{video_id}.mp4",
                "credit_cost": 1000,
                "created_at": "2025-12-10T10:00:00Z"
            }
            mock_service.return_value.get_video = AsyncMock(return_value=mock_video_response)

            response = await async_client.get(
                f"/api/v1/videos/{video_id}",
                headers={"Authorization": f"Bearer {test_user.token}"}
            )

        assert response.status_code == 200
        data = response.json()
        assert data["id"] == str(video_id)
        assert data["title"] == "Test Video"
        assert data["status"] == "completed"

    @pytest.mark.asyncio
    async def test_get_video_not_found(self, async_client, test_user):
        """Test get video with non-existent ID"""
        video_id = uuid4()

        with patch('app.api.v1.videos.VideoService') as mock_service:
            from app.core.exceptions import VideoNotFound
            mock_service.return_value.get_video = AsyncMock(
                side_effect=VideoNotFound(f"Video {video_id} not found")
            )

            response = await async_client.get(
                f"/api/v1/videos/{video_id}",
                headers={"Authorization": f"Bearer {test_user.token}"}
            )

        assert response.status_code == 404
        data = response.json()
        assert "not found" in data["message"].lower()

    @pytest.mark.asyncio
    async def test_get_video_unauthorized(self, async_client):
        """Test get video without authentication"""
        video_id = uuid4()

        response = await async_client.get(f"/api/v1/videos/{video_id}")

        # HTTPBearer returns 403 when no credentials provided
        assert response.status_code == 403


class TestListVideos:
    """Test GET /api/v1/videos endpoint"""

    @pytest.mark.asyncio
    async def test_list_videos_valid(self, async_client, test_user):
        """Test successful video list retrieval"""
        with patch('app.api.v1.videos.VideoService') as mock_service:
            mock_list_response = {
                "videos": [
                    {
                        "id": str(uuid4()),
                        "user_id": str(test_user.id),
                        "title": "Video 1",
                        "prompt": "Prompt 1",
                        "model": "veo-2",
                        "resolution": "720p",
                        "status": "completed",
                        "s3_key": "videos/video1.mp4",
                        "credit_cost": 1000,
                        "created_at": "2025-12-10T10:00:00Z"
                    },
                    {
                        "id": str(uuid4()),
                        "user_id": str(test_user.id),
                        "title": "Video 2",
                        "prompt": "Prompt 2",
                        "model": "veo-2",
                        "resolution": "1080p",
                        "status": "pending",
                        "s3_key": None,
                        "credit_cost": 1500,
                        "created_at": "2025-12-10T11:00:00Z"
                    }
                ],
                "total": 2,
                "page": 1,
                "page_size": 20
            }
            mock_service.return_value.list_videos = AsyncMock(return_value=mock_list_response)

            response = await async_client.get(
                "/api/v1/videos",
                headers={"Authorization": f"Bearer {test_user.token}"}
            )

        assert response.status_code == 200
        data = response.json()
        assert len(data["videos"]) == 2
        assert data["total"] == 2
        assert data["page"] == 1

    @pytest.mark.asyncio
    async def test_list_videos_pagination(self, async_client, test_user):
        """Test video list pagination"""
        with patch('app.api.v1.videos.VideoService') as mock_service:
            mock_list_response = {
                "videos": [],
                "total": 0,
                "page": 2,
                "page_size": 10
            }
            mock_service.return_value.list_videos = AsyncMock(return_value=mock_list_response)

            response = await async_client.get(
                "/api/v1/videos?page=2&limit=10",
                headers={"Authorization": f"Bearer {test_user.token}"}
            )

        assert response.status_code == 200
        data = response.json()
        assert data["page"] == 2
        assert data["page_size"] == 10
        assert data["total"] == 0


class TestCancelVideo:
    """Test DELETE /api/v1/videos/{video_id} endpoint"""

    @pytest.mark.asyncio
    async def test_cancel_video_valid(self, async_client, test_user):
        """Test successful video cancellation"""
        video_id = uuid4()

        with patch('app.api.v1.videos.VideoService') as mock_service:
            mock_video_response = {
                "id": str(video_id),
                "user_id": str(test_user.id),
                "title": "Test Video",
                "prompt": "Test prompt",
                "model": "veo-2",
                "resolution": "720p",
                "status": "cancelled",  # Changed to cancelled
                "s3_key": None,
                "credit_cost": 1000,
                "created_at": "2025-12-10T10:00:00Z"
            }
            mock_service.return_value.cancel_video = AsyncMock(return_value=mock_video_response)

            response = await async_client.delete(
                f"/api/v1/videos/{video_id}",
                headers={"Authorization": f"Bearer {test_user.token}"}
            )

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "cancelled"

    @pytest.mark.asyncio
    async def test_cancel_video_invalid_state(self, async_client, test_user):
        """Test cancel video in invalid state (e.g., already completed)"""
        video_id = uuid4()

        with patch('app.api.v1.videos.VideoService') as mock_service:
            from app.core.exceptions import BadRequest
            mock_service.return_value.cancel_video = AsyncMock(
                side_effect=BadRequest("Cannot cancel video in completed state")
            )

            response = await async_client.delete(
                f"/api/v1/videos/{video_id}",
                headers={"Authorization": f"Bearer {test_user.token}"}
            )

        assert response.status_code == 400
        data = response.json()
        assert "cannot cancel" in data["message"].lower() or "state" in data["message"].lower()
