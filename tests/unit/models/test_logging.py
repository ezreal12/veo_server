"""Unit tests for AuditLog, SystemEvent, and RateLimitLog models.

This module tests:
- AuditLog model (user action auditing)
- SystemEvent model (system event monitoring)
- RateLimitLog model (API rate limiting tracking)
"""
from datetime import datetime, timezone
from uuid import UUID, uuid4

import pytest
from sqlalchemy import inspect

from app.models.base import AuditAction, SystemEventSeverity
from app.models.logging import AuditLog, RateLimitLog, SystemEvent


class TestAuditLogModel:
    """Test cases for AuditLog model."""

    def test_audit_log_creation_with_all_fields(self):
        """Test AuditLog creation with all fields populated."""
        user_id = uuid4()
        old_val = '{"credits": 100}'
        new_val = '{"credits": 90}'

        audit_log = AuditLog(
            user_id=user_id,
            action=AuditAction.CREDIT_DEDUCT,
            description="Credit deduction for video generation",
            resource_type="video",
            resource_id="video-123",
            old_value=old_val,
            new_value=new_val,
            ip_address="192.168.1.1",
            user_agent="Mozilla/5.0",
            status="success",
            error_message=None
        )

        assert audit_log.user_id == user_id
        assert audit_log.action == AuditAction.CREDIT_DEDUCT
        assert audit_log.description == "Credit deduction for video generation"
        assert audit_log.resource_type == "video"
        assert audit_log.resource_id == "video-123"
        assert audit_log.old_value == old_val
        assert audit_log.new_value == new_val
        assert audit_log.ip_address == "192.168.1.1"
        assert audit_log.user_agent == "Mozilla/5.0"
        assert audit_log.status == "success"
        assert audit_log.error_message is None

    def test_audit_log_creation_with_minimal_fields(self):
        """Test AuditLog creation with only required fields."""
        user_id = uuid4()

        audit_log = AuditLog(
            user_id=user_id,
            action=AuditAction.LOGIN
        )

        assert audit_log.user_id == user_id
        assert audit_log.action == AuditAction.LOGIN
        assert audit_log.description is None
        assert audit_log.resource_type is None
        assert audit_log.resource_id is None
        assert audit_log.old_value is None
        assert audit_log.new_value is None
        assert audit_log.ip_address is None
        assert audit_log.user_agent is None
        assert audit_log.status == "success"  # default
        assert audit_log.error_message is None

    def test_audit_log_action_enum_values(self):
        """Test that AuditLog can use all AuditAction enum values."""
        user_id = uuid4()

        # Test all 7 AuditAction values
        actions = [
            AuditAction.LOGIN,
            AuditAction.LOGOUT,
            AuditAction.CREDIT_DEDUCT,
            AuditAction.PAYMENT,
            AuditAction.ADMIN_ACTION,
            AuditAction.VIDEO_CREATE,
            AuditAction.VIDEO_CANCEL
        ]

        for action in actions:
            audit_log = AuditLog(user_id=user_id, action=action)
            assert audit_log.action == action

    def test_audit_log_user_id_is_uuid(self):
        """Test that user_id is stored as UUID."""
        user_id = uuid4()
        audit_log = AuditLog(user_id=user_id, action=AuditAction.LOGIN)

        assert isinstance(audit_log.user_id, UUID)
        assert audit_log.user_id == user_id

    def test_audit_log_default_status_success(self):
        """Test that default status is 'success'."""
        audit_log = AuditLog(
            user_id=uuid4(),
            action=AuditAction.LOGIN
        )

        assert audit_log.status == "success"

    def test_audit_log_status_values(self):
        """Test that AuditLog accepts 'success' and 'failure' status."""
        user_id = uuid4()

        # Test success status
        log_success = AuditLog(
            user_id=user_id,
            action=AuditAction.PAYMENT,
            status="success"
        )
        assert log_success.status == "success"

        # Test failure status
        log_failure = AuditLog(
            user_id=user_id,
            action=AuditAction.PAYMENT,
            status="failure",
            error_message="Payment gateway timeout"
        )
        assert log_failure.status == "failure"
        assert log_failure.error_message == "Payment gateway timeout"

    def test_audit_log_has_timestamps(self):
        """Test that AuditLog has created_at and updated_at from BaseModel."""
        audit_log = AuditLog(
            user_id=uuid4(),
            action=AuditAction.LOGIN
        )

        # Check that timestamp columns exist
        mapper = inspect(AuditLog)
        column_names = [col.name for col in mapper.columns]

        assert "created_at" in column_names
        assert "updated_at" in column_names

    def test_audit_log_optional_fields(self):
        """Test that optional fields can be None."""
        audit_log = AuditLog(
            user_id=uuid4(),
            action=AuditAction.LOGOUT,
            description=None,
            resource_type=None,
            resource_id=None,
            old_value=None,
            new_value=None,
            ip_address=None,
            user_agent=None,
            error_message=None
        )

        assert audit_log.description is None
        assert audit_log.resource_type is None
        assert audit_log.resource_id is None
        assert audit_log.old_value is None
        assert audit_log.new_value is None
        assert audit_log.ip_address is None
        assert audit_log.user_agent is None
        assert audit_log.error_message is None

    def test_audit_log_resource_tracking(self):
        """Test resource_type and resource_id for tracking related resources."""
        video_id = str(uuid4())
        audit_log = AuditLog(
            user_id=uuid4(),
            action=AuditAction.VIDEO_CREATE,
            resource_type="video",
            resource_id=video_id,
            description="Video creation initiated"
        )

        assert audit_log.resource_type == "video"
        assert audit_log.resource_id == video_id

    def test_audit_log_old_new_values(self):
        """Test old_value and new_value for tracking changes."""
        old_credits = '{"credits": 100, "reserved": 0}'
        new_credits = '{"credits": 90, "reserved": 10}'

        audit_log = AuditLog(
            user_id=uuid4(),
            action=AuditAction.CREDIT_DEDUCT,
            old_value=old_credits,
            new_value=new_credits,
            description="Reserved 10 credits for video job"
        )

        assert audit_log.old_value == old_credits
        assert audit_log.new_value == new_credits

    def test_audit_log_ip_address_optional(self):
        """Test that ip_address is optional and can store IPv4/IPv6."""
        # IPv4
        log_ipv4 = AuditLog(
            user_id=uuid4(),
            action=AuditAction.LOGIN,
            ip_address="192.168.1.1"
        )
        assert log_ipv4.ip_address == "192.168.1.1"

        # IPv6
        log_ipv6 = AuditLog(
            user_id=uuid4(),
            action=AuditAction.LOGIN,
            ip_address="2001:0db8:85a3:0000:0000:8a2e:0370:7334"
        )
        assert log_ipv6.ip_address == "2001:0db8:85a3:0000:0000:8a2e:0370:7334"

        # None
        log_no_ip = AuditLog(
            user_id=uuid4(),
            action=AuditAction.ADMIN_ACTION
        )
        assert log_no_ip.ip_address is None

    def test_audit_log_error_message_optional(self):
        """Test that error_message is optional and used for failure cases."""
        # Success case - no error message
        log_success = AuditLog(
            user_id=uuid4(),
            action=AuditAction.PAYMENT,
            status="success"
        )
        assert log_success.error_message is None

        # Failure case - with error message
        log_failure = AuditLog(
            user_id=uuid4(),
            action=AuditAction.PAYMENT,
            status="failure",
            error_message="Insufficient funds"
        )
        assert log_failure.error_message == "Insufficient funds"


class TestSystemEventModel:
    """Test cases for SystemEvent model."""

    def test_system_event_creation_with_all_fields(self):
        """Test SystemEvent creation with all fields populated."""
        event = SystemEvent(
            event_type="video_job_completed",
            severity=SystemEventSeverity.INFO,
            message="Video job completed successfully",
            details='{"job_id": "job-123", "duration": 45}',
            resource_type="video",
            resource_id="video-123",
            component="video_processor",
            acknowledged=True,
            acknowledged_at=datetime.now(timezone.utc),
            acknowledged_by="admin@example.com",
            resolved=True,
            resolved_at=datetime.now(timezone.utc),
            resolution_notes="No action required"
        )

        assert event.event_type == "video_job_completed"
        assert event.severity == SystemEventSeverity.INFO
        assert event.message == "Video job completed successfully"
        assert event.details == '{"job_id": "job-123", "duration": 45}'
        assert event.resource_type == "video"
        assert event.resource_id == "video-123"
        assert event.component == "video_processor"
        assert event.acknowledged is True
        assert event.acknowledged_at is not None
        assert event.acknowledged_by == "admin@example.com"
        assert event.resolved is True
        assert event.resolved_at is not None
        assert event.resolution_notes == "No action required"

    def test_system_event_creation_with_minimal_fields(self):
        """Test SystemEvent creation with only required fields."""
        event = SystemEvent(
            event_type="api_error",
            message="API endpoint returned 500"
        )

        assert event.event_type == "api_error"
        assert event.severity == SystemEventSeverity.INFO  # default
        assert event.message == "API endpoint returned 500"
        assert event.details is None
        assert event.resource_type is None
        assert event.resource_id is None
        assert event.component is None
        assert event.acknowledged is False  # default
        assert event.acknowledged_at is None
        assert event.acknowledged_by is None
        assert event.resolved is False  # default
        assert event.resolved_at is None
        assert event.resolution_notes is None

    def test_system_event_severity_enum_values(self):
        """Test that SystemEvent can use all SystemEventSeverity enum values."""
        # Test all 4 severity values
        severities = [
            SystemEventSeverity.INFO,
            SystemEventSeverity.WARNING,
            SystemEventSeverity.ERROR,
            SystemEventSeverity.CRITICAL
        ]

        for severity in severities:
            event = SystemEvent(
                event_type="test_event",
                severity=severity,
                message="Test message"
            )
            assert event.severity == severity

    def test_system_event_default_severity_info(self):
        """Test that default severity is INFO."""
        event = SystemEvent(
            event_type="test_event",
            message="Test message"
        )

        assert event.severity == SystemEventSeverity.INFO

    def test_system_event_default_acknowledged_false(self):
        """Test that default acknowledged is False."""
        event = SystemEvent(
            event_type="payment_failed",
            message="Payment processing failed"
        )

        assert event.acknowledged is False
        assert event.acknowledged_at is None
        assert event.acknowledged_by is None

    def test_system_event_default_resolved_false(self):
        """Test that default resolved is False."""
        event = SystemEvent(
            event_type="api_timeout",
            message="API request timed out"
        )

        assert event.resolved is False
        assert event.resolved_at is None
        assert event.resolution_notes is None

    def test_system_event_has_timestamps(self):
        """Test that SystemEvent has created_at and updated_at from BaseModel."""
        event = SystemEvent(
            event_type="test_event",
            message="Test message"
        )

        # Check that timestamp columns exist
        mapper = inspect(SystemEvent)
        column_names = [col.name for col in mapper.columns]

        assert "created_at" in column_names
        assert "updated_at" in column_names

    def test_system_event_acknowledged_tracking(self):
        """Test acknowledged, acknowledged_at, and acknowledged_by tracking."""
        ack_time = datetime.now(timezone.utc)

        event = SystemEvent(
            event_type="database_error",
            severity=SystemEventSeverity.ERROR,
            message="Database connection timeout",
            acknowledged=True,
            acknowledged_at=ack_time,
            acknowledged_by="ops-team@example.com"
        )

        assert event.acknowledged is True
        assert event.acknowledged_at == ack_time
        assert event.acknowledged_by == "ops-team@example.com"

    def test_system_event_resolved_tracking(self):
        """Test resolved, resolved_at, and resolution_notes tracking."""
        resolve_time = datetime.now(timezone.utc)

        event = SystemEvent(
            event_type="service_degradation",
            severity=SystemEventSeverity.WARNING,
            message="High API latency detected",
            resolved=True,
            resolved_at=resolve_time,
            resolution_notes="Restarted worker pool, latency normalized"
        )

        assert event.resolved is True
        assert event.resolved_at == resolve_time
        assert event.resolution_notes == "Restarted worker pool, latency normalized"

    def test_system_event_optional_fields(self):
        """Test that optional fields can be None."""
        event = SystemEvent(
            event_type="test_event",
            message="Test message",
            details=None,
            resource_type=None,
            resource_id=None,
            component=None,
            acknowledged_at=None,
            acknowledged_by=None,
            resolved_at=None,
            resolution_notes=None
        )

        assert event.details is None
        assert event.resource_type is None
        assert event.resource_id is None
        assert event.component is None
        assert event.acknowledged_at is None
        assert event.acknowledged_by is None
        assert event.resolved_at is None
        assert event.resolution_notes is None

    def test_system_event_resource_tracking(self):
        """Test resource_type and resource_id for tracking related resources."""
        payment_id = str(uuid4())

        event = SystemEvent(
            event_type="payment_failed",
            severity=SystemEventSeverity.ERROR,
            message="Payment processing failed",
            resource_type="payment",
            resource_id=payment_id,
            details='{"error": "gateway_timeout"}'
        )

        assert event.resource_type == "payment"
        assert event.resource_id == payment_id

    def test_system_event_acknowledged_at_and_resolved_at(self):
        """Test that acknowledged_at and resolved_at can store datetime values."""
        ack_time = datetime(2025, 1, 10, 10, 0, 0, tzinfo=timezone.utc)
        resolve_time = datetime(2025, 1, 10, 11, 0, 0, tzinfo=timezone.utc)

        event = SystemEvent(
            event_type="api_rate_limit",
            severity=SystemEventSeverity.WARNING,
            message="API rate limit exceeded",
            acknowledged=True,
            acknowledged_at=ack_time,
            acknowledged_by="monitoring@example.com",
            resolved=True,
            resolved_at=resolve_time,
            resolution_notes="Rate limit reset after 1 hour"
        )

        assert event.acknowledged_at == ack_time
        assert event.resolved_at == resolve_time
        assert event.resolved_at > event.acknowledged_at



class TestRateLimitLogModel:
    """Test cases for RateLimitLog model."""

    def test_rate_limit_log_creation_with_all_fields(self):
        """Test RateLimitLog creation with all fields populated."""
        user_id = uuid4()
        log = RateLimitLog(
            user_id=user_id,
            ip_address="192.168.1.100",
            endpoint="/api/v1/videos/generate",
            method="POST",
            limit=100,
            window_seconds=3600,
            current_count=95,
            limited=False,
            retry_after_seconds=None
        )

        assert log.user_id == user_id
        assert log.ip_address == "192.168.1.100"
        assert log.endpoint == "/api/v1/videos/generate"
        assert log.method == "POST"
        assert log.limit == 100
        assert log.window_seconds == 3600
        assert log.current_count == 95
        assert log.limited is False
        assert log.retry_after_seconds is None

    def test_rate_limit_log_creation_with_minimal_fields(self):
        """Test RateLimitLog creation with only required fields."""
        log = RateLimitLog(
            ip_address="203.0.113.42",
            endpoint="/api/v1/videos/list",
            method="GET",
            limit=60,
            window_seconds=60,
            current_count=1
        )

        assert log.user_id is None  # nullable
        assert log.ip_address == "203.0.113.42"
        assert log.endpoint == "/api/v1/videos/list"
        assert log.method == "GET"
        assert log.limit == 60
        assert log.window_seconds == 60
        assert log.current_count == 1
        assert log.limited is False  # default
        assert log.retry_after_seconds is None

    def test_rate_limit_log_limited_default_false(self):
        """Test that limited defaults to False."""
        log = RateLimitLog(
            ip_address="198.51.100.1",
            endpoint="/api/v1/users/me",
            method="GET",
            limit=100,
            window_seconds=3600,
            current_count=10
        )

        assert log.limited is False

    def test_rate_limit_log_user_id_optional(self):
        """Test that user_id is optional (for unauthenticated requests)."""
        # Unauthenticated request
        log_unauth = RateLimitLog(
            ip_address="192.0.2.1",
            endpoint="/api/v1/auth/login",
            method="POST",
            limit=10,
            window_seconds=600,
            current_count=3
        )
        assert log_unauth.user_id is None

        # Authenticated request
        user_id = uuid4()
        log_auth = RateLimitLog(
            user_id=user_id,
            ip_address="192.0.2.1",
            endpoint="/api/v1/videos/generate",
            method="POST",
            limit=10,
            window_seconds=600,
            current_count=3
        )
        assert log_auth.user_id == user_id

    def test_rate_limit_log_has_timestamps(self):
        """Test that RateLimitLog has created_at and updated_at from BaseModel."""
        log = RateLimitLog(
            ip_address="203.0.113.50",
            endpoint="/api/v1/credits/balance",
            method="GET",
            limit=100,
            window_seconds=60,
            current_count=5
        )

        # Check that timestamp columns exist
        mapper = inspect(RateLimitLog)
        column_names = [col.name for col in mapper.columns]

        assert "created_at" in column_names
        assert "updated_at" in column_names

    def test_rate_limit_log_ip_address_required(self):
        """Test that ip_address is required (cannot be None)."""
        # This test validates the schema, not runtime behavior
        # We test by checking the column definition
        mapper = inspect(RateLimitLog)
        ip_address_col = mapper.columns['ip_address']
        
        assert ip_address_col.nullable is False
