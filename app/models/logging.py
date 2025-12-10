"""AuditLog and SystemEvent models for VEO Server.

This module provides:
- AuditLog: User action auditing and tracking
- SystemEvent: System-level event monitoring
"""
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, Column, DateTime, Enum, ForeignKey, Index, String
from sqlalchemy.dialects.postgresql import UUID as PG_UUID

from app.models.base import AuditAction, BaseModel, SystemEventSeverity

if TYPE_CHECKING:
    # Placeholder for future relationships
    pass


class AuditLog(BaseModel):
    """Audit log model for tracking user actions.

    Records all significant user actions for security, compliance, and debugging.
    Captures who did what, when, and the outcome.

    Attributes:
        user_id: UUID of the user who performed the action
        action: Type of action performed (login, payment, etc.)
        description: Human-readable description of the action
        resource_type: Type of resource affected (user, video, payment, etc.)
        resource_id: ID of the affected resource
        old_value: Previous value (JSON string)
        new_value: New value (JSON string)
        ip_address: Client IP address (IPv4 or IPv6)
        user_agent: Client user agent string
        status: Action result (success or failure)
        error_message: Error details if status is failure
    """
    __tablename__ = "audit_logs"

    # User relationship
    user_id = Column(PG_UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)

    # Action information
    action = Column(Enum(AuditAction), nullable=False)

    # Action details
    description = Column(String(512), nullable=True)
    resource_type = Column(String(50), nullable=True)
    resource_id = Column(String(128), nullable=True)

    # Change tracking
    old_value = Column(String(2048), nullable=True)
    new_value = Column(String(2048), nullable=True)

    # Client information
    ip_address = Column(String(45), nullable=True)
    user_agent = Column(String(512), nullable=True)

    # Result
    status = Column(String(50), nullable=False)
    error_message = Column(String(512), nullable=True)

    def __init__(self, **kwargs):
        """Initialize AuditLog with default status."""
        if 'status' not in kwargs:
            kwargs['status'] = 'success'
        super().__init__(**kwargs)

    # Relationships (TYPE_CHECKING)
    # user = relationship("User", back_populates="audit_logs")

    __table_args__ = (
        Index("idx_audit_logs_user_id", "user_id"),
        Index("idx_audit_logs_action", "action"),
        Index("idx_audit_logs_created_at", "created_at"),
    )


class SystemEvent(BaseModel):
    """System event model for monitoring and alerting.

    Records system-level events for monitoring, debugging, and incident response.
    Tracks event severity, acknowledgment, and resolution status.

    Attributes:
        event_type: Type of event (video_job_completed, payment_failed, etc.)
        severity: Event severity level (info, warning, error, critical)
        message: Human-readable event message
        details: Additional event details (JSON string)
        resource_type: Type of related resource (video, payment, etc.)
        resource_id: ID of related resource
        component: System component that generated the event
        acknowledged: Whether event has been acknowledged
        acknowledged_at: When event was acknowledged
        acknowledged_by: Who acknowledged the event
        resolved: Whether event has been resolved
        resolved_at: When event was resolved
        resolution_notes: Notes on how event was resolved
    """
    __tablename__ = "system_events"

    # Event information
    event_type = Column(String(100), nullable=False)
    severity = Column(Enum(SystemEventSeverity), nullable=False)

    # Details
    message = Column(String(512), nullable=False)
    details = Column(String(2048), nullable=True)

    # Related resource
    resource_type = Column(String(50), nullable=True)
    resource_id = Column(String(128), nullable=True)

    # Event tracking
    component = Column(String(100), nullable=True)

    # Acknowledgment status
    acknowledged = Column(Boolean, nullable=False)
    acknowledged_at = Column(DateTime(timezone=True), nullable=True)
    acknowledged_by = Column(String(100), nullable=True)

    # Resolution status
    resolved = Column(Boolean, nullable=False)
    resolved_at = Column(DateTime(timezone=True), nullable=True)
    resolution_notes = Column(String(512), nullable=True)

    def __init__(self, **kwargs):
        """Initialize SystemEvent with defaults."""
        if 'severity' not in kwargs:
            kwargs['severity'] = SystemEventSeverity.INFO
        if 'acknowledged' not in kwargs:
            kwargs['acknowledged'] = False
        if 'resolved' not in kwargs:
            kwargs['resolved'] = False
        super().__init__(**kwargs)

    # Relationships (TYPE_CHECKING)
    # (System events are not tied to specific users)

    __table_args__ = (
        Index("idx_system_events_type", "event_type"),
        Index("idx_system_events_severity", "severity"),
        Index("idx_system_events_created_at", "created_at"),
        Index("idx_system_events_status", "acknowledged"),
    )
