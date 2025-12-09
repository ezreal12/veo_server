"""
Tests for app.utils.converters module.

Type converter function tests.
"""

import pytest
from uuid import UUID
from datetime import datetime

from app.utils.converters import (
    to_uuid,
    to_int,
    to_str,
    to_bool,
    to_float,
    to_datetime,
    to_list,
    to_dict,
)


@pytest.mark.unit
class TestUUIDConverter:
    """Test UUID conversion."""

    def test_to_uuid_from_uuid_object(self):
        """Test converting UUID object to UUID.

        Test: converter
        Given: UUID object
        When: calling to_uuid()
        Then: returns same UUID
        """
        original = UUID("550e8400-e29b-41d4-a716-446655440000")
        result = to_uuid(original)
        assert result == original

    def test_to_uuid_from_string(self):
        """Test converting UUID string to UUID.

        Test: converter
        Given: UUID string
        When: calling to_uuid()
        Then: returns UUID object
        """
        uuid_str = "550e8400-e29b-41d4-a716-446655440000"
        result = to_uuid(uuid_str)
        assert isinstance(result, UUID)
        assert str(result) == uuid_str

    def test_to_uuid_invalid_string_raises_error(self):
        """Test invalid UUID string raises error.

        Test: validation
        Given: invalid UUID string
        When: calling to_uuid()
        Then: raises ValueError
        """
        with pytest.raises(ValueError):
            to_uuid("not-a-uuid")

    def test_to_uuid_invalid_type_raises_error(self):
        """Test invalid type raises error.

        Test: validation
        Given: unsupported type
        When: calling to_uuid()
        Then: raises TypeError
        """
        with pytest.raises(TypeError):
            to_uuid({"key": "value"})


@pytest.mark.unit
class TestIntConverter:
    """Test integer conversion."""

    def test_to_int_from_int(self):
        """Test converting int to int.

        Test: converter
        Given: integer
        When: calling to_int()
        Then: returns same integer
        """
        assert to_int(42) == 42

    def test_to_int_from_string(self):
        """Test converting string to int.

        Test: converter
        Given: numeric string
        When: calling to_int()
        Then: returns integer
        """
        assert to_int("42") == 42

    def test_to_int_from_float(self):
        """Test converting float to int.

        Test: converter
        Given: float value
        When: calling to_int()
        Then: returns integer
        """
        assert to_int(42.5) == 42

    def test_to_int_invalid_string_raises_error(self):
        """Test invalid string raises error.

        Test: validation
        Given: non-numeric string
        When: calling to_int()
        Then: raises ValueError
        """
        with pytest.raises(ValueError):
            to_int("not-a-number")


@pytest.mark.unit
class TestBoolConverter:
    """Test boolean conversion."""

    def test_to_bool_from_bool(self):
        """Test converting bool to bool.

        Test: converter
        Given: boolean
        When: calling to_bool()
        Then: returns same boolean
        """
        assert to_bool(True) is True
        assert to_bool(False) is False

    def test_to_bool_from_string_true(self):
        """Test converting 'true' strings to bool.

        Test: converter
        Given: 'true', 'yes', '1', 'on' strings
        When: calling to_bool()
        Then: returns True
        """
        assert to_bool("true") is True
        assert to_bool("yes") is True
        assert to_bool("1") is True

    def test_to_bool_from_string_false(self):
        """Test converting 'false' strings to bool.

        Test: converter
        Given: 'false', 'no', '0', 'off' strings
        When: calling to_bool()
        Then: returns False
        """
        assert to_bool("false") is False
        assert to_bool("no") is False
        assert to_bool("0") is False

    def test_to_bool_from_int(self):
        """Test converting int to bool.

        Test: converter
        Given: 0 and non-zero integers
        When: calling to_bool()
        Then: returns appropriate boolean
        """
        assert to_bool(0) is False
        assert to_bool(1) is True
        assert to_bool(42) is True

    def test_to_bool_invalid_string_raises_error(self):
        """Test invalid string raises error.

        Test: validation
        Given: non-boolean string
        When: calling to_bool()
        Then: raises ValueError
        """
        with pytest.raises(ValueError):
            to_bool("maybe")


@pytest.mark.unit
class TestFloatConverter:
    """Test float conversion."""

    def test_to_float_from_float(self):
        """Test converting float to float.

        Test: converter
        Given: float
        When: calling to_float()
        Then: returns same float
        """
        assert to_float(3.14) == 3.14

    def test_to_float_from_int(self):
        """Test converting int to float.

        Test: converter
        Given: integer
        When: calling to_float()
        Then: returns float
        """
        result = to_float(42)
        assert result == 42.0
        assert isinstance(result, float)

    def test_to_float_from_string(self):
        """Test converting string to float.

        Test: converter
        Given: numeric string
        When: calling to_float()
        Then: returns float
        """
        assert to_float("3.14") == 3.14

    def test_to_float_invalid_string_raises_error(self):
        """Test invalid string raises error.

        Test: validation
        Given: non-numeric string
        When: calling to_float()
        Then: raises ValueError
        """
        with pytest.raises(ValueError):
            to_float("not-a-number")


@pytest.mark.unit
class TestCollectionConverters:
    """Test collection type converters."""

    def test_to_list_from_list(self):
        """Test converting list to list.

        Test: converter
        Given: list
        When: calling to_list()
        Then: returns same list
        """
        original = [1, 2, 3]
        result = to_list(original)
        assert result == original

    def test_to_list_from_tuple(self):
        """Test converting tuple to list.

        Test: converter
        Given: tuple
        When: calling to_list()
        Then: returns list
        """
        result = to_list((1, 2, 3))
        assert result == [1, 2, 3]

    def test_to_list_from_string(self):
        """Test converting string to list.

        Test: converter
        Given: string
        When: calling to_list()
        Then: returns list with single item
        """
        result = to_list("hello")
        assert result == ["hello"]

    def test_to_dict_from_dict(self):
        """Test converting dict to dict.

        Test: converter
        Given: dictionary
        When: calling to_dict()
        Then: returns same dict
        """
        original = {"a": 1, "b": 2}
        result = to_dict(original)
        assert result == original

    def test_to_dict_invalid_type_raises_error(self):
        """Test invalid type raises error.

        Test: validation
        Given: non-convertible type
        When: calling to_dict()
        Then: raises TypeError
        """
        with pytest.raises(TypeError):
            to_dict([1, 2, 3])
