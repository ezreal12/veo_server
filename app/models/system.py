"""
VEO Server - System Models

System management models:
- AdminAction: Administrator actions tracking
- APIKey: API key management
- WebhookEvent: Webhook event queue
- SystemConfig: System configuration
- FeatureFlag: Feature flag management
"""

from datetime import datetime, timezone
from uuid import UUID, uuid4
import enum
from sqlalchemy import (
    Column,
    String,
    Boolean,
    Integer,
    DateTime,
    ForeignKey,
    JSON,
    Text,
    Enum,
)
from sqlalchemy.orm import relationship

from app.core.database import Base
from app.models.types import GUID


class WebhookEventStatus(str, enum.Enum):
    """Webhook event status enumeration."""

    PENDING = "PENDING"
    SENT = "SENT"
    FAILED = "FAILED"


class AdminAction(Base):
    """Administrator action tracking model.

    Tracks administrative actions for audit purposes.
    """

    __tablename__ = "admin_actions"

    # Primary key
    id = Column(GUID, primary_key=True, default=uuid4, index=True)

    # Foreign keys
    admin_id = Column(
        GUID,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # Action details
    action_type = Column(String(50), nullable=False, index=True)
    target_resource = Column(String(50), nullable=False)
    target_id = Column(GUID, nullable=False)
    reason = Column(Text, nullable=True)

    # Timestamps
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)

    def __repr__(self) -> str:
        return (
            f"<AdminAction(id={self.id}, "
            f"admin_id={self.admin_id}, "
            f"action_type={self.action_type}, "
            f"target_resource={self.target_resource})>"
        )


class APIKey(Base):
    """API key management model.

    Manages user API keys for external access.
    """

    __tablename__ = "api_keys"

    # Primary key
    id = Column(GUID, primary_key=True, default=uuid4, index=True)

    # Foreign keys
    user_id = Column(
        GUID,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # Key details
    key_hash = Column(String(255), nullable=False, unique=True, index=True)
    name = Column(String(100), nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)

    # Timestamps
    last_used_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)

    def __repr__(self) -> str:
        return (
            f"<APIKey(id={self.id}, "
            f"user_id={self.user_id}, "
            f"name={self.name}, "
            f"is_active={self.is_active})>"
        )


class WebhookEvent(Base):
    """Webhook event queue model.

    Manages webhook events for external integrations.
    """

    __tablename__ = "webhook_events"

    # Primary key
    id = Column(GUID, primary_key=True, default=uuid4, index=True)

    # Event details
    event_type = Column(String(100), nullable=False, index=True)
    payload = Column(JSON, nullable=False)
    status = Column(Enum(WebhookEventStatus), default=WebhookEventStatus.PENDING, nullable=False, index=True)
    retries = Column(Integer, default=0, nullable=False)

    # Timestamps
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)

    def __repr__(self) -> str:
        return (
            f"<WebhookEvent(id={self.id}, "
            f"event_type={self.event_type}, "
            f"status={self.status}, "
            f"retries={self.retries})>"
        )


class SystemConfig(Base):
    """System configuration model.

    Stores system-wide configuration settings as key-value pairs.
    """

    __tablename__ = "system_configs"

    # Primary key
    id = Column(GUID, primary_key=True, default=uuid4, index=True)

    # Configuration details
    key = Column(String(100), unique=True, nullable=False, index=True)
    value = Column(JSON, nullable=False)
    description = Column(Text, nullable=True)

    # Timestamps
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False, onupdate=lambda: datetime.now(timezone.utc))

    def __repr__(self) -> str:
        return f"<SystemConfig(id={self.id}, key={self.key})>"


class FeatureFlag(Base):
    """Feature flag model.

    Manages feature toggles for gradual rollout and A/B testing.
    """

    __tablename__ = "feature_flags"

    # Primary key
    id = Column(GUID, primary_key=True, default=uuid4, index=True)

    # Flag details
    name = Column(String(100), unique=True, nullable=False, index=True)
    enabled = Column(Boolean, default=False, nullable=False)
    description = Column(Text, nullable=True)

    # Timestamps
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False, onupdate=lambda: datetime.now(timezone.utc))

    def __repr__(self) -> str:
        return f"<FeatureFlag(id={self.id}, name={self.name}, enabled={self.enabled})>"
