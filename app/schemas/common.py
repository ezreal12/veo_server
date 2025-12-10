"""Common schemas for pagination and error responses."""

from datetime import datetime
from typing import Generic, List, Optional, TypeVar
from pydantic import BaseModel, Field


T = TypeVar("T")


class PaginatedResponse(BaseModel, Generic[T]):
    """Generic paginated response schema.

    Used for any API endpoint that returns paginated data.
    Provides items, pagination metadata, and total_pages calculation.

    Type Parameters:
        T: The type of items in the list (e.g., User, Video, Payment)

    Attributes:
        items: List of items for the current page
        page: Current page number (1-indexed)
        limit: Maximum items per page (1-100)
        total: Total number of items across all pages

    Properties:
        total_pages: Calculated number of total pages

    Example:
        ```python
        response = PaginatedResponse[User](
            items=[user1, user2],
            page=1,
            limit=10,
            total=25
        )
        print(response.total_pages)  # 3
        ```
    """

    items: List[T]
    page: int = Field(..., gt=0, description="Current page number (starting from 1)")
    limit: int = Field(..., ge=1, le=100, description="Items per page (1-100)")
    total: int = Field(..., ge=0, description="Total number of items")

    @property
    def total_pages(self) -> int:
        """Calculate total number of pages.

        Returns:
            Number of pages based on total items and limit.
            Returns 0 if total is 0.

        Examples:
            - 25 items, 10 per page = 3 pages
            - 30 items, 10 per page = 3 pages
            - 0 items = 0 pages
        """
        if self.total == 0:
            return 0
        return (self.total + self.limit - 1) // self.limit

    class Config:
        """Pydantic configuration."""
        json_schema_extra = {
            "example": {
                "items": [
                    {"id": "550e8400-e29b-41d4-a716-446655440000", "name": "Item 1"},
                    {"id": "650e8400-e29b-41d4-a716-446655440001", "name": "Item 2"},
                ],
                "page": 1,
                "limit": 10,
                "total": 25,
            }
        }


class ErrorResponse(BaseModel):
    """Standard error response schema.

    Used for all API error responses to provide consistent error format.
    Includes error type, message, HTTP status code, timestamp, and optional request ID.

    Attributes:
        error: Error type/code (e.g., "ValidationError", "NotFoundError")
        message: Human-readable error message
        status_code: HTTP status code (400-599)
        timestamp: When the error occurred (auto-generated)
        request_id: Optional request ID for tracking/debugging

    Example:
        ```python
        error = ErrorResponse(
            error="NotFoundError",
            message="User not found",
            status_code=404,
            request_id="req_abc123"
        )
        ```
    """

    error: str = Field(..., description="Error type or code")
    message: str = Field(..., description="Human-readable error message")
    status_code: int = Field(
        ...,
        ge=400,
        le=599,
        description="HTTP status code (400-599)"
    )
    timestamp: datetime = Field(
        default_factory=datetime.now,
        description="Error timestamp (UTC)"
    )
    request_id: Optional[str] = Field(
        None,
        description="Request ID for tracking"
    )

    class Config:
        """Pydantic configuration."""
        json_schema_extra = {
            "example": {
                "error": "ValidationError",
                "message": "Invalid email format",
                "status_code": 422,
                "timestamp": "2025-12-10T12:00:00",
                "request_id": "req_abc123",
            }
        }
