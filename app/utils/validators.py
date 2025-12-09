"""
VEO Server - Validators

데이터 유효성 검증 함수
"""

import re
from typing import Optional

from app.utils.constants import (
    EMAIL_PATTERN,
    USERNAME_PATTERN,
    PASSWORD_MIN_LENGTH,
    PASSWORD_MAX_LENGTH,
    USERNAME_MIN_LENGTH,
    USERNAME_MAX_LENGTH,
    EMAIL_MIN_LENGTH,
    EMAIL_MAX_LENGTH,
)


def validate_email(email: str) -> bool:
    """
    Validate email address format.

    Args:
        email: Email address to validate

    Returns:
        True if valid, False otherwise

    Raises:
        ValueError: If email is None or empty
    """
    if not email:
        raise ValueError("Email cannot be empty")

    if not isinstance(email, str):
        raise TypeError("Email must be a string")

    if len(email) < EMAIL_MIN_LENGTH or len(email) > EMAIL_MAX_LENGTH:
        return False

    return bool(re.match(EMAIL_PATTERN, email))


def validate_password(password: str) -> bool:
    """
    Validate password strength.

    Requirements:
    - 8-128 characters
    - At least one uppercase letter
    - At least one lowercase letter
    - At least one digit
    - At least one special character

    Args:
        password: Password to validate

    Returns:
        True if valid, False otherwise

    Raises:
        ValueError: If password is None or empty
    """
    if not password:
        raise ValueError("Password cannot be empty")

    if not isinstance(password, str):
        raise TypeError("Password must be a string")

    if len(password) < PASSWORD_MIN_LENGTH or len(password) > PASSWORD_MAX_LENGTH:
        return False

    has_upper = any(c.isupper() for c in password)
    has_lower = any(c.islower() for c in password)
    has_digit = any(c.isdigit() for c in password)
    has_special = any(not c.isalnum() for c in password)

    return has_upper and has_lower and has_digit and has_special


def validate_username(username: str) -> bool:
    """
    Validate username format.

    Requirements:
    - 3-32 characters
    - Only alphanumeric, underscore, hyphen
    - Must start with alphanumeric

    Args:
        username: Username to validate

    Returns:
        True if valid, False otherwise

    Raises:
        ValueError: If username is None or empty
    """
    if not username:
        raise ValueError("Username cannot be empty")

    if not isinstance(username, str):
        raise TypeError("Username must be a string")

    if len(username) < USERNAME_MIN_LENGTH or len(username) > USERNAME_MAX_LENGTH:
        return False

    return bool(re.match(USERNAME_PATTERN, username))


def validate_credit_amount(amount: int) -> bool:
    """
    Validate credit amount.

    Args:
        amount: Credit amount to validate

    Returns:
        True if valid, False otherwise

    Raises:
        TypeError: If amount is not an integer
    """
    if not isinstance(amount, int):
        raise TypeError("Amount must be an integer")

    return amount > 0


def validate_video_duration(duration: int) -> bool:
    """
    Validate video duration in seconds.

    Args:
        duration: Duration in seconds to validate

    Returns:
        True if valid, False otherwise

    Raises:
        TypeError: If duration is not an integer
    """
    if not isinstance(duration, int):
        raise TypeError("Duration must be an integer")

    from app.utils.constants import VIDEO_DURATION_MIN, VIDEO_DURATION_MAX
    return VIDEO_DURATION_MIN <= duration <= VIDEO_DURATION_MAX


def validate_payment_amount(amount_cents: int) -> bool:
    """
    Validate payment amount in cents.

    Args:
        amount_cents: Amount in cents to validate

    Returns:
        True if valid, False otherwise

    Raises:
        TypeError: If amount_cents is not an integer
    """
    if not isinstance(amount_cents, int):
        raise TypeError("Amount must be an integer")

    return amount_cents > 0
