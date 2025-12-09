"""
VEO Server - Helper Functions

유틸리티 헬퍼 함수
"""

from typing import Any, Optional, Dict, List
from datetime import datetime, timedelta
from uuid import uuid4, UUID
import hashlib
import random
import string


def generate_uuid() -> str:
    """
    Generate a new UUID string.

    Returns:
        UUID string
    """
    return str(uuid4())


def generate_random_string(length: int = 32, chars: Optional[str] = None) -> str:
    """
    Generate a random string.

    Args:
        length: Length of string to generate (default: 32)
        chars: Character set to use (default: alphanumeric)

    Returns:
        Random string

    Raises:
        ValueError: If length is less than 1
    """
    if length < 1:
        raise ValueError("Length must be at least 1")

    if chars is None:
        chars = string.ascii_letters + string.digits

    return "".join(random.choice(chars) for _ in range(length))


def generate_random_code(length: int = 6, numeric_only: bool = True) -> str:
    """
    Generate a random code (for verification codes, etc).

    Args:
        length: Length of code (default: 6)
        numeric_only: If True, use only digits (default: True)

    Returns:
        Random code

    Raises:
        ValueError: If length is less than 1
    """
    if length < 1:
        raise ValueError("Length must be at least 1")

    chars = string.digits if numeric_only else string.ascii_uppercase + string.digits
    return "".join(random.choice(chars) for _ in range(length))


def hash_string(value: str, algorithm: str = "sha256") -> str:
    """
    Hash a string.

    Args:
        value: String to hash
        algorithm: Hash algorithm (default: sha256)

    Returns:
        Hexadecimal hash string

    Raises:
        ValueError: If value is empty
    """
    if not value:
        raise ValueError("Value cannot be empty")

    return hashlib.new(algorithm, value.encode()).hexdigest()


def now_utc() -> datetime:
    """
    Get current UTC datetime.

    Returns:
        Current datetime in UTC
    """
    return datetime.utcnow()


def add_timedelta(dt: datetime, **kwargs) -> datetime:
    """
    Add time delta to datetime.

    Args:
        dt: Base datetime
        **kwargs: Arguments for timedelta (days, hours, minutes, seconds, etc)

    Returns:
        New datetime with added delta

    Raises:
        ValueError: If dt is not a datetime
    """
    if not isinstance(dt, datetime):
        raise ValueError("dt must be a datetime object")

    return dt + timedelta(**kwargs)


def format_datetime(dt: datetime, format: str = "%Y-%m-%d %H:%M:%S") -> str:
    """
    Format datetime to string.

    Args:
        dt: Datetime to format
        format: Format string (default: ISO format)

    Returns:
        Formatted datetime string

    Raises:
        ValueError: If dt is not a datetime
    """
    if not isinstance(dt, datetime):
        raise ValueError("dt must be a datetime object")

    return dt.strftime(format)


def parse_datetime(value: str, format: str = "%Y-%m-%d %H:%M:%S") -> datetime:
    """
    Parse string to datetime.

    Args:
        value: String to parse
        format: Format string

    Returns:
        Parsed datetime

    Raises:
        ValueError: If string cannot be parsed
    """
    try:
        return datetime.strptime(value, format)
    except ValueError as e:
        raise ValueError(f"Cannot parse '{value}' as datetime: {str(e)}")


def chunk_list(items: List[Any], chunk_size: int) -> List[List[Any]]:
    """
    Split list into chunks.

    Args:
        items: List to split
        chunk_size: Size of each chunk

    Returns:
        List of chunks

    Raises:
        ValueError: If chunk_size is less than 1
    """
    if chunk_size < 1:
        raise ValueError("chunk_size must be at least 1")

    return [items[i : i + chunk_size] for i in range(0, len(items), chunk_size)]


def flatten_dict(d: Dict[str, Any], parent_key: str = "", sep: str = ".") -> Dict[str, Any]:
    """
    Flatten nested dictionary.

    Args:
        d: Dictionary to flatten
        parent_key: Parent key prefix (for recursion)
        sep: Separator for nested keys (default: ".")

    Returns:
        Flattened dictionary

    Raises:
        TypeError: If d is not a dictionary
    """
    if not isinstance(d, dict):
        raise TypeError("d must be a dictionary")

    items = []
    for k, v in d.items():
        new_key = f"{parent_key}{sep}{k}" if parent_key else k
        if isinstance(v, dict):
            items.extend(flatten_dict(v, new_key, sep=sep).items())
        else:
            items.append((new_key, v))
    return dict(items)


def safe_get(d: Dict[str, Any], key: str, default: Any = None) -> Any:
    """
    Safely get value from dictionary with dot notation.

    Args:
        d: Dictionary to get from
        key: Key (supports dot notation for nested keys)
        default: Default value if key not found

    Returns:
        Value or default

    Example:
        safe_get({"a": {"b": 1}}, "a.b")  # Returns 1
        safe_get({"a": {"b": 1}}, "a.c")  # Returns None
    """
    if not isinstance(d, dict):
        return default

    keys = key.split(".")
    value = d

    for k in keys:
        if isinstance(value, dict):
            value = value.get(k)
            if value is None:
                return default
        else:
            return default

    return value if value is not None else default


def merge_dicts(*dicts: Dict[str, Any]) -> Dict[str, Any]:
    """
    Merge multiple dictionaries.

    Args:
        *dicts: Dictionaries to merge

    Returns:
        Merged dictionary

    Note:
        Later dictionaries override earlier ones
    """
    result = {}
    for d in dicts:
        if isinstance(d, dict):
            result.update(d)
    return result
