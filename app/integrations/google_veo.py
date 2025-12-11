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
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

from app.core.config import settings
from app.core.exceptions import VeoAPIError

logger = logging.getLogger(__name__)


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
        max_retries: int = 3,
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

    async def _make_request(self, method: str, endpoint: str, **kwargs) -> Dict[str, Any]:
        """Make HTTP request with retry logic.

        Args:
            method: HTTP method (GET, POST, etc.)
            endpoint: API endpoint path
            **kwargs: Additional request parameters

        Returns:
            Response JSON data

        Raises:
            VeoAPIError: API request failed
        """
        url = f"{self.base_url}/{endpoint.lstrip('/')}"
        headers = kwargs.pop("headers", {})
        headers["Authorization"] = f"Bearer {self.api_key}"

        @retry(
            stop=stop_after_attempt(self.max_retries),
            wait=wait_exponential(multiplier=1, min=2, max=60),
            retry=retry_if_exception_type((httpx.HTTPError, httpx.TimeoutException)),
            reraise=True,
        )
        async def _request():
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.request(method=method, url=url, headers=headers, **kwargs)
                response.raise_for_status()
                return response.json()

        try:
            return await _request()
        except httpx.HTTPStatusError as e:
            logger.error(
                f"Google Veo API error: {e.response.status_code} - {e.response.text}",
                extra={
                    "status_code": e.response.status_code,
                    "response_text": e.response.text,
                    "endpoint": endpoint,
                },
            )
            raise VeoAPIError(
                detail=f"API request failed: {e.response.status_code}", error_code="VEO_API_ERROR"
            )
        except httpx.TimeoutException:
            logger.error(
                f"Google Veo API timeout: {endpoint}",
                extra={"endpoint": endpoint, "timeout": self.timeout},
            )
            raise VeoAPIError(detail="API request timeout", error_code="VEO_API_TIMEOUT")
        except httpx.HTTPError as e:
            logger.error(
                f"Google Veo API network error: {str(e)}",
                extra={"error": str(e), "endpoint": endpoint},
            )
            raise VeoAPIError(detail=f"Network error: {str(e)}", error_code="VEO_API_NETWORK_ERROR")

    async def generate_video(
        self,
        video_id: UUID,
        prompt: str,
        model: str = "veo-2",
        resolution: str = "1080p",
        duration_seconds: int = 10,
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
            VeoAPIError: Job submission failed
        """
        logger.info(
            "Submitting video generation job",
            extra={
                "video_id": str(video_id),
                "model": model,
                "resolution": resolution,
                "duration": duration_seconds,
            },
        )

        payload = {
            "reference_id": str(video_id),
            "prompt": prompt,
            "model": model,
            "resolution": resolution,
            "duration_seconds": duration_seconds,
        }

        response = await self._make_request(
            method="POST", endpoint="/v1/videos/generate", json=payload
        )

        request_id = response.get("request_id")
        logger.info(
            "Video generation job submitted",
            extra={
                "video_id": str(video_id),
                "request_id": request_id,
                "status": response.get("status"),
            },
        )

        return response

    async def get_job_status(self, request_id: str) -> Dict[str, Any]:
        """Get video generation job status.

        Args:
            request_id: Google Veo request ID

        Returns:
            Job status response containing status, progress, and download URL

        Raises:
            VeoAPIError: Status check failed
        """
        logger.debug("Checking job status", extra={"request_id": request_id})

        response = await self._make_request(
            method="GET", endpoint=f"/v1/videos/status/{request_id}"
        )

        return response

    async def download_video(self, request_id: str) -> bytes:
        """Download completed video from Google Veo.

        Args:
            request_id: Google Veo request ID

        Returns:
            Video file bytes

        Raises:
            VeoAPIError: Download failed or video not ready
        """
        logger.info("Downloading video", extra={"request_id": request_id})

        # Get download URL from status
        status = await self.get_job_status(request_id)

        if status.get("status") != "completed":
            raise VeoAPIError(
                detail=f"Video not ready for download: {status.get('status')}",
                error_code="VIDEO_NOT_READY",
            )

        download_url = status.get("download_url")
        if not download_url:
            raise VeoAPIError(detail="No download URL available", error_code="NO_DOWNLOAD_URL")

        # Download video bytes with retry logic
        @retry(
            stop=stop_after_attempt(self.max_retries),
            wait=wait_exponential(multiplier=1, min=2, max=60),
            retry=retry_if_exception_type((httpx.HTTPError, httpx.TimeoutException)),
            reraise=True,
        )
        async def _download():
            async with httpx.AsyncClient(timeout=300.0) as client:  # 5 min timeout
                response = await client.get(download_url)
                response.raise_for_status()
                return response.content

        try:
            video_bytes = await _download()
            logger.info(
                "Video downloaded successfully",
                extra={"request_id": request_id, "size_bytes": len(video_bytes)},
            )
            return video_bytes
        except httpx.HTTPStatusError as e:
            logger.error(
                "Video download failed",
                extra={"request_id": request_id, "status_code": e.response.status_code},
            )
            raise VeoAPIError(
                detail=f"Download failed: {e.response.status_code}", error_code="DOWNLOAD_FAILED"
            )
        except httpx.HTTPError as e:
            logger.error(
                "Video download network error", extra={"request_id": request_id, "error": str(e)}
            )
            raise VeoAPIError(
                detail=f"Download network error: {str(e)}", error_code="DOWNLOAD_NETWORK_ERROR"
            )

    async def poll_until_complete(
        self, request_id: str, poll_interval: float = 10.0, max_wait: float = 600.0
    ) -> Dict[str, Any]:
        """Poll job status until completion or timeout.

        Args:
            request_id: Google Veo request ID
            poll_interval: Seconds between polls
            max_wait: Maximum wait time in seconds

        Returns:
            Final job status

        Raises:
            VeoAPIError: Job failed or timeout
            asyncio.TimeoutError: Exceeded max_wait
        """
        logger.info(
            "Polling job until complete",
            extra={"request_id": request_id, "poll_interval": poll_interval, "max_wait": max_wait},
        )

        start_time = asyncio.get_event_loop().time()

        while True:
            elapsed = asyncio.get_event_loop().time() - start_time
            if elapsed > max_wait:
                logger.error(
                    "Job polling timeout",
                    extra={"request_id": request_id, "elapsed": elapsed, "max_wait": max_wait},
                )
                raise asyncio.TimeoutError(f"Job polling timeout after {max_wait}s")

            status = await self.get_job_status(request_id)
            job_status = status.get("status")

            if job_status == "completed":
                logger.info("Job completed", extra={"request_id": request_id, "elapsed": elapsed})
                return status
            elif job_status == "failed":
                error_msg = status.get("error", "Unknown error")
                logger.error(
                    "Job failed",
                    extra={"request_id": request_id, "error": error_msg, "elapsed": elapsed},
                )
                raise VeoAPIError(detail=f"Job failed: {error_msg}", error_code="JOB_FAILED")
            elif job_status in ["pending", "queued", "processing"]:
                logger.debug(
                    "Job in progress",
                    extra={
                        "request_id": request_id,
                        "status": job_status,
                        "progress": status.get("progress"),
                        "elapsed": elapsed,
                    },
                )
                await asyncio.sleep(poll_interval)
            else:
                logger.error(
                    "Unknown job status", extra={"request_id": request_id, "status": job_status}
                )
                raise VeoAPIError(
                    detail=f"Unknown job status: {job_status}", error_code="UNKNOWN_STATUS"
                )
