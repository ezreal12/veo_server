"""Video, VideoJob, and VideoDownload models.

This module defines:
- Video: Video information and generation details
- VideoJob: External API job tracking for video generation
- VideoDownload: Download history and analytics
"""

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import BigInteger, Column, DateTime, Enum, ForeignKey, Index, Integer, String
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import relationship

from app.models.base import (
    BaseModel,
    VideoModel,
    VideoResolution,
    VideoStatus,
    VideoJobStatus,
    VideoDownloadStatus
)

if TYPE_CHECKING:
    from app.models.user import User


class Video(BaseModel):
    """Video information model.

    Stores video generation details, model settings, storage information,
    and usage statistics.
    """
    __tablename__ = "videos"

    # User relationship
    user_id = Column(PG_UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)

    # Video information
    title = Column(String(255), nullable=False)
    description = Column(String(2048), nullable=True)
    prompt = Column(String(2048), nullable=False)

    # Model information
    model = Column(Enum(VideoModel), default=VideoModel.VEO_2, nullable=False)
    resolution = Column(Enum(VideoResolution), default=VideoResolution.P720, nullable=False)
    duration_seconds = Column(Integer, nullable=False)
    fps = Column(Integer, default=24, nullable=False)

    # Storage information
    s3_key = Column(String(512), nullable=True)
    s3_url = Column(String(2048), nullable=True)
    file_size_bytes = Column(BigInteger, nullable=True)

    # Status (Enum based)
    status = Column(Enum(VideoStatus), default=VideoStatus.PENDING, nullable=False)
    error_message = Column(String(512), nullable=True)

    # Credit information
    credit_cost = Column(BigInteger, nullable=False)

    # Statistics
    download_count = Column(Integer, default=0, nullable=False)
    view_count = Column(Integer, default=0, nullable=False)

    # Relationships (TYPE_CHECKING)
    # user = relationship("User", back_populates="videos")
    # video_jobs = relationship("VideoJob", back_populates="video", cascade="all, delete-orphan")
    # video_downloads = relationship("VideoDownload", back_populates="video", cascade="all, delete-orphan")

    __table_args__ = (
        Index("idx_videos_user_id", "user_id"),
        Index("idx_videos_status", "status"),
        Index("idx_videos_model", "model"),
        Index("idx_videos_created_at", "created_at"),
    )


class VideoJob(BaseModel):
    """Video job tracking model.

    Tracks external Veo API job status, progress, and retry information
    for video generation operations.
    """
    __tablename__ = "video_jobs"

    # FK: Video
    video_id = Column(PG_UUID(as_uuid=True), ForeignKey("videos.id"), nullable=False)

    # External API information
    veo_api_request_id = Column(String(128), unique=True, nullable=False)
    veo_operation_name = Column(String(256), nullable=True)

    # Job status (Enum based)
    job_status = Column(Enum(VideoJobStatus), default=VideoJobStatus.PENDING, nullable=False)

    # Job progress information
    progress_percentage = Column(Integer, default=0, nullable=False)
    estimated_completion_at = Column(DateTime(timezone=True), nullable=True)

    # Result information
    completed_at = Column(DateTime(timezone=True), nullable=True)
    failure_reason = Column(String(512), nullable=True)

    # Retry information
    retry_count = Column(Integer, default=0, nullable=False)
    last_retry_at = Column(DateTime(timezone=True), nullable=True)

    # Relationships (TYPE_CHECKING)
    # video = relationship("Video", back_populates="video_jobs")

    __table_args__ = (
        Index("idx_video_jobs_video_id", "video_id"),
        Index("idx_video_jobs_status", "job_status"),
        Index("idx_video_jobs_created_at", "created_at"),
    )


class VideoDownload(BaseModel):
    """Video download tracking model.

    Tracks download history, IP addresses, user agents,
    and download statistics for analytics.
    """
    __tablename__ = "video_downloads"

    # FK: Video, User
    video_id = Column(PG_UUID(as_uuid=True), ForeignKey("videos.id"), nullable=False)
    user_id = Column(PG_UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)

    # Download information
    download_url = Column(String(2048), nullable=False)
    ip_address = Column(String(45), nullable=True)
    user_agent = Column(String(512), nullable=True)

    # Download status (Enum based)
    status = Column(Enum(VideoDownloadStatus), default=VideoDownloadStatus.REQUESTED, nullable=False)

    # Download result
    bytes_downloaded = Column(BigInteger, default=0, nullable=False)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    download_duration_seconds = Column(Integer, nullable=True)

    # Relationships (TYPE_CHECKING)
    # video = relationship("Video", back_populates="video_downloads")
    # user = relationship("User", back_populates="video_downloads")

    __table_args__ = (
        Index("idx_video_downloads_video_id", "video_id"),
        Index("idx_video_downloads_user_id", "user_id"),
        Index("idx_video_downloads_status", "status"),
        Index("idx_video_downloads_created_at", "created_at"),
    )
