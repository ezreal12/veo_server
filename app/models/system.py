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
from enum import Enum
from sqlalchemy import (
    Column,
    String,
    Boolean,
    Integer,
    DateTime,
    ForeignKey,
    JSON,
    Text,
)
from sqlalchemy.orm import relationship

from app.core.database import Base
from app.models.types import GUID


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
