"""Admin schemas for dashboard, statistics, and system monitoring."""

from datetime import datetime
from decimal import Decimal
from typing import Dict, List, Literal
from uuid import UUID
from pydantic import BaseModel, Field


class AdminDashboardResponse(BaseModel):
    """Admin dashboard statistics response.

    Provides high-level overview of system metrics including users,
    revenue, videos, credits, and system health status.

    Attributes:
        total_users: Total number of registered users
        total_revenue_usd: Total revenue in USD (all time)
        total_videos: Total number of videos generated
        total_credits_issued: Total credits issued to all users
        active_users_today: Number of users active today
        video_generation_jobs: Number of video jobs currently processing
        system_health: Overall system health status

    Example:
        ```python
        dashboard = AdminDashboardResponse(
            total_users=1000,
            total_revenue_usd=Decimal("50000.00"),
            total_videos=5000,
            total_credits_issued=1000000,
            active_users_today=150,
            video_generation_jobs=25,
            system_health="healthy"
        )
        ```
    """

    total_users: int = Field(..., ge=0, description="Total registered users")
    total_revenue_usd: Decimal = Field(
        ...,
        ge=0,
        decimal_places=2,
        description="Total revenue in USD"
    )
    total_videos: int = Field(..., ge=0, description="Total videos generated")
    total_credits_issued: int = Field(..., ge=0, description="Total credits issued")
    active_users_today: int = Field(..., ge=0, description="Active users today")
    video_generation_jobs: int = Field(
        ...,
        ge=0,
        description="Current video generation jobs"
    )
    system_health: Literal["healthy", "degraded", "down"] = Field(
        ...,
        description="System health status"
    )

    class Config:
        """Pydantic configuration."""
        json_schema_extra = {
            "example": {
                "total_users": 1000,
                "total_revenue_usd": "50000.00",
                "total_videos": 5000,
                "total_credits_issued": 1000000,
                "active_users_today": 150,
                "video_generation_jobs": 25,
                "system_health": "healthy",
            }
        }


class AdminUserListResponse(BaseModel):
    """Admin user list with statistics response.

    Provides user list with aggregated statistics for user management.

    Attributes:
        users: List of user data (dictionaries with user info)
        total: Total number of users
        active: Number of active users
        suspended: Number of suspended users

    Example:
        ```python
        response = AdminUserListResponse(
            users=[
                {"id": "uuid1", "email": "user1@example.com", "username": "user1"},
                {"id": "uuid2", "email": "user2@example.com", "username": "user2"},
            ],
            total=100,
            active=80,
            suspended=5
        )
        ```
    """

    users: List[Dict] = Field(..., description="List of user data")
    total: int = Field(..., ge=0, description="Total number of users")
    active: int = Field(..., ge=0, description="Number of active users")
    suspended: int = Field(..., ge=0, description="Number of suspended users")

    class Config:
        """Pydantic configuration."""
        json_schema_extra = {
            "example": {
                "users": [
                    {"id": "550e8400-e29b-41d4-a716-446655440000", "email": "user1@example.com", "username": "user1"},
                    {"id": "650e8400-e29b-41d4-a716-446655440001", "email": "user2@example.com", "username": "user2"},
                ],
                "total": 100,
                "active": 80,
                "suspended": 5,
            }
        }


class AdminVideoListResponse(BaseModel):
    """Admin video list with statistics response.

    Provides video statistics grouped by status and average generation time.

    Attributes:
        total_videos: Total number of videos
        by_status: Video counts grouped by status (dict)
        avg_generation_time_seconds: Average video generation time in seconds

    Example:
        ```python
        response = AdminVideoListResponse(
            total_videos=5000,
            by_status={
                "pending": 10,
                "processing": 5,
                "completed": 4980,
                "failed": 5
            },
            avg_generation_time_seconds=125.5
        )
        ```
    """

    total_videos: int = Field(..., ge=0, description="Total number of videos")
    by_status: Dict[str, int] = Field(
        ...,
        description="Video counts by status"
    )
    avg_generation_time_seconds: float = Field(
        ...,
        ge=0,
        description="Average generation time in seconds"
    )

    class Config:
        """Pydantic configuration."""
        json_schema_extra = {
            "example": {
                "total_videos": 5000,
                "by_status": {
                    "pending": 10,
                    "processing": 5,
                    "completed": 4980,
                    "failed": 5,
                },
                "avg_generation_time_seconds": 125.5,
            }
        }


class AdminPaymentListResponse(BaseModel):
    """Admin payment list with statistics response.

    Provides payment statistics including total payments, revenue,
    success rate, and pending refunds.

    Attributes:
        total_payments: Total number of payment transactions
        total_revenue_usd: Total revenue in USD
        success_rate: Payment success rate (0.0 to 1.0)
        pending_refunds: Number of pending refund requests

    Example:
        ```python
        response = AdminPaymentListResponse(
            total_payments=1000,
            total_revenue_usd=Decimal("50000.00"),
            success_rate=0.95,
            pending_refunds=5
        )
        ```
    """

    total_payments: int = Field(..., ge=0, description="Total payment transactions")
    total_revenue_usd: Decimal = Field(
        ...,
        ge=0,
        decimal_places=2,
        description="Total revenue in USD"
    )
    success_rate: float = Field(
        ...,
        ge=0.0,
        le=1.0,
        description="Payment success rate (0-1)"
    )
    pending_refunds: int = Field(
        ...,
        ge=0,
        description="Number of pending refunds"
    )

    class Config:
        """Pydantic configuration."""
        json_schema_extra = {
            "example": {
                "total_payments": 1000,
                "total_revenue_usd": "50000.00",
                "success_rate": 0.95,
                "pending_refunds": 5,
            }
        }


class AdminSystemStatsResponse(BaseModel):
    """Admin system statistics response.

    Provides system-level metrics including uptime, API call counts,
    error rates, and response times.

    Attributes:
        uptime_hours: System uptime in hours
        api_calls_today: Number of API calls today
        error_rate: API error rate (0.0 to 1.0)
        avg_response_time_ms: Average API response time in milliseconds

    Example:
        ```python
        stats = AdminSystemStatsResponse(
            uptime_hours=720,
            api_calls_today=50000,
            error_rate=0.02,
            avg_response_time_ms=150
        )
        ```
    """

    uptime_hours: int = Field(..., ge=0, description="System uptime in hours")
    api_calls_today: int = Field(..., ge=0, description="API calls today")
    error_rate: float = Field(
        ...,
        ge=0.0,
        le=1.0,
        description="Error rate (0-1)"
    )
    avg_response_time_ms: int = Field(
        ...,
        ge=0,
        description="Average response time in ms"
    )

    class Config:
        """Pydantic configuration."""
        json_schema_extra = {
            "example": {
                "uptime_hours": 720,
                "api_calls_today": 50000,
                "error_rate": 0.02,
                "avg_response_time_ms": 150,
            }
        }


class AdminAuditLogResponse(BaseModel):
    """Admin audit log entry response.

    Represents a single audit log entry with user action details,
    resource information, and client metadata.

    Attributes:
        id: Audit log entry UUID
        user_id: User who performed the action
        action: Action type (e.g., "login", "payment")
        resource_type: Type of resource affected (e.g., "user", "video")
        timestamp: When the action occurred
        ip_address: Client IP address (IPv4 or IPv6)

    Example:
        ```python
        log = AdminAuditLogResponse(
            id=UUID("550e8400-e29b-41d4-a716-446655440000"),
            user_id=UUID("650e8400-e29b-41d4-a716-446655440001"),
            action="login",
            resource_type="user",
            timestamp=datetime.now(),
            ip_address="192.168.1.1"
        )
        ```
    """

    id: UUID = Field(..., description="Audit log entry UUID")
    user_id: UUID = Field(..., description="User UUID")
    action: str = Field(..., description="Action performed")
    resource_type: str = Field(..., description="Resource type affected")
    timestamp: datetime = Field(..., description="Action timestamp")
    ip_address: str = Field(
        ...,
        max_length=45,
        description="Client IP address (IPv4/IPv6)"
    )

    class Config:
        """Pydantic configuration."""
        json_schema_extra = {
            "example": {
                "id": "550e8400-e29b-41d4-a716-446655440000",
                "user_id": "650e8400-e29b-41d4-a716-446655440001",
                "action": "login",
                "resource_type": "user",
                "timestamp": "2025-12-10T12:00:00",
                "ip_address": "192.168.1.1",
            }
        }
