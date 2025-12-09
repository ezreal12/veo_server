"""Tests for app.utils.helpers module."""

import pytest
from datetime import datetime, timedelta
from uuid import UUID
from app.utils.helpers import (
    generate_uuid,
    generate_random_string,
    now_utc,
    add_timedelta,
    chunk_list,
    flatten_dict,
    safe_get,
    merge_dicts,
)


@pytest.mark.unit
class TestHelpers:
    """Test helper utility functions."""

    def test_generate_uuid_returns_valid_uuid(self):
        """Test generate_uuid returns valid UUID string."""
        uuid_val = generate_uuid()
        assert isinstance(uuid_val, str)
        assert len(uuid_val) == 36
        # Verify it's a valid UUID by parsing it
        UUID(uuid_val)

    def test_generate_random_string_correct_length(self):
        """Test generate_random_string returns correct length."""
        for length in [8, 16, 32, 64]:
            result = generate_random_string(length)
            assert len(result) == length

    def test_generate_random_string_unique(self):
        """Test generate_random_string produces unique values."""
        str1 = generate_random_string(32)
        str2 = generate_random_string(32)
        assert str1 != str2

    def test_now_utc_returns_datetime(self):
        """Test now_utc returns datetime."""
        now = now_utc()
        assert isinstance(now, datetime)

    def test_add_timedelta_days(self):
        """Test add_timedelta with days."""
        dt = datetime(2025, 1, 1, 12, 0, 0)
        result = add_timedelta(dt, days=5)
        assert (result - dt).days == 5

    def test_chunk_list_correct_chunks(self):
        """Test chunk_list splits correctly."""
        items = list(range(10))
        chunks = chunk_list(items, 3)
        assert len(chunks) == 4
        assert chunks[0] == [0, 1, 2]
        assert chunks[-1] == [9]

    def test_flatten_dict_flattens_nested(self):
        """Test flatten_dict flattens nested dictionary."""
        nested = {"a": {"b": {"c": 1}}, "d": 2}
        flat = flatten_dict(nested)
        assert "a.b.c" in flat
        assert flat["a.b.c"] == 1

    def test_safe_get_returns_nested_value(self):
        """Test safe_get gets nested values safely."""
        data = {"user": {"profile": {"name": "John"}}}
        result = safe_get(data, "user.profile.name")
        assert result == "John"
