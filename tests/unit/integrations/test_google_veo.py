"""Tests for Google Veo API client.

Test coverage:
- Client initialization
- Video generation job submission
- Job status polling
- Video download
- Error handling
- Retry logic
"""

import pytest
import asyncio
from uuid import uuid4
from unittest.mock import AsyncMock, Mock, patch, MagicMock

import httpx

from app.integrations.google_veo import GoogleVeoClient
from app.core.exceptions import VeoAPIError


@pytest.fixture
def mock_settings():
    """Mock settings for tests."""
    with patch("app.integrations.google_veo.settings") as mock:
        mock.GOOGLE_VEO_API_KEY = "test-api-key"
        mock.GOOGLE_VEO_BASE_URL = "https://api.veo.google.com"
        yield mock


@pytest.fixture
def client(mock_settings):
    """Create test client."""
    return GoogleVeoClient()


@pytest.mark.asyncio
class TestGoogleVeoClientInit:
    """Test client initialization."""

    async def test_init_with_defaults(self, mock_settings):
        """Test initialization with default settings."""
        client = GoogleVeoClient()
        assert client.api_key == "test-api-key"
        assert client.base_url == "https://api.veo.google.com"
        assert client.timeout == 30.0
        assert client.max_retries == 3

    async def test_init_with_custom_values(self):
        """Test initialization with custom values."""
        client = GoogleVeoClient(
            api_key="custom-key", base_url="https://custom.url", timeout=60.0, max_retries=5
        )
        assert client.api_key == "custom-key"
        assert client.base_url == "https://custom.url"
        assert client.timeout == 60.0
        assert client.max_retries == 5

    async def test_init_without_api_key(self, mock_settings):
        """Test initialization fails without API key."""
        mock_settings.GOOGLE_VEO_API_KEY = None
        with pytest.raises(ValueError, match="API key is required"):
            GoogleVeoClient()

    async def test_init_without_base_url(self, mock_settings):
        """Test initialization fails without base URL."""
        mock_settings.GOOGLE_VEO_BASE_URL = None
        with pytest.raises(ValueError, match="base URL is required"):
            GoogleVeoClient()


@pytest.mark.asyncio
class TestGenerateVideo:
    """Test video generation job submission."""

    async def test_generate_video_success(self, client):
        """Test successful video generation submission."""
        video_id = uuid4()
        mock_response = {
            "request_id": "req_123",
            "status": "pending",
            "reference_id": str(video_id),
        }

        with patch.object(client, "_make_request", return_value=mock_response) as mock_req:
            result = await client.generate_video(
                video_id=video_id, prompt="A beautiful sunset", model="veo-2", resolution="1080p"
            )

            assert result == mock_response
            assert mock_req.call_count == 1
            call_args = mock_req.call_args
            assert call_args[1]["method"] == "POST"
            assert call_args[1]["endpoint"] == "/v1/videos/generate"
            assert call_args[1]["json"]["prompt"] == "A beautiful sunset"
            assert call_args[1]["json"]["model"] == "veo-2"

    async def test_generate_video_with_custom_params(self, client):
        """Test video generation with custom parameters."""
        video_id = uuid4()
        mock_response = {"request_id": "req_456", "status": "pending"}

        with patch.object(client, "_make_request", return_value=mock_response):
            result = await client.generate_video(
                video_id=video_id,
                prompt="Custom prompt",
                model="veo-1",
                resolution="720p",
                duration_seconds=15,
            )

            assert result["request_id"] == "req_456"

    async def test_generate_video_api_error(self, client):
        """Test video generation with API error."""
        with patch.object(client, "_make_request", side_effect=VeoAPIError("API error")):
            with pytest.raises(VeoAPIError):
                await client.generate_video(video_id=uuid4(), prompt="Test prompt")


@pytest.mark.asyncio
class TestGetJobStatus:
    """Test job status polling."""

    async def test_get_job_status_success(self, client):
        """Test successful job status check."""
        mock_response = {"request_id": "req_123", "status": "processing", "progress": 50}

        with patch.object(client, "_make_request", return_value=mock_response) as mock_req:
            result = await client.get_job_status("req_123")

            assert result == mock_response
            assert mock_req.call_count == 1
            call_args = mock_req.call_args
            assert call_args[1]["method"] == "GET"
            assert "req_123" in call_args[1]["endpoint"]

    async def test_get_job_status_completed(self, client):
        """Test job status check for completed job."""
        mock_response = {
            "request_id": "req_123",
            "status": "completed",
            "download_url": "https://storage.googleapis.com/video.mp4",
        }

        with patch.object(client, "_make_request", return_value=mock_response):
            result = await client.get_job_status("req_123")

            assert result["status"] == "completed"
            assert "download_url" in result

    async def test_get_job_status_failed(self, client):
        """Test job status check for failed job."""
        mock_response = {"request_id": "req_123", "status": "failed", "error": "Generation failed"}

        with patch.object(client, "_make_request", return_value=mock_response):
            result = await client.get_job_status("req_123")

            assert result["status"] == "failed"
            assert result["error"] == "Generation failed"


@pytest.mark.asyncio
class TestDownloadVideo:
    """Test video download."""

    async def test_download_video_success(self, client):
        """Test successful video download."""
        mock_status = {
            "status": "completed",
            "download_url": "https://storage.googleapis.com/video.mp4",
        }
        video_bytes = b"fake video content"

        with patch.object(client, "get_job_status", return_value=mock_status):
            mock_response = Mock()
            mock_response.raise_for_status = Mock()
            mock_response.content = video_bytes

            mock_client_instance = MagicMock()
            mock_client_instance.get = AsyncMock(return_value=mock_response)
            mock_client_context = MagicMock()
            mock_client_context.__aenter__ = AsyncMock(return_value=mock_client_instance)
            mock_client_context.__aexit__ = AsyncMock(return_value=None)

            with patch("httpx.AsyncClient", return_value=mock_client_context):
                result = await client.download_video("req_123")
                assert result == video_bytes

    async def test_download_video_not_ready(self, client):
        """Test download when video not ready."""
        mock_status = {"status": "processing", "progress": 75}

        with patch.object(client, "get_job_status", return_value=mock_status):
            with pytest.raises(VeoAPIError, match="not ready"):
                await client.download_video("req_123")

    async def test_download_video_no_url(self, client):
        """Test download when no download URL."""
        mock_status = {
            "status": "completed"
            # Missing download_url
        }

        with patch.object(client, "get_job_status", return_value=mock_status):
            with pytest.raises(VeoAPIError, match="No download URL"):
                await client.download_video("req_123")

    async def test_download_video_http_error(self, client):
        """Test download with HTTP error."""
        mock_status = {
            "status": "completed",
            "download_url": "https://storage.googleapis.com/video.mp4",
        }

        with patch.object(client, "get_job_status", return_value=mock_status):
            mock_response = Mock()
            mock_response.status_code = 404
            mock_http_error = httpx.HTTPStatusError("404", request=Mock(), response=mock_response)
            mock_response.raise_for_status = Mock(side_effect=mock_http_error)

            mock_client_instance = MagicMock()
            mock_client_instance.get = AsyncMock(return_value=mock_response)
            mock_client_context = MagicMock()
            mock_client_context.__aenter__ = AsyncMock(return_value=mock_client_instance)
            mock_client_context.__aexit__ = AsyncMock(return_value=None)

            with patch("httpx.AsyncClient", return_value=mock_client_context):
                with pytest.raises(VeoAPIError):
                    await client.download_video("req_123")


@pytest.mark.asyncio
class TestPollUntilComplete:
    """Test polling until job completion."""

    async def test_poll_until_complete_success(self, client):
        """Test polling until job completes."""
        statuses = [
            {"status": "pending"},
            {"status": "processing", "progress": 50},
            {"status": "completed", "download_url": "https://video.mp4"},
        ]

        call_count = 0

        async def mock_status(request_id):
            nonlocal call_count
            result = statuses[call_count]
            call_count += 1
            return result

        with patch.object(client, "get_job_status", side_effect=mock_status):
            with patch("asyncio.sleep", return_value=None):
                result = await client.poll_until_complete(
                    "req_123", poll_interval=1.0, max_wait=60.0
                )

                assert result["status"] == "completed"

    async def test_poll_until_complete_timeout(self, client):
        """Test polling timeout."""
        with patch.object(client, "get_job_status", return_value={"status": "processing"}):
            with patch("asyncio.sleep", return_value=None):
                with pytest.raises(asyncio.TimeoutError):
                    await client.poll_until_complete("req_123", poll_interval=0.1, max_wait=0.01)

    async def test_poll_until_complete_failed(self, client):
        """Test polling when job fails."""
        with patch.object(
            client, "get_job_status", return_value={"status": "failed", "error": "Generation error"}
        ):
            with pytest.raises(VeoAPIError, match="Job failed"):
                await client.poll_until_complete("req_123")

    async def test_poll_until_complete_unknown_status(self, client):
        """Test polling with unknown status."""
        with patch.object(client, "get_job_status", return_value={"status": "unknown_status"}):
            with pytest.raises(VeoAPIError, match="Unknown job status"):
                await client.poll_until_complete("req_123")


@pytest.mark.asyncio
class TestMakeRequest:
    """Test HTTP request handling."""

    async def test_make_request_success(self, client):
        """Test successful HTTP request."""
        mock_response_data = {"result": "success"}
        mock_response = Mock()
        mock_response.json = Mock(return_value=mock_response_data)
        mock_response.raise_for_status = Mock()

        mock_client_instance = MagicMock()
        mock_client_instance.request = AsyncMock(return_value=mock_response)
        mock_client_context = MagicMock()
        mock_client_context.__aenter__ = AsyncMock(return_value=mock_client_instance)
        mock_client_context.__aexit__ = AsyncMock(return_value=None)

        with patch("httpx.AsyncClient", return_value=mock_client_context):
            result = await client._make_request("GET", "/test")
            assert result == mock_response_data

    async def test_make_request_http_status_error(self, client):
        """Test HTTP status error handling."""
        mock_response = Mock()
        mock_response.status_code = 500
        mock_response.text = "Internal Server Error"

        mock_http_error = httpx.HTTPStatusError("500", request=Mock(), response=mock_response)

        mock_client_instance = MagicMock()
        mock_client_instance.request = AsyncMock(side_effect=mock_http_error)
        mock_client_context = MagicMock()
        mock_client_context.__aenter__ = AsyncMock(return_value=mock_client_instance)
        mock_client_context.__aexit__ = AsyncMock(return_value=None)

        with patch("httpx.AsyncClient", return_value=mock_client_context):
            with pytest.raises(VeoAPIError, match="API request failed"):
                await client._make_request("GET", "/test")

    async def test_make_request_timeout(self, client):
        """Test timeout error handling."""
        mock_client_instance = MagicMock()
        mock_client_instance.request = AsyncMock(side_effect=httpx.TimeoutException("Timeout"))
        mock_client_context = MagicMock()
        mock_client_context.__aenter__ = AsyncMock(return_value=mock_client_instance)
        mock_client_context.__aexit__ = AsyncMock(return_value=None)

        with patch("httpx.AsyncClient", return_value=mock_client_context):
            with pytest.raises(VeoAPIError, match="timeout"):
                await client._make_request("GET", "/test")

    async def test_make_request_network_error(self, client):
        """Test network error handling."""
        mock_client_instance = MagicMock()
        mock_client_instance.request = AsyncMock(
            side_effect=httpx.NetworkError("Connection failed")
        )
        mock_client_context = MagicMock()
        mock_client_context.__aenter__ = AsyncMock(return_value=mock_client_instance)
        mock_client_context.__aexit__ = AsyncMock(return_value=None)

        with patch("httpx.AsyncClient", return_value=mock_client_context):
            with pytest.raises(VeoAPIError, match="Network error"):
                await client._make_request("GET", "/test")
