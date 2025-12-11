"""
Tests for Videos Router Endpoints

Complete test suite for 6 video endpoints with success/error cases
Minimum 18 test cases covering all scenarios
"""
import pytest
import pytest_asyncio
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession
from uuid import uuid4
from app.main import app
from app.models.user import User
from app.models.video import (
    Video,
    VideoGeneration,
    VideoRendering,
    VideoStatus,
    VideoGenerationStatus,
    VideoRenderingStatus
)
from app.core.security import create_access_token, hash_password
from app.core.database import get_db


@pytest_asyncio.fixture
async def test_client(db_session: AsyncSession):
    """Create test client with database session override"""
    async def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    async with AsyncClient(app=app, base_url="http://test") as client:
        yield client

    # Clean up
    app.dependency_overrides.clear()


@pytest_asyncio.fixture
async def test_user_with_token(db_session: AsyncSession):
    """Create test user with access token"""
    user = User(
        email="videouser@example.com",
        password_hash=hash_password("TestPass123"),
        is_active=True
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)

    # Create access token
    token = create_access_token(user_id=str(user.id))

    return {"user": user, "token": token}


class TestCreateVideo:
    """Tests for POST /videos/create endpoint"""

    @pytest.mark.asyncio
    async def test_create_video_success(
        self,
        test_client: AsyncClient,
        test_user_with_token: dict
    ):
        """Test successfully create a new video"""
        user = test_user_with_token["user"]
        token = test_user_with_token["token"]

        response = await test_client.post(
            "/videos/create",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "user_id": str(user.id),
                "title": "Test Video",
                "prompt": "A beautiful sunset over the ocean",
                "duration": 30,
                "resolution": "1080p",
                "model": "google_veo"
            }
        )

        assert response.status_code == 201
        data = response.json()
        assert "data" in data
        assert data["data"]["title"] == "Test Video"
        assert data["data"]["status"] == "draft"
        assert data["data"]["user_id"] == str(user.id)
        assert "id" in data["data"]

    @pytest.mark.asyncio
    async def test_create_video_no_token(self, test_client: AsyncClient):
        """Test create video fails without authentication token"""
        response = await test_client.post(
            "/videos/create",
            json={
                "user_id": str(uuid4()),
                "title": "Test",
                "prompt": "Test prompt",
                "duration": 30,
                "resolution": "1080p",
                "model": "google_veo"
            }
        )
        assert response.status_code == 403

    @pytest.mark.asyncio
    async def test_create_video_invalid_user(
        self,
        test_client: AsyncClient,
        test_user_with_token: dict
    ):
        """Test create video fails with non-existent user"""
        token = test_user_with_token["token"]
        fake_user_id = str(uuid4())

        response = await test_client.post(
            "/videos/create",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "user_id": fake_user_id,
                "title": "Test",
                "prompt": "Test prompt",
                "duration": 30,
                "resolution": "1080p",
                "model": "google_veo"
            }
        )
        assert response.status_code == 404
        data = response.json()
        assert "error" in data
        assert data["error"]["code"] == "USER_NOT_FOUND"

    @pytest.mark.asyncio
    async def test_create_video_invalid_duration(
        self,
        test_client: AsyncClient,
        test_user_with_token: dict
    ):
        """Test create video fails with invalid duration"""
        user = test_user_with_token["user"]
        token = test_user_with_token["token"]

        response = await test_client.post(
            "/videos/create",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "user_id": str(user.id),
                "title": "Test",
                "prompt": "Test prompt",
                "duration": 500,  # Exceeds max 300
                "resolution": "1080p",
                "model": "google_veo"
            }
        )
        assert response.status_code == 422  # Validation error


class TestStartVideoGeneration:
    """Tests for POST /videos/{video_id}/generate endpoint"""

    @pytest.mark.asyncio
    async def test_start_generation_success(
        self,
        test_client: AsyncClient,
        test_user_with_token: dict,
        db_session: AsyncSession
    ):
        """Test successfully start video generation"""
        user = test_user_with_token["user"]
        token = test_user_with_token["token"]

        # Create a video first
        video = Video(
            user_id=user.id,
            title="Test Video",
            prompt="Test prompt",
            duration=30,
            resolution="1080p",
            model="google_veo",
            status=VideoStatus.DRAFT
        )
        db_session.add(video)
        await db_session.commit()
        await db_session.refresh(video)

        response = await test_client.post(
            f"/videos/{video.id}/generate",
            headers={"Authorization": f"Bearer {token}"}
        )

        assert response.status_code == 201
        data = response.json()
        assert "data" in data
        assert data["data"]["video_id"] == str(video.id)
        assert data["data"]["status"] == "pending"

    @pytest.mark.asyncio
    async def test_start_generation_video_not_found(
        self,
        test_client: AsyncClient,
        test_user_with_token: dict
    ):
        """Test start generation fails with non-existent video"""
        token = test_user_with_token["token"]
        fake_video_id = str(uuid4())

        response = await test_client.post(
            f"/videos/{fake_video_id}/generate",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 404
        data = response.json()
        assert "error" in data
        assert data["error"]["code"] == "VIDEO_NOT_FOUND"

    @pytest.mark.asyncio
    async def test_start_generation_no_token(self, test_client: AsyncClient):
        """Test start generation fails without authentication"""
        fake_video_id = str(uuid4())
        response = await test_client.post(f"/videos/{fake_video_id}/generate")
        assert response.status_code == 403

    @pytest.mark.asyncio
    async def test_start_generation_already_exists(
        self,
        test_client: AsyncClient,
        test_user_with_token: dict,
        db_session: AsyncSession
    ):
        """Test start generation returns existing generation if already started"""
        user = test_user_with_token["user"]
        token = test_user_with_token["token"]

        # Create video and generation
        video = Video(
            user_id=user.id,
            title="Test Video",
            prompt="Test prompt",
            duration=30,
            resolution="1080p",
            model="google_veo",
            status=VideoStatus.DRAFT
        )
        db_session.add(video)
        await db_session.commit()
        await db_session.refresh(video)

        generation = VideoGeneration(
            video_id=video.id,
            status=VideoGenerationStatus.PROCESSING
        )
        db_session.add(generation)
        await db_session.commit()
        await db_session.refresh(generation)

        # Try to start generation again
        response = await test_client.post(
            f"/videos/{video.id}/generate",
            headers={"Authorization": f"Bearer {token}"}
        )

        assert response.status_code == 201
        data = response.json()
        assert data["data"]["status"] == "processing"
        assert data["data"]["id"] == str(generation.id)


class TestGetGenerationStatus:
    """Tests for GET /videos/{video_id}/generation/status endpoint"""

    @pytest.mark.asyncio
    async def test_get_status_success(
        self,
        test_client: AsyncClient,
        test_user_with_token: dict,
        db_session: AsyncSession
    ):
        """Test successfully get generation status"""
        user = test_user_with_token["user"]
        token = test_user_with_token["token"]

        # Create video and generation
        video = Video(
            user_id=user.id,
            title="Test Video",
            prompt="Test prompt",
            duration=30,
            resolution="1080p",
            model="google_veo",
            status=VideoStatus.DRAFT
        )
        db_session.add(video)
        await db_session.commit()
        await db_session.refresh(video)

        generation = VideoGeneration(
            video_id=video.id,
            status=VideoGenerationStatus.PROCESSING
        )
        db_session.add(generation)
        await db_session.commit()
        await db_session.refresh(generation)

        response = await test_client.get(
            f"/videos/{video.id}/generation/status",
            headers={"Authorization": f"Bearer {token}"}
        )

        assert response.status_code == 200
        data = response.json()
        assert "data" in data
        assert data["data"]["status"] == "processing"
        assert data["data"]["video_id"] == str(video.id)

    @pytest.mark.asyncio
    async def test_get_status_not_found(
        self,
        test_client: AsyncClient,
        test_user_with_token: dict,
        db_session: AsyncSession
    ):
        """Test get status fails when generation doesn't exist"""
        user = test_user_with_token["user"]
        token = test_user_with_token["token"]

        # Create video without generation
        video = Video(
            user_id=user.id,
            title="Test Video",
            prompt="Test prompt",
            duration=30,
            resolution="1080p",
            model="google_veo",
            status=VideoStatus.DRAFT
        )
        db_session.add(video)
        await db_session.commit()
        await db_session.refresh(video)

        response = await test_client.get(
            f"/videos/{video.id}/generation/status",
            headers={"Authorization": f"Bearer {token}"}
        )

        assert response.status_code == 404
        data = response.json()
        assert "error" in data
        assert data["error"]["code"] == "NOT_FOUND"

    @pytest.mark.asyncio
    async def test_get_status_no_token(self, test_client: AsyncClient):
        """Test get status fails without authentication"""
        fake_video_id = str(uuid4())
        response = await test_client.get(
            f"/videos/{fake_video_id}/generation/status"
        )
        assert response.status_code == 403


class TestListUserVideos:
    """Tests for GET /videos endpoint"""

    @pytest.mark.asyncio
    async def test_list_videos_success(
        self,
        test_client: AsyncClient,
        test_user_with_token: dict,
        db_session: AsyncSession
    ):
        """Test successfully list user's videos"""
        user = test_user_with_token["user"]
        token = test_user_with_token["token"]

        # Create multiple videos
        for i in range(3):
            video = Video(
                user_id=user.id,
                title=f"Video {i}",
                prompt=f"Prompt {i}",
                duration=30,
                resolution="1080p",
                model="google_veo",
                status=VideoStatus.DRAFT
            )
            db_session.add(video)
        await db_session.commit()

        response = await test_client.get(
            "/videos",
            headers={"Authorization": f"Bearer {token}"}
        )

        assert response.status_code == 200
        data = response.json()
        assert "data" in data
        assert isinstance(data["data"], list)
        assert len(data["data"]) == 3

    @pytest.mark.asyncio
    async def test_list_videos_with_pagination(
        self,
        test_client: AsyncClient,
        test_user_with_token: dict,
        db_session: AsyncSession
    ):
        """Test list videos with pagination parameters"""
        user = test_user_with_token["user"]
        token = test_user_with_token["token"]

        # Create multiple videos
        for i in range(5):
            video = Video(
                user_id=user.id,
                title=f"Video {i}",
                prompt=f"Prompt {i}",
                duration=30,
                resolution="1080p",
                model="google_veo",
                status=VideoStatus.DRAFT
            )
            db_session.add(video)
        await db_session.commit()

        response = await test_client.get(
            "/videos?skip=1&limit=2",
            headers={"Authorization": f"Bearer {token}"}
        )

        assert response.status_code == 200
        data = response.json()
        assert len(data["data"]) == 2

    @pytest.mark.asyncio
    async def test_list_videos_empty(
        self,
        test_client: AsyncClient,
        test_user_with_token: dict
    ):
        """Test list videos returns empty list for new user"""
        token = test_user_with_token["token"]

        response = await test_client.get(
            "/videos",
            headers={"Authorization": f"Bearer {token}"}
        )

        assert response.status_code == 200
        data = response.json()
        assert "data" in data
        assert isinstance(data["data"], list)
        assert len(data["data"]) == 0

    @pytest.mark.asyncio
    async def test_list_videos_no_token(self, test_client: AsyncClient):
        """Test list videos fails without authentication"""
        response = await test_client.get("/videos")
        assert response.status_code == 403


class TestDeleteVideo:
    """Tests for DELETE /videos/{video_id} endpoint"""

    @pytest.mark.asyncio
    async def test_delete_video_success(
        self,
        test_client: AsyncClient,
        test_user_with_token: dict,
        db_session: AsyncSession
    ):
        """Test successfully delete a video"""
        user = test_user_with_token["user"]
        token = test_user_with_token["token"]

        # Create a video
        video = Video(
            user_id=user.id,
            title="Test Video",
            prompt="Test prompt",
            duration=30,
            resolution="1080p",
            model="google_veo",
            status=VideoStatus.DRAFT
        )
        db_session.add(video)
        await db_session.commit()
        await db_session.refresh(video)

        response = await test_client.delete(
            f"/videos/{video.id}",
            headers={"Authorization": f"Bearer {token}"}
        )

        assert response.status_code == 204

    @pytest.mark.asyncio
    async def test_delete_video_not_found(
        self,
        test_client: AsyncClient,
        test_user_with_token: dict
    ):
        """Test delete video fails with non-existent video"""
        token = test_user_with_token["token"]
        fake_video_id = str(uuid4())

        response = await test_client.delete(
            f"/videos/{fake_video_id}",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 404
        data = response.json()
        assert "error" in data
        assert data["error"]["code"] == "VIDEO_NOT_FOUND"

    @pytest.mark.asyncio
    async def test_delete_video_no_token(self, test_client: AsyncClient):
        """Test delete video fails without authentication"""
        fake_video_id = str(uuid4())
        response = await test_client.delete(f"/videos/{fake_video_id}")
        assert response.status_code == 403


class TestHandleRendering:
    """Tests for POST /videos/{video_id}/render endpoint"""

    @pytest.mark.asyncio
    async def test_handle_rendering_success(
        self,
        test_client: AsyncClient,
        test_user_with_token: dict,
        db_session: AsyncSession
    ):
        """Test successfully create/update video rendering"""
        user = test_user_with_token["user"]
        token = test_user_with_token["token"]

        # Create a video
        video = Video(
            user_id=user.id,
            title="Test Video",
            prompt="Test prompt",
            duration=30,
            resolution="1080p",
            model="google_veo",
            status=VideoStatus.DRAFT
        )
        db_session.add(video)
        await db_session.commit()
        await db_session.refresh(video)

        response = await test_client.post(
            f"/videos/{video.id}/render",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "format": "mp4",
                "status": "pending"
            }
        )

        assert response.status_code == 201
        data = response.json()
        assert "data" in data
        assert data["data"]["format"] == "mp4"
        assert data["data"]["status"] == "pending"
        assert data["data"]["video_id"] == str(video.id)

    @pytest.mark.asyncio
    async def test_handle_rendering_with_progress(
        self,
        test_client: AsyncClient,
        test_user_with_token: dict,
        db_session: AsyncSession
    ):
        """Test update rendering with progress"""
        user = test_user_with_token["user"]
        token = test_user_with_token["token"]

        # Create video and rendering
        video = Video(
            user_id=user.id,
            title="Test Video",
            prompt="Test prompt",
            duration=30,
            resolution="1080p",
            model="google_veo",
            status=VideoStatus.DRAFT
        )
        db_session.add(video)
        await db_session.commit()
        await db_session.refresh(video)

        rendering = VideoRendering(
            video_id=video.id,
            format="mp4",
            status=VideoRenderingStatus.PROCESSING,
            progress=0
        )
        db_session.add(rendering)
        await db_session.commit()

        # Update rendering progress
        response = await test_client.post(
            f"/videos/{video.id}/render",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "format": "mp4",
                "status": "processing",
                "progress": 50.0
            }
        )

        assert response.status_code == 201
        data = response.json()
        assert data["data"]["progress"] == 50

    @pytest.mark.asyncio
    async def test_handle_rendering_video_not_found(
        self,
        test_client: AsyncClient,
        test_user_with_token: dict
    ):
        """Test rendering fails with non-existent video"""
        token = test_user_with_token["token"]
        fake_video_id = str(uuid4())

        response = await test_client.post(
            f"/videos/{fake_video_id}/render",
            headers={"Authorization": f"Bearer {token}"},
            json={
                "format": "mp4",
                "status": "pending"
            }
        )
        assert response.status_code == 404
        data = response.json()
        assert "error" in data
        assert data["error"]["code"] == "VIDEO_NOT_FOUND"

    @pytest.mark.asyncio
    async def test_handle_rendering_no_token(self, test_client: AsyncClient):
        """Test rendering fails without authentication"""
        fake_video_id = str(uuid4())
        response = await test_client.post(
            f"/videos/{fake_video_id}/render",
            json={"format": "mp4", "status": "pending"}
        )
        assert response.status_code == 403
