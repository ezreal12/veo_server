"""Tests for admin schemas."""

import pytest
from datetime import datetime
from decimal import Decimal
from uuid import UUID, uuid4
from pydantic import ValidationError

from app.schemas.admin import (
    AdminDashboardResponse,
    AdminUserListResponse,
    AdminVideoListResponse,
    AdminPaymentListResponse,
    AdminSystemStatsResponse,
    AdminAuditLogResponse,
)


class TestAdminDashboardResponse:
    """Test AdminDashboardResponse schema."""

    def test_valid_dashboard_response(self):
        """Valid dashboard response with all statistics."""
        data = {
            "total_users": 1000,
            "total_revenue_usd": Decimal("50000.00"),
            "total_videos": 5000,
            "total_credits_issued": 1000000,
            "active_users_today": 150,
            "video_generation_jobs": 25,
            "system_health": "healthy",
        }
        schema = AdminDashboardResponse(**data)
        assert schema.total_users == 1000
        assert schema.total_revenue_usd == Decimal("50000.00")
        assert schema.system_health == "healthy"

    def test_required_fields(self):
        """All fields are required."""
        with pytest.raises(ValidationError) as exc_info:
            AdminDashboardResponse(total_users=100)
        assert "field required" in str(exc_info.value).lower()

    def test_negative_values_not_allowed(self):
        """Negative values should not be allowed for counts."""
        data = {
            "total_users": -1,
            "total_revenue_usd": Decimal("50000.00"),
            "total_videos": 5000,
            "total_credits_issued": 1000000,
            "active_users_today": 150,
            "video_generation_jobs": 25,
            "system_health": "healthy",
        }
        with pytest.raises(ValidationError):
            AdminDashboardResponse(**data)

    def test_system_health_enum_values(self):
        """System health must be one of: healthy, degraded, down."""
        data = {
            "total_users": 1000,
            "total_revenue_usd": Decimal("50000.00"),
            "total_videos": 5000,
            "total_credits_issued": 1000000,
            "active_users_today": 150,
            "video_generation_jobs": 25,
            "system_health": "invalid",
        }
        with pytest.raises(ValidationError):
            AdminDashboardResponse(**data)

    def test_revenue_precision(self):
        """Revenue should maintain decimal precision."""
        data = {
            "total_users": 1000,
            "total_revenue_usd": Decimal("12345.67"),
            "total_videos": 5000,
            "total_credits_issued": 1000000,
            "active_users_today": 150,
            "video_generation_jobs": 25,
            "system_health": "healthy",
        }
        schema = AdminDashboardResponse(**data)
        assert schema.total_revenue_usd == Decimal("12345.67")


class TestAdminUserListResponse:
    """Test AdminUserListResponse schema."""

    def test_valid_user_list_response(self):
        """Valid user list with statistics."""
        data = {
            "users": [
                {"id": str(uuid4()), "email": "user1@example.com", "username": "user1"},
                {"id": str(uuid4()), "email": "user2@example.com", "username": "user2"},
            ],
            "total": 100,
            "active": 80,
            "suspended": 5,
        }
        schema = AdminUserListResponse(**data)
        assert len(schema.users) == 2
        assert schema.total == 100
        assert schema.active == 80

    def test_empty_user_list(self):
        """Empty user list is valid."""
        data = {
            "users": [],
            "total": 0,
            "active": 0,
            "suspended": 0,
        }
        schema = AdminUserListResponse(**data)
        assert len(schema.users) == 0

    def test_required_fields(self):
        """All fields are required."""
        with pytest.raises(ValidationError):
            AdminUserListResponse(users=[])

    def test_negative_counts_not_allowed(self):
        """Negative counts should not be allowed."""
        data = {
            "users": [],
            "total": -1,
            "active": 0,
            "suspended": 0,
        }
        with pytest.raises(ValidationError):
            AdminUserListResponse(**data)


class TestAdminVideoListResponse:
    """Test AdminVideoListResponse schema."""

    def test_valid_video_list_response(self):
        """Valid video list with statistics."""
        data = {
            "total_videos": 5000,
            "by_status": {
                "pending": 10,
                "processing": 5,
                "completed": 4980,
                "failed": 5,
            },
            "avg_generation_time_seconds": 125.5,
        }
        schema = AdminVideoListResponse(**data)
        assert schema.total_videos == 5000
        assert schema.by_status["completed"] == 4980
        assert schema.avg_generation_time_seconds == 125.5

    def test_empty_status_dict(self):
        """Empty status dictionary is valid."""
        data = {
            "total_videos": 0,
            "by_status": {},
            "avg_generation_time_seconds": 0.0,
        }
        schema = AdminVideoListResponse(**data)
        assert schema.total_videos == 0

    def test_required_fields(self):
        """All fields are required."""
        with pytest.raises(ValidationError):
            AdminVideoListResponse(total_videos=100)

    def test_negative_avg_time_not_allowed(self):
        """Negative average generation time not allowed."""
        data = {
            "total_videos": 5000,
            "by_status": {"completed": 5000},
            "avg_generation_time_seconds": -10.0,
        }
        with pytest.raises(ValidationError):
            AdminVideoListResponse(**data)


class TestAdminPaymentListResponse:
    """Test AdminPaymentListResponse schema."""

    def test_valid_payment_list_response(self):
        """Valid payment list with statistics."""
        data = {
            "total_payments": 1000,
            "total_revenue_usd": Decimal("50000.00"),
            "success_rate": 0.95,
            "pending_refunds": 5,
        }
        schema = AdminPaymentListResponse(**data)
        assert schema.total_payments == 1000
        assert schema.total_revenue_usd == Decimal("50000.00")
        assert schema.success_rate == 0.95

    def test_required_fields(self):
        """All fields are required."""
        with pytest.raises(ValidationError):
            AdminPaymentListResponse(total_payments=100)

    def test_success_rate_bounds(self):
        """Success rate must be between 0 and 1."""
        data = {
            "total_payments": 1000,
            "total_revenue_usd": Decimal("50000.00"),
            "success_rate": 1.5,
            "pending_refunds": 5,
        }
        with pytest.raises(ValidationError):
            AdminPaymentListResponse(**data)

    def test_negative_revenue_not_allowed(self):
        """Negative revenue not allowed."""
        data = {
            "total_payments": 1000,
            "total_revenue_usd": Decimal("-100.00"),
            "success_rate": 0.95,
            "pending_refunds": 5,
        }
        with pytest.raises(ValidationError):
            AdminPaymentListResponse(**data)


class TestAdminSystemStatsResponse:
    """Test AdminSystemStatsResponse schema."""

    def test_valid_system_stats_response(self):
        """Valid system statistics."""
        data = {
            "uptime_hours": 720,
            "api_calls_today": 50000,
            "error_rate": 0.02,
            "avg_response_time_ms": 150,
        }
        schema = AdminSystemStatsResponse(**data)
        assert schema.uptime_hours == 720
        assert schema.api_calls_today == 50000
        assert schema.error_rate == 0.02

    def test_required_fields(self):
        """All fields are required."""
        with pytest.raises(ValidationError):
            AdminSystemStatsResponse(uptime_hours=100)

    def test_error_rate_bounds(self):
        """Error rate must be between 0 and 1."""
        data = {
            "uptime_hours": 720,
            "api_calls_today": 50000,
            "error_rate": 1.5,
            "avg_response_time_ms": 150,
        }
        with pytest.raises(ValidationError):
            AdminSystemStatsResponse(**data)

    def test_negative_uptime_not_allowed(self):
        """Negative uptime not allowed."""
        data = {
            "uptime_hours": -1,
            "api_calls_today": 50000,
            "error_rate": 0.02,
            "avg_response_time_ms": 150,
        }
        with pytest.raises(ValidationError):
            AdminSystemStatsResponse(**data)


class TestAdminAuditLogResponse:
    """Test AdminAuditLogResponse schema."""

    def test_valid_audit_log_response(self):
        """Valid audit log entry."""
        audit_id = uuid4()
        user_id = uuid4()
        data = {
            "id": str(audit_id),
            "user_id": str(user_id),
            "action": "login",
            "resource_type": "user",
            "timestamp": datetime.now().isoformat(),
            "ip_address": "192.168.1.1",
        }
        schema = AdminAuditLogResponse(**data)
        assert schema.id == audit_id
        assert schema.user_id == user_id
        assert schema.action == "login"

    def test_required_fields(self):
        """Required fields validation."""
        with pytest.raises(ValidationError):
            AdminAuditLogResponse(
                id=str(uuid4()),
                user_id=str(uuid4()),
                action="login",
            )

    def test_invalid_uuid_format(self):
        """Invalid UUID format should fail."""
        data = {
            "id": "not-a-uuid",
            "user_id": str(uuid4()),
            "action": "login",
            "resource_type": "user",
            "timestamp": datetime.now().isoformat(),
            "ip_address": "192.168.1.1",
        }
        with pytest.raises(ValidationError):
            AdminAuditLogResponse(**data)

    def test_ipv6_address_support(self):
        """IPv6 addresses should be supported."""
        audit_id = uuid4()
        user_id = uuid4()
        data = {
            "id": str(audit_id),
            "user_id": str(user_id),
            "action": "login",
            "resource_type": "user",
            "timestamp": datetime.now().isoformat(),
            "ip_address": "2001:0db8:85a3:0000:0000:8a2e:0370:7334",
        }
        schema = AdminAuditLogResponse(**data)
        assert "2001" in schema.ip_address
