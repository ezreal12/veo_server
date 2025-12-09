"""Tests for app.utils.validators module."""

import pytest
from app.utils.validators import (
    validate_email,
    validate_password,
    validate_username,
    validate_credit_amount,
)


@pytest.mark.unit
class TestValidators:
    """Test validation functions."""

    def test_validate_email_accepts_valid_email(self):
        """Test validate_email accepts valid email."""
        assert validate_email("user@example.com") is True

    def test_validate_email_rejects_invalid_email(self):
        """Test validate_email rejects invalid email."""
        assert validate_email("invalid-email") is False
        assert validate_email("@example.com") is False

    def test_validate_password_requires_8_chars(self):
        """Test password must be at least 8 characters."""
        assert validate_password("Short1!") is False
        assert validate_password("LongPass1!") is True

    def test_validate_password_requires_uppercase(self):
        """Test password must contain uppercase."""
        assert validate_password("lowercase1!") is False

    def test_validate_password_requires_lowercase(self):
        """Test password must contain lowercase."""
        assert validate_password("UPPERCASE1!") is False

    def test_validate_password_requires_digit(self):
        """Test password must contain digit."""
        assert validate_password("NoDigit!abc") is False

    def test_validate_password_requires_special_char(self):
        """Test password must contain special character."""
        assert validate_password("NoSpecial1abc") is False

    def test_validate_username_accepts_valid_username(self):
        """Test validate_username accepts valid username."""
        assert validate_username("valid_user-123") is True

    def test_validate_username_rejects_short_username(self):
        """Test username must be at least 3 characters."""
        assert validate_username("ab") is False

    def test_validate_credit_amount_accepts_valid_amount(self):
        """Test validate_credit_amount accepts valid amount."""
        assert validate_credit_amount(100) is True
        assert validate_credit_amount(1_000_000) is True
