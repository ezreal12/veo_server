"""
Tests for app.utils.helpers module.

Helper utility function tests.
"""

import pytest
from datetime import datetime, timedelta
from uuid import UUID

from app.utils.helpers import (
    generate_uuid,
    generate_random_string,
    generate_random_code,
    hash_string,
    now_utc,
    add_timedelta,
    format_datetime,
    parse_datetime,
    chunk_list,
    flatten_dict,
    safe_get,
    merge_dicts,
)


@pytest.mark.unit
class TestUUIDGeneration:
    """Test UUID generation."""

    def test_generate_uuid_returns_string(self):
        """Test generate_uuid returns string.

        Test: generator
        Given: no arguments
        When: calling generate_uuid()
        Then: returns string
        """
        result = generate_uuid()
        assert isinstance(result, str)

    def test_generate_uuid_valid_format(self):
        """Test generated UUID is valid.

        Test: generator
        Given: no arguments
        When: calling generate_uuid()
        Then: returns valid UUID string
        """
        result = generate_uuid()
        try:
            UUID(result)
        except ValueError:
            pytest.fail(f"Invalid UUID: {result}")

    def test_generate_uuid_unique(self):
        """Test generated UUIDs are unique.

        Test: uniqueness
        Given: multiple calls
        When: calling generate_uuid()
        Then: returns different values
        """
        uuid1 = generate_uuid()
        uuid2 = generate_uuid()
        assert uuid1 != uuid2


@pytest.mark.unit
class TestRandomGeneration:
    """Test random string and code generation."""

    def test_generate_random_string_length(self):
        """Test random string has correct length.

        Test: generator
        Given: length parameter
        When: calling generate_random_string()
        Then: returns string of correct length
        """
        result = generate_random_string(32)
        assert len(result) == 32

    def test_generate_random_string_default_length(self):
        """Test random string default length.

        Test: generator
        Given: no length argument
        When: calling generate_random_string()
        Then: returns 32 character string
        """
        result = generate_random_string()
        assert len(result) == 32

    def test_generate_random_string_zero_length_raises_error(self):
        """Test zero length raises error.

        Test: validation
        Given: length = 0
        When: calling generate_random_string()
        Then: raises ValueError
        """
        with pytest.raises(ValueError):
            generate_random_string(0)

    def test_generate_random_code_numeric(self):
        """Test random code is numeric.

        Test: generator
        Given: numeric_only=True
        When: calling generate_random_code()
        Then: returns numeric string
        """
        result = generate_random_code(6)
        assert len(result) == 6
        assert result.isdigit()

    def test_generate_random_code_alphanumeric(self):
        """Test random code is alphanumeric.

        Test: generator
        Given: numeric_only=False
        When: calling generate_random_code()
        Then: returns alphanumeric string
        """
        result = generate_random_code(6, numeric_only=False)
        assert len(result) == 6
        assert result.isalnum()


@pytest.mark.unit
class TestStringHashing:
    """Test string hashing."""

    def test_hash_string_valid(self):
        """Test hashing a string.

        Test: hasher
        Given: string value
        When: calling hash_string()
        Then: returns hash
        """
        result = hash_string("test")
        assert isinstance(result, str)
        assert len(result) > 0

    def test_hash_string_consistent(self):
        """Test hashing is consistent.

        Test: deterministic hashing
        Given: same input
        When: hashing twice
        Then: returns same hash
        """
        value = "test"
        hash1 = hash_string(value)
        hash2 = hash_string(value)
        assert hash1 == hash2

    def test_hash_string_empty_raises_error(self):
        """Test hashing empty string raises error.

        Test: validation
        Given: empty string
        When: calling hash_string()
        Then: raises ValueError
        """
        with pytest.raises(ValueError):
            hash_string("")


@pytest.mark.unit
class TestDatetimeHelpers:
    """Test datetime helper functions."""

    def test_now_utc_returns_datetime(self):
        """Test now_utc returns current datetime.

        Test: datetime function
        Given: no arguments
        When: calling now_utc()
        Then: returns datetime object
        """
        result = now_utc()
        assert isinstance(result, datetime)

    def test_add_timedelta_valid(self):
        """Test adding timedelta to datetime.

        Test: datetime arithmetic
        Given: datetime and timedelta kwargs
        When: calling add_timedelta()
        Then: returns new datetime
        """
        base = datetime(2025, 1, 1, 12, 0, 0)
        result = add_timedelta(base, days=1)
        assert result == datetime(2025, 1, 2, 12, 0, 0)

    def test_add_timedelta_not_datetime_raises_error(self):
        """Test non-datetime raises error.

        Test: validation
        Given: non-datetime value
        When: calling add_timedelta()
        Then: raises ValueError
        """
        with pytest.raises(ValueError):
            add_timedelta("2025-01-01", days=1)

    def test_format_datetime_valid(self):
        """Test formatting datetime.

        Test: formatter
        Given: datetime
        When: calling format_datetime()
        Then: returns formatted string
        """
        dt = datetime(2025, 1, 15, 14, 30, 45)
        result = format_datetime(dt, "%Y-%m-%d")
        assert result == "2025-01-15"

    def test_parse_datetime_valid(self):
        """Test parsing datetime string.

        Test: parser
        Given: datetime string
        When: calling parse_datetime()
        Then: returns datetime object
        """
        result = parse_datetime("2025-01-15", "%Y-%m-%d")
        assert result == datetime(2025, 1, 15, 0, 0, 0)

    def test_parse_datetime_invalid_raises_error(self):
        """Test invalid datetime string raises error.

        Test: parser
        Given: invalid format
        When: calling parse_datetime()
        Then: raises ValueError
        """
        with pytest.raises(ValueError):
            parse_datetime("invalid", "%Y-%m-%d")


@pytest.mark.unit
class TestListOperations:
    """Test list helper functions."""

    def test_chunk_list_valid(self):
        """Test chunking list.

        Test: chunker
        Given: list and chunk size
        When: calling chunk_list()
        Then: returns list of chunks
        """
        items = [1, 2, 3, 4, 5]
        result = chunk_list(items, 2)
        assert result == [[1, 2], [3, 4], [5]]

    def test_chunk_list_invalid_size_raises_error(self):
        """Test invalid chunk size raises error.

        Test: validation
        Given: chunk_size < 1
        When: calling chunk_list()
        Then: raises ValueError
        """
        with pytest.raises(ValueError):
            chunk_list([1, 2, 3], 0)


@pytest.mark.unit
class TestDictOperations:
    """Test dictionary helper functions."""

    def test_flatten_dict_valid(self):
        """Test flattening nested dict.

        Test: flattener
        Given: nested dictionary
        When: calling flatten_dict()
        Then: returns flattened dict
        """
        nested = {"a": {"b": 1, "c": 2}, "d": 3}
        result = flatten_dict(nested)
        assert result == {"a.b": 1, "a.c": 2, "d": 3}

    def test_flatten_dict_not_dict_raises_error(self):
        """Test non-dict raises error.

        Test: validation
        Given: non-dict value
        When: calling flatten_dict()
        Then: raises TypeError
        """
        with pytest.raises(TypeError):
            flatten_dict([1, 2, 3])

    def test_safe_get_valid(self):
        """Test safe get with dot notation.

        Test: accessor
        Given: nested dict and dot path
        When: calling safe_get()
        Then: returns value
        """
        d = {"a": {"b": {"c": 1}}}
        result = safe_get(d, "a.b.c")
        assert result == 1

    def test_safe_get_missing_returns_default(self):
        """Test safe get with missing key.

        Test: accessor
        Given: nested dict with missing key
        When: calling safe_get()
        Then: returns default value
        """
        d = {"a": {"b": 1}}
        result = safe_get(d, "a.c", default="default")
        assert result == "default"

    def test_merge_dicts_valid(self):
        """Test merging multiple dicts.

        Test: merger
        Given: multiple dictionaries
        When: calling merge_dicts()
        Then: returns merged dict
        """
        d1 = {"a": 1}
        d2 = {"b": 2}
        d3 = {"c": 3}
        result = merge_dicts(d1, d2, d3)
        assert result == {"a": 1, "b": 2, "c": 3}
