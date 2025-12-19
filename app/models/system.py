"""
VEO Server - System Models

관리자 작업, 시스템 설정, Feature Flags 등 시스템 레벨 데이터 모델
"""

from datetime import datetime
from typing import Optional, Dict, Any
from uuid import UUID, uuid4

from sqlalchemy import Column, String, DateTime, ForeignKey, Text, JSON, Boolean, Index
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import relationship

from .base import Base


class AdminAction(Base):
    """
    Admin action log - 관리자의 모든 작업을 추적

    관리자가 수행한 작업(사용자 수정, 크레딧 조정 등)의 완전한 감사 로그
    """
    __tablename__ = "admin_actions"

    id = Column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4, index=True)
    admin_id = Column(PG_UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    action_type = Column(String(100), nullable=False, index=True)
    target_resource = Column(String(100), nullable=False)
    target_id = Column(PG_UUID(as_uuid=True), nullable=True, index=True)
    reason = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=datetime.utcnow, index=True)

    # Relationships
    admin = relationship("User", foreign_keys=[admin_id], back_populates="admin_actions")

    def __repr__(self) -> str:
        return f"<AdminAction(id={self.id}, admin_id={self.admin_id}, action_type={self.action_type})>"


class SystemConfig(Base):
    """
    System configuration - 시스템 설정값 저장

    API 키, Rate limit, 기능 설정 등의 Key-Value 구성 정보
    Phase 5 향후 구현용 (현재 스텁)
    """
    __tablename__ = "system_configs"

    id = Column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4, index=True)
    key = Column(String(255), nullable=False, unique=True, index=True)
    value = Column(JSON, nullable=False)
    description = Column(Text, nullable=True)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow, index=True)

    def __repr__(self) -> str:
        return f"<SystemConfig(id={self.id}, key={self.key})>"


class FeatureFlag(Base):
    """
    Feature flags - 기능 활성화/비활성화 제어

    특정 기능을 런타임에 on/off 할 수 있는 기능 토글
    Phase 5 향후 구현용 (현재 스텁)
    """
    __tablename__ = "feature_flags"

    id = Column(PG_UUID(as_uuid=True), primary_key=True, default=uuid4, index=True)
    name = Column(String(255), nullable=False, unique=True, index=True)
    enabled = Column(Boolean, nullable=False, default=False, index=True)
    description = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=datetime.utcnow, index=True)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow, index=True)

    def __repr__(self) -> str:
        return f"<FeatureFlag(id={self.id}, name={self.name}, enabled={self.enabled})>"


# Indexes
__indexes__ = [
    Index("ix_admin_actions_admin_id_created_at", "admin_id", "created_at"),
    Index("ix_admin_actions_action_type_created_at", "action_type", "created_at"),
]
