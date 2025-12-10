"""Tests for common schemas."""

import pytest
from datetime import datetime
from typing import List
from pydantic import BaseModel, ValidationError

from app.schemas.common import PaginatedResponse, ErrorResponse


class SimpleItem(BaseModel):
    """Simple item model for testing pagination."""
    id: int
    name: str


class TestPaginatedResponse:
    """Test PaginatedResponse generic schema."""

    def test_valid_paginated_response(self):
        """Valid paginated response with items."""
        items = [
            SimpleItem(id=1, name="Item 1"),
            SimpleItem(id=2, name="Item 2"),
            SimpleItem(id=3, name="Item 3"),
        ]
        data = {
            "items": items,
            "page": 1,
            "limit": 10,
            "total": 3,
        }
        schema = PaginatedResponse[SimpleItem](**data)
        assert len(schema.items) == 3
        assert schema.page == 1
        assert schema.limit == 10
        assert schema.total == 3

    def test_total_pages_property(self):
        """Test total_pages calculation."""
        items = [SimpleItem(id=1, name="Item 1")]

        # Test 1: 3 items, 10 per page = 1 page
        schema = PaginatedResponse[SimpleItem](
            items=items,
            page=1,
            limit=10,
            total=3,
        )
        assert schema.total_pages == 1

        # Test 2: 25 items, 10 per page = 3 pages
        schema = PaginatedResponse[SimpleItem](
            items=items,
            page=1,
            limit=10,
            total=25,
        )
        assert schema.total_pages == 3

        # Test 3: 30 items, 10 per page = 3 pages (exact)
        schema = PaginatedResponse[SimpleItem](
            items=items,
            page=1,
            limit=10,
            total=30,
        )
        assert schema.total_pages == 3

        # Test 4: 0 items = 0 pages
        schema = PaginatedResponse[SimpleItem](
            items=[],
            page=1,
            limit=10,
            total=0,
        )
        assert schema.total_pages == 0

    def test_empty_items_list(self):
        """Empty items list is valid."""
        data = {
            "items": [],
            "page": 1,
            "limit": 10,
            "total": 0,
        }
        schema = PaginatedResponse[SimpleItem](**data)
        assert len(schema.items) == 0
        assert schema.total == 0

    def test_required_fields(self):
        """All fields are required."""
        with pytest.raises(ValidationError):
            PaginatedResponse[SimpleItem](items=[])

    def test_page_validation(self):
        """Page must be greater than 0."""
        data = {
            "items": [],
            "page": 0,
            "limit": 10,
            "total": 0,
        }
        with pytest.raises(ValidationError) as exc_info:
            PaginatedResponse[SimpleItem](**data)
        assert "greater than 0" in str(exc_info.value).lower()

    def test_limit_validation_min(self):
        """Limit must be at least 1."""
        data = {
            "items": [],
            "page": 1,
            "limit": 0,
            "total": 0,
        }
        with pytest.raises(ValidationError):
            PaginatedResponse[SimpleItem](**data)

    def test_limit_validation_max(self):
        """Limit must not exceed 100."""
        data = {
            "items": [],
            "page": 1,
            "limit": 101,
            "total": 0,
        }
        with pytest.raises(ValidationError):
            PaginatedResponse[SimpleItem](**data)

    def test_total_validation(self):
        """Total must not be negative."""
        data = {
            "items": [],
            "page": 1,
            "limit": 10,
            "total": -1,
        }
        with pytest.raises(ValidationError):
            PaginatedResponse[SimpleItem](**data)

    def test_generic_type_safety(self):
        """Different item types should work with the generic."""
        class OtherItem(BaseModel):
            value: str

        items = [OtherItem(value="test")]
        schema = PaginatedResponse[OtherItem](
            items=items,
            page=1,
            limit=10,
            total=1,
        )
        assert schema.items[0].value == "test"


class TestErrorResponse:
    """Test ErrorResponse schema."""

    def test_valid_error_response(self):
        """Valid error response."""
        data = {
            "error": "ValidationError",
            "message": "Invalid email format",
            "status_code": 400,
        }
        schema = ErrorResponse(**data)
        assert schema.error == "ValidationError"
        assert schema.message == "Invalid email format"
        assert schema.status_code == 400
        assert schema.request_id is None

    def test_error_response_with_request_id(self):
        """Error response with request ID."""
        data = {
            "error": "NotFoundError",
            "message": "User not found",
            "status_code": 404,
            "request_id": "req_abc123",
        }
        schema = ErrorResponse(**data)
        assert schema.request_id == "req_abc123"

    def test_timestamp_auto_generated(self):
        """Timestamp should be auto-generated."""
        data = {
            "error": "InternalServerError",
            "message": "Database connection failed",
            "status_code": 500,
        }
        schema = ErrorResponse(**data)
        assert schema.timestamp is not None
        assert isinstance(schema.timestamp, datetime)

    def test_timestamp_custom_value(self):
        """Custom timestamp can be provided."""
        custom_time = datetime(2025, 12, 10, 12, 0, 0)
        data = {
            "error": "TimeoutError",
            "message": "Request timeout",
            "status_code": 504,
            "timestamp": custom_time,
        }
        schema = ErrorResponse(**data)
        assert schema.timestamp == custom_time

    def test_required_fields(self):
        """Required fields validation."""
        with pytest.raises(ValidationError):
            ErrorResponse(error="TestError")

    def test_status_code_validation_min(self):
        """Status code must be at least 400."""
        data = {
            "error": "TestError",
            "message": "Test message",
            "status_code": 399,
        }
        with pytest.raises(ValidationError):
            ErrorResponse(**data)

    def test_status_code_validation_max(self):
        """Status code must not exceed 599."""
        data = {
            "error": "TestError",
            "message": "Test message",
            "status_code": 600,
        }
        with pytest.raises(ValidationError):
            ErrorResponse(**data)

    def test_common_http_error_codes(self):
        """Common HTTP error codes should be valid."""
        error_codes = [400, 401, 403, 404, 422, 500, 502, 503, 504]
        for code in error_codes:
            data = {
                "error": f"Error{code}",
                "message": f"Test error {code}",
                "status_code": code,
            }
            schema = ErrorResponse(**data)
            assert schema.status_code == code

    def test_error_response_serialization(self):
        """Error response should serialize correctly."""
        data = {
            "error": "ValidationError",
            "message": "Invalid input",
            "status_code": 422,
            "request_id": "req_123",
        }
        schema = ErrorResponse(**data)
        serialized = schema.model_dump()
        assert serialized["error"] == "ValidationError"
        assert serialized["status_code"] == 422
        assert "timestamp" in serialized
