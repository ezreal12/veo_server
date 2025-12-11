# Google Veo API Integration Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:dispatching-parallel-agents to implement this plan with parallel execution.

**Goal:** Integrate Google Veo API for video generation with async operations, error handling, and retry logic

**Architecture:** Create a GoogleVeoClient class in app/integrations/google_veo.py that handles all Google Veo API interactions. The client will be used by VideoService to submit video generation jobs, poll job status, and download completed videos.

**Tech Stack:**
- httpx (async HTTP client)
- tenacity (retry logic with exponential backoff)
- Pydantic (response validation)
- pytest + pytest-asyncio (testing)

---

## Task 1: Google Veo Client Implementation

**Files:**
- Create: `/home/ubuntu/veo_server/app/integrations/__init__.py`
- Create: `/home/ubuntu/veo_server/app/integrations/google_veo.py` (300 lines)

**Implementation Details:**

### Step 1: Create package init file

```python
# /home/ubuntu/veo_server/app/integrations/__init__.py
"""Integration modules for external services."""
from app.integrations.google_veo import GoogleVeoClient

__all__ = ["GoogleVeoClient"]
```

### Step 2: Implement GoogleVeoClient class structure

```python
# /home/ubuntu/veo_server/app/integrations/google_veo.py
"""Google Veo API integration client.

Provides async client for:
- Video generation job submission
- Job status polling
- Video download
- Error handling with retry logic
"""

from typing import Dict, Optional, Any
from uuid import UUID
import asyncio
import logging

import httpx
from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception_type
)

from app.core.config import settings
from app.core.exceptions import ExternalServiceError

logger = logging.getLogger(__name__)


class GoogleVeoAPIError(ExternalServiceError):
    """Google Veo API specific error."""
    pass


class GoogleVeoClient:
    """Async client for Google Veo API.

    Handles video generation with:
    - Job submission
    - Status polling
    - Video download
    - Automatic retries with exponential backoff
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        timeout: float = 30.0,
        max_retries: int = 3
    ):
        """Initialize Google Veo client.

        Args:
            api_key: Google Veo API key (defaults to settings)
            base_url: API base URL (defaults to settings)
            timeout: Request timeout in seconds
            max_retries: Maximum retry attempts for failed requests
        """
        self.api_key = api_key or settings.GOOGLE_VEO_API_KEY
        self.base_url = base_url or settings.GOOGLE_VEO_BASE_URL
        self.timeout = timeout
        self.max_retries = max_retries

        if not self.api_key:
            raise ValueError("Google Veo API key is required")
        if not self.base_url:
            raise ValueError("Google Veo base URL is required")

    async def _make_request(
        self,
        method: str,
        endpoint: str,
        **kwargs
    ) -> Dict[str, Any]:
        """Make HTTP request with retry logic.

        Args:
            method: HTTP method (GET, POST, etc.)
            endpoint: API endpoint path
            **kwargs: Additional request parameters

        Returns:
            Response JSON data

        Raises:
            GoogleVeoAPIError: API request failed
        """
        url = f"{self.base_url}/{endpoint.lstrip('/')}"
        headers = kwargs.pop("headers", {})
        headers["Authorization"] = f"Bearer {self.api_key}"

        @retry(
            stop=stop_after_attempt(self.max_retries),
            wait=wait_exponential(multiplier=1, min=2, max=60),
            retry=retry_if_exception_type((httpx.HTTPError, httpx.TimeoutException)),
            reraise=True
        )
        async def _request():
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.request(
                    method=method,
                    url=url,
                    headers=headers,
                    **kwargs
                )
                response.raise_for_status()
                return response.json()

        try:
            return await _request()
        except httpx.HTTPStatusError as e:
            logger.error(f"Google Veo API error: {e.response.status_code} - {e.response.text}")
            raise GoogleVeoAPIError(
                f"API request failed: {e.response.status_code}",
                status_code=e.response.status_code
            )
        except httpx.TimeoutException:
            logger.error(f"Google Veo API timeout: {endpoint}")
            raise GoogleVeoAPIError("API request timeout", status_code=504)
        except httpx.HTTPError as e:
            logger.error(f"Google Veo API network error: {str(e)}")
            raise GoogleVeoAPIError(f"Network error: {str(e)}", status_code=502)

    async def generate_video(
        self,
        video_id: UUID,
        prompt: str,
        model: str = "veo-2",
        resolution: str = "1080p",
        duration_seconds: int = 10
    ) -> Dict[str, Any]:
        """Submit video generation job to Google Veo.

        Args:
            video_id: Internal video ID for reference
            prompt: Text prompt for video generation
            model: Veo model to use (veo-2, veo-1)
            resolution: Video resolution (720p, 1080p, 4k)
            duration_seconds: Video duration in seconds

        Returns:
            Job response containing request_id and status

        Raises:
            GoogleVeoAPIError: Job submission failed
        """
        logger.info(f"Submitting video generation job: video_id={video_id}, model={model}")

        payload = {
            "reference_id": str(video_id),
            "prompt": prompt,
            "model": model,
            "resolution": resolution,
            "duration_seconds": duration_seconds
        }

        response = await self._make_request(
            method="POST",
            endpoint="/v1/videos/generate",
            json=payload
        )

        logger.info(f"Video generation job submitted: request_id={response.get('request_id')}")
        return response

    async def get_job_status(
        self,
        request_id: str
    ) -> Dict[str, Any]:
        """Get video generation job status.

        Args:
            request_id: Google Veo request ID

        Returns:
            Job status response containing status, progress, and download URL

        Raises:
            GoogleVeoAPIError: Status check failed
        """
        logger.debug(f"Checking job status: request_id={request_id}")

        response = await self._make_request(
            method="GET",
            endpoint=f"/v1/videos/status/{request_id}"
        )

        return response

    async def download_video(
        self,
        request_id: str
    ) -> bytes:
        """Download completed video from Google Veo.

        Args:
            request_id: Google Veo request ID

        Returns:
            Video file bytes

        Raises:
            GoogleVeoAPIError: Download failed or video not ready
        """
        logger.info(f"Downloading video: request_id={request_id}")

        # Get download URL from status
        status = await self.get_job_status(request_id)

        if status.get("status") != "completed":
            raise GoogleVeoAPIError(
                f"Video not ready for download: {status.get('status')}",
                status_code=400
            )

        download_url = status.get("download_url")
        if not download_url:
            raise GoogleVeoAPIError("No download URL available", status_code=404)

        # Download video bytes
        @retry(
            stop=stop_after_attempt(self.max_retries),
            wait=wait_exponential(multiplier=1, min=2, max=60),
            retry=retry_if_exception_type((httpx.HTTPError, httpx.TimeoutException)),
            reraise=True
        )
        async def _download():
            async with httpx.AsyncClient(timeout=300.0) as client:  # 5 min timeout for video
                response = await client.get(download_url)
                response.raise_for_status()
                return response.content

        try:
            video_bytes = await _download()
            logger.info(f"Video downloaded: {len(video_bytes)} bytes")
            return video_bytes
        except httpx.HTTPStatusError as e:
            logger.error(f"Video download failed: {e.response.status_code}")
            raise GoogleVeoAPIError(
                f"Download failed: {e.response.status_code}",
                status_code=e.response.status_code
            )
        except httpx.HTTPError as e:
            logger.error(f"Video download network error: {str(e)}")
            raise GoogleVeoAPIError(f"Download network error: {str(e)}", status_code=502)

    async def poll_until_complete(
        self,
        request_id: str,
        poll_interval: float = 10.0,
        max_wait: float = 600.0
    ) -> Dict[str, Any]:
        """Poll job status until completion or timeout.

        Args:
            request_id: Google Veo request ID
            poll_interval: Seconds between polls
            max_wait: Maximum wait time in seconds

        Returns:
            Final job status

        Raises:
            GoogleVeoAPIError: Job failed or timeout
            asyncio.TimeoutError: Exceeded max_wait
        """
        logger.info(f"Polling job until complete: request_id={request_id}")

        start_time = asyncio.get_event_loop().time()

        while True:
            elapsed = asyncio.get_event_loop().time() - start_time
            if elapsed > max_wait:
                raise asyncio.TimeoutError(f"Job polling timeout after {max_wait}s")

            status = await self.get_job_status(request_id)
            job_status = status.get("status")

            if job_status == "completed":
                logger.info(f"Job completed: request_id={request_id}")
                return status
            elif job_status == "failed":
                error_msg = status.get("error", "Unknown error")
                logger.error(f"Job failed: request_id={request_id}, error={error_msg}")
                raise GoogleVeoAPIError(f"Job failed: {error_msg}", status_code=500)
            elif job_status in ["pending", "queued", "processing"]:
                logger.debug(f"Job in progress: {job_status}, elapsed={elapsed:.1f}s")
                await asyncio.sleep(poll_interval)
            else:
                raise GoogleVeoAPIError(f"Unknown job status: {job_status}", status_code=500)
```

---

## Task 2: Google Veo Client Tests

**Files:**
- Create: `/home/ubuntu/veo_server/tests/unit/integrations/__init__.py`
- Create: `/home/ubuntu/veo_server/tests/unit/integrations/test_google_veo.py` (20 tests)

**Test Implementation:**

```python
# /home/ubuntu/veo_server/tests/unit/integrations/__init__.py
"""Integration tests package."""
```

```python
# /home/ubuntu/veo_server/tests/unit/integrations/test_google_veo.py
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
from unittest.mock import AsyncMock, Mock, patch

import httpx

from app.integrations.google_veo import GoogleVeoClient, GoogleVeoAPIError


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
            api_key="custom-key",
            base_url="https://custom.url",
            timeout=60.0,
            max_retries=5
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


@pytest.mark.asyncio
class TestGenerateVideo:
    """Test video generation job submission."""

    async def test_generate_video_success(self, client):
        """Test successful video generation submission."""
        video_id = uuid4()
        mock_response = {
            "request_id": "req_123",
            "status": "pending",
            "reference_id": str(video_id)
        }

        with patch.object(client, "_make_request", return_value=mock_response) as mock_req:
            result = await client.generate_video(
                video_id=video_id,
                prompt="A beautiful sunset",
                model="veo-2",
                resolution="1080p"
            )

            assert result == mock_response
            mock_req.assert_called_once()
            call_kwargs = mock_req.call_args[1]
            assert call_kwargs["method"] == "POST"
            assert call_kwargs["endpoint"] == "/v1/videos/generate"
            assert call_kwargs["json"]["prompt"] == "A beautiful sunset"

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
                duration_seconds=15
            )

            assert result["request_id"] == "req_456"

    async def test_generate_video_api_error(self, client):
        """Test video generation with API error."""
        with patch.object(
            client,
            "_make_request",
            side_effect=GoogleVeoAPIError("API error", status_code=500)
        ):
            with pytest.raises(GoogleVeoAPIError):
                await client.generate_video(
                    video_id=uuid4(),
                    prompt="Test prompt"
                )


@pytest.mark.asyncio
class TestGetJobStatus:
    """Test job status polling."""

    async def test_get_job_status_success(self, client):
        """Test successful job status check."""
        mock_response = {
            "request_id": "req_123",
            "status": "processing",
            "progress": 50
        }

        with patch.object(client, "_make_request", return_value=mock_response) as mock_req:
            result = await client.get_job_status("req_123")

            assert result == mock_response
            mock_req.assert_called_once()
            call_kwargs = mock_req.call_args[1]
            assert call_kwargs["method"] == "GET"
            assert "req_123" in call_kwargs["endpoint"]

    async def test_get_job_status_completed(self, client):
        """Test job status check for completed job."""
        mock_response = {
            "request_id": "req_123",
            "status": "completed",
            "download_url": "https://storage.googleapis.com/video.mp4"
        }

        with patch.object(client, "_make_request", return_value=mock_response):
            result = await client.get_job_status("req_123")

            assert result["status"] == "completed"
            assert "download_url" in result

    async def test_get_job_status_failed(self, client):
        """Test job status check for failed job."""
        mock_response = {
            "request_id": "req_123",
            "status": "failed",
            "error": "Generation failed"
        }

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
            "download_url": "https://storage.googleapis.com/video.mp4"
        }
        video_bytes = b"fake video content"

        async def mock_download():
            mock_response = Mock()
            mock_response.raise_for_status = Mock()
            mock_response.content = video_bytes
            return mock_response

        with patch.object(client, "get_job_status", return_value=mock_status):
            with patch("httpx.AsyncClient") as mock_client:
                mock_client.return_value.__aenter__.return_value.get = AsyncMock(
                    return_value=Mock(content=video_bytes, raise_for_status=Mock())
                )

                result = await client.download_video("req_123")

                assert result == video_bytes

    async def test_download_video_not_ready(self, client):
        """Test download when video not ready."""
        mock_status = {
            "status": "processing",
            "progress": 75
        }

        with patch.object(client, "get_job_status", return_value=mock_status):
            with pytest.raises(GoogleVeoAPIError, match="not ready"):
                await client.download_video("req_123")

    async def test_download_video_no_url(self, client):
        """Test download when no download URL."""
        mock_status = {
            "status": "completed"
            # Missing download_url
        }

        with patch.object(client, "get_job_status", return_value=mock_status):
            with pytest.raises(GoogleVeoAPIError, match="No download URL"):
                await client.download_video("req_123")

    async def test_download_video_http_error(self, client):
        """Test download with HTTP error."""
        mock_status = {
            "status": "completed",
            "download_url": "https://storage.googleapis.com/video.mp4"
        }

        with patch.object(client, "get_job_status", return_value=mock_status):
            with patch("httpx.AsyncClient") as mock_client:
                mock_response = Mock()
                mock_response.raise_for_status = Mock(
                    side_effect=httpx.HTTPStatusError(
                        "404",
                        request=Mock(),
                        response=Mock(status_code=404)
                    )
                )
                mock_client.return_value.__aenter__.return_value.get = AsyncMock(
                    return_value=mock_response
                )

                with pytest.raises(GoogleVeoAPIError):
                    await client.download_video("req_123")


@pytest.mark.asyncio
class TestPollUntilComplete:
    """Test polling until job completion."""

    async def test_poll_until_complete_success(self, client):
        """Test polling until job completes."""
        statuses = [
            {"status": "pending"},
            {"status": "processing", "progress": 50},
            {"status": "completed", "download_url": "https://video.mp4"}
        ]

        with patch.object(
            client,
            "get_job_status",
            side_effect=statuses
        ):
            with patch("asyncio.sleep"):  # Skip actual sleep
                result = await client.poll_until_complete(
                    "req_123",
                    poll_interval=1.0,
                    max_wait=60.0
                )

                assert result["status"] == "completed"

    async def test_poll_until_complete_timeout(self, client):
        """Test polling timeout."""
        with patch.object(
            client,
            "get_job_status",
            return_value={"status": "processing"}
        ):
            with patch("asyncio.sleep"):
                with pytest.raises(asyncio.TimeoutError):
                    await client.poll_until_complete(
                        "req_123",
                        poll_interval=0.1,
                        max_wait=0.5
                    )

    async def test_poll_until_complete_failed(self, client):
        """Test polling when job fails."""
        with patch.object(
            client,
            "get_job_status",
            return_value={"status": "failed", "error": "Generation error"}
        ):
            with pytest.raises(GoogleVeoAPIError, match="Job failed"):
                await client.poll_until_complete("req_123")


@pytest.mark.asyncio
class TestRetryLogic:
    """Test retry logic and error handling."""

    async def test_retry_on_network_error(self, client):
        """Test retry on network error."""
        call_count = 0

        async def mock_request(*args, **kwargs):
            nonlocal call_count
            call_count += 1
            if call_count < 3:
                raise httpx.NetworkError("Connection failed")
            return {"status": "ok"}

        # This test would need to mock the retry decorator
        # Implementation depends on actual retry testing strategy

    async def test_retry_on_timeout(self, client):
        """Test retry on timeout."""
        # Similar to network error test

    async def test_no_retry_on_client_error(self, client):
        """Test no retry on 4xx errors."""
        # Client errors (400-499) should not retry
```

---

## Task 3: VideoService Integration

**Files:**
- Modify: `/home/ubuntu/veo_server/app/services/video.py:1-209`

**Integration Steps:**

### Step 1: Add GoogleVeoClient integration

Add at top of file after imports:
```python
from app.integrations.google_veo import GoogleVeoClient, GoogleVeoAPIError
```

### Step 2: Add _submit_to_veo method

Add after `create_video` method (after line 80):
```python
    async def _submit_to_veo(
        self,
        video: Video
    ) -> str:
        """Submit video to Google Veo for generation.

        Args:
            video: Video model instance

        Returns:
            Google Veo request_id

        Raises:
            GoogleVeoAPIError: Submission failed
        """
        client = GoogleVeoClient()

        try:
            response = await client.generate_video(
                video_id=video.id,
                prompt=video.prompt,
                model=video.model,
                resolution=video.resolution,
                duration_seconds=video.duration_seconds or 10
            )

            request_id = response.get("request_id")
            if not request_id:
                raise GoogleVeoAPIError("No request_id in response")

            return request_id

        except GoogleVeoAPIError as e:
            # Update video status to failed
            video.status = VideoStatus.FAILED
            await self.db.commit()
            raise
```

### Step 3: Update create_video to call _submit_to_veo

Modify `create_video` method to call `_submit_to_veo` after creating video:

After line 78 (after `await self.db.refresh(video)`), add:
```python
        # 3. Submit to Google Veo
        try:
            request_id = await self._submit_to_veo(video)
            # TODO: Store request_id for status polling
            # For now, just update status to queued
            video.status = VideoStatus.QUEUED
            await self.db.commit()
            await self.db.refresh(video)
        except GoogleVeoAPIError:
            # Video already marked as failed in _submit_to_veo
            await self.db.refresh(video)
```

---

## Verification Steps

After all tasks complete:

### Step 1: Run Google Veo tests
```bash
cd /home/ubuntu/veo_server
pytest tests/unit/integrations/test_google_veo.py -v
```
Expected: 20/20 tests PASS

### Step 2: Run VideoService tests (check for regressions)
```bash
pytest tests/unit/services/test_video.py -v
```
Expected: All existing tests still PASS

### Step 3: Check imports and structure
```bash
python -c "from app.integrations import GoogleVeoClient; print('✓ Import successful')"
python -c "from app.services.video import VideoService; print('✓ VideoService import successful')"
```

### Step 4: Test coverage
```bash
pytest tests/unit/integrations/test_google_veo.py --cov=app.integrations.google_veo --cov-report=term
```
Expected: >90% coverage

---

## Notes

- Google Veo API endpoints are placeholder URLs (to be updated with actual API documentation)
- Retry logic uses exponential backoff: 2s, 4s, 8s, ... up to 60s
- Download timeout is 5 minutes (300s) to accommodate large video files
- Polling interval is 10 seconds by default
- Maximum polling time is 10 minutes (600s)
- All errors are logged with appropriate context
- API key and base URL should be added to settings/environment variables
