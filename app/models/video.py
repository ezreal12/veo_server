"""
VEO Server - Video Models

비디오 관련 SQLAlchemy ORM 모델
"""

from datetime import datetime
from sqlalchemy import Column, String, Text, Integer, Float, ForeignKey, DateTime, Enum, Boolean
from sqlalchemy.dialects.postgresql import JSON
from sqlalchemy.orm import relationship
import uuid
import enum

from app.core.database import Base
from app.models.types import GUID


class VideoStatus(str, enum.Enum):
    """비디오 상태 열거형"""
    DRAFT = "draft"
    QUEUED = "queued"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class VideoGenerationStatus(str, enum.Enum):
    """비디오 생성 작업 상태 열거형"""
    PENDING = "pending"
    PROCESSING = "processing"
    SUCCESS = "success"
    FAILED = "failed"


class VideoRenderingStatus(str, enum.Enum):
    """비디오 렌더링 상태 열거형"""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class VideoTemplate(Base):
    """비디오 템플릿 모델"""
    __tablename__ = "video_templates"

    id = Column(GUID, primary_key=True, default=uuid.uuid4)
    name = Column(String(255), nullable=False, index=True)
    description = Column(Text, nullable=True)
    thumbnail_url = Column(String(512), nullable=True)
    is_public = Column(Boolean, nullable=False, default=True)

    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at = Column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)

    # 관계
    videos = relationship("Video", back_populates="template", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<VideoTemplate(id={self.id}, name={self.name}, is_public={self.is_public})>"


class Video(Base):
    """생성된 비디오 모델"""
    __tablename__ = "videos"

    id = Column(GUID, primary_key=True, default=uuid.uuid4)
    user_id = Column(GUID, ForeignKey("users.id"), nullable=False)
    template_id = Column(GUID, ForeignKey("video_templates.id"), nullable=True)

    title = Column(String(255), nullable=False)
    prompt = Column(Text, nullable=False)

    duration = Column(Integer, nullable=False)  # 초 단위
    resolution = Column(String(50), nullable=False)  # "1080p", "720p", "4k"
    model = Column(String(50), nullable=False)  # "google-veo-2", "openai-sora"

    status = Column(Enum(VideoStatus), nullable=False, default=VideoStatus.DRAFT)
    video_metadata = Column(JSON, nullable=True)

    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at = Column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)

    # 관계
    user = relationship("User", back_populates="videos")
    template = relationship("VideoTemplate", back_populates="videos")
    generation = relationship(
        "VideoGeneration",
        uselist=False,
        back_populates="video",
        cascade="all, delete-orphan"
    )
    renderings = relationship(
        "VideoRendering",
        back_populates="video",
        cascade="all, delete-orphan"
    )

    def __repr__(self):
        return f"<Video(id={self.id}, title={self.title}, status={self.status})>"


class VideoGeneration(Base):
    """비디오 생성 작업 모델"""
    __tablename__ = "video_generations"

    id = Column(GUID, primary_key=True, default=uuid.uuid4)
    video_id = Column(GUID, ForeignKey("videos.id"), nullable=False, unique=True)

    status = Column(
        Enum(VideoGenerationStatus),
        nullable=False,
        default=VideoGenerationStatus.PENDING
    )
    generation_metadata = Column(JSON, nullable=True)

    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at = Column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)

    # 관계
    video = relationship("Video", back_populates="generation")

    def __repr__(self):
        return f"<VideoGeneration(id={self.id}, video_id={self.video_id}, status={self.status})>"


class VideoRendering(Base):
    """비디오 렌더링 상태 모델"""
    __tablename__ = "video_renderings"

    id = Column(GUID, primary_key=True, default=uuid.uuid4)
    video_id = Column(GUID, ForeignKey("videos.id"), nullable=False)

    format = Column(String(50), nullable=False)  # "mp4", "webm", "mov"
    status = Column(
        Enum(VideoRenderingStatus),
        nullable=False,
        default=VideoRenderingStatus.PENDING
    )
    progress = Column(Float, nullable=False, default=0.0)  # 0.0 ~ 100.0
    output_url = Column(String(512), nullable=True)

    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at = Column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)

    # 관계
    video = relationship("Video", back_populates="renderings")

    def __repr__(self):
        return f"<VideoRendering(id={self.id}, video_id={self.video_id}, format={self.format}, status={self.status}, progress={self.progress})>"
