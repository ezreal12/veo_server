"""
VEO Server - Type Converters

타입 변환 함수
"""

from typing import Any, Optional
from uuid import UUID
from datetime import datetime


def to_uuid(value: Any) -> UUID:
    """
    Convert value to UUID.

    Args:
        value: Value to convert (str, UUID, int)

    Returns:
        UUID object

    Raises:
        ValueError: If value cannot be converted to UUID
        TypeError: If value is unsupported type
    """
    if isinstance(value, UUID):
        return value

    if isinstance(value, str):
        try:
            return UUID(value)
        except ValueError:
            raise ValueError(f"Invalid UUID string: {value}")

    if isinstance(value, int):
        try:
            return UUID(int=value)
        except (ValueError, OverflowError):
            raise ValueError(f"Invalid UUID int: {value}")

    if isinstance(value, bytes):
        try:
            return UUID(bytes=value)
        except ValueError:
            raise ValueError(f"Invalid UUID bytes: {value}")

    raise TypeError(f"Cannot convert {type(value)} to UUID")


def to_int(value: Any) -> int:
    """
    Convert value to integer.

    Args:
        value: Value to convert

    Returns:
        Integer

    Raises:
        ValueError: If value cannot be converted
        TypeError: If value is unsupported type
    """
    if isinstance(value, int):
        return value

    if isinstance(value, str):
        try:
            return int(value)
        except ValueError:
            raise ValueError(f"Invalid integer string: {value}")

    if isinstance(value, float):
        return int(value)

    if isinstance(value, bool):
        return int(value)

    raise TypeError(f"Cannot convert {type(value)} to int")


def to_str(value: Any) -> str:
    """
    Convert value to string.

    Args:
        value: Value to convert

    Returns:
        String

    Raises:
        TypeError: If value is unsupported type
    """
    if isinstance(value, str):
        return value

    if value is None:
        return "None"

    return str(value)


def to_bool(value: Any) -> bool:
    """
    Convert value to boolean.

    Args:
        value: Value to convert

    Returns:
        Boolean

    Raises:
        ValueError: If value is string but cannot be converted
    """
    if isinstance(value, bool):
        return value

    if isinstance(value, str):
        if value.lower() in ("true", "yes", "1", "on"):
            return True
        elif value.lower() in ("false", "no", "0", "off"):
            return False
        else:
            raise ValueError(f"Cannot convert string '{value}' to bool")

    if isinstance(value, int):
        return value != 0

    if value is None:
        return False

    return bool(value)


def to_float(value: Any) -> float:
    """
    Convert value to float.

    Args:
        value: Value to convert

    Returns:
        Float

    Raises:
        ValueError: If value cannot be converted
        TypeError: If value is unsupported type
    """
    if isinstance(value, float):
        return value

    if isinstance(value, int):
        return float(value)

    if isinstance(value, str):
        try:
            return float(value)
        except ValueError:
            raise ValueError(f"Invalid float string: {value}")

    if isinstance(value, bool):
        return float(value)

    raise TypeError(f"Cannot convert {type(value)} to float")


def to_datetime(value: Any) -> datetime:
    """
    Convert value to datetime.

    Args:
        value: Value to convert (datetime, str, int timestamp)

    Returns:
        Datetime object

    Raises:
        ValueError: If value cannot be converted
        TypeError: If value is unsupported type
    """
    if isinstance(value, datetime):
        return value

    if isinstance(value, str):
        try:
            return datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            raise ValueError(f"Invalid datetime string: {value}")

    if isinstance(value, (int, float)):
        try:
            return datetime.utcfromtimestamp(value)
        except (ValueError, OSError):
            raise ValueError(f"Invalid timestamp: {value}")

    raise TypeError(f"Cannot convert {type(value)} to datetime")


def to_list(value: Any, item_converter: Optional[callable] = None) -> list:
    """
    Convert value to list.

    Args:
        value: Value to convert
        item_converter: Optional function to convert each item

    Returns:
        List

    Raises:
        TypeError: If value is unsupported type
    """
    if isinstance(value, list):
        result = value
    elif isinstance(value, tuple):
        result = list(value)
    elif isinstance(value, set):
        result = list(value)
    elif isinstance(value, str):
        result = [value]
    elif value is None:
        result = []
    else:
        result = [value]

    if item_converter:
        result = [item_converter(item) for item in result]

    return result


def to_dict(value: Any) -> dict:
    """
    Convert value to dictionary.

    Args:
        value: Value to convert

    Returns:
        Dictionary

    Raises:
        TypeError: If value is unsupported type
    """
    if isinstance(value, dict):
        return value

    if hasattr(value, "__dict__"):
        return value.__dict__

    if hasattr(value, "dict"):
        return value.dict()

    if hasattr(value, "model_dump"):
        return value.model_dump()

    raise TypeError(f"Cannot convert {type(value)} to dict")
