"""
Tests for app.utils.validators module.

Data validation function tests.
"""

import pytest

from app.utils.validators import (
    validate_email,
    validate_password,
    validate_username,
    validate_credit_amount,
    validate_video_duration,
    validate_payment_amount,
)


@pytest.mark.unit
class TestEmailValidation:
    """Test email validation."""

    def test_validate_email_valid_format(self):
        """Test valid email format.

        Test: email validation
        Given: valid email address
        When: calling validate_email()
        Then: returns True
        """
        assert validate_email("user@example.com") is True
        assert validate_email("test.user@company.co.uk") is True

    def test_validate_email_invalid_format(self):
        """Test invalid email format.

        Test: email validation
        Given: invalid email format
        When: calling validate_email()
        Then: returns False
        """
        assert validate_email("invalid.email") is False
        assert validate_email("@example.com") is False
        assert validate_email("user@") is False

    def test_validate_email_empty_raises_error(self):
        """Test empty email raises error.

        Test: validation error
        Given: empty string
        When: calling validate_email()
        Then: raises ValueError
        """
        with pytest.raises(ValueError):
            validate_email("")

    def test_validate_email_none_raises_error(self):
        """Test None email raises error.

        Test: validation error
        Given: None value
        When: calling validate_email()
        Then: raises ValueError
        """
        with pytest.raises(ValueError):
            validate_email(None)

    def test_validate_email_not_string_raises_error(self):
        """Test non-string email raises error.

        Test: type validation
        Given: non-string value
        When: calling validate_email()
        Then: raises TypeError
        """
        with pytest.raises(TypeError):
            validate_email(123)

    def test_validate_email_length_boundaries(self):
        """Test email length validation.

        Test: length validation
        Given: very short and very long emails
        When: validating
        Then: respects min/max length
        """
        assert validate_email("a@b.c") is False  # Too short
        long_email = "a" * 250 + "@example.com"
        assert validate_email(long_email) is False  # Too long


@pytest.mark.unit
class TestPasswordValidation:
    """Test password validation."""

    def test_validate_password_valid_strong(self):
        """Test valid strong password.

        Test: password strength
        Given: password with uppercase, lowercase, digit, special char
        When: calling validate_password()
        Then: returns True
        """
        assert validate_password("MyPassword123!") is True
        assert validate_password("Secure@Pass2025") is True

    def test_validate_password_missing_uppercase(self):
        """Test password without uppercase.

        Test: password requirements
        Given: password without uppercase letter
        When: validating
        Then: returns False
        """
        assert validate_password("mypassword123!") is False

    def test_validate_password_missing_lowercase(self):
        """Test password without lowercase.

        Test: password requirements
        Given: password without lowercase letter
        When: validating
        Then: returns False
        """
        assert validate_password("MYPASSWORD123!") is False

    def test_validate_password_missing_digit(self):
        """Test password without digit.

        Test: password requirements
        Given: password without digit
        When: validating
        Then: returns False
        """
        assert validate_password("MyPassword!") is False

    def test_validate_password_missing_special_char(self):
        """Test password without special character.

        Test: password requirements
        Given: password without special character
        When: validating
        Then: returns False
        """
        assert validate_password("MyPassword123") is False

    def test_validate_password_empty_raises_error(self):
        """Test empty password raises error.

        Test: validation error
        Given: empty string
        When: calling validate_password()
        Then: raises ValueError
        """
        with pytest.raises(ValueError):
            validate_password("")

    def test_validate_password_none_raises_error(self):
        """Test None password raises error.

        Test: validation error
        Given: None value
        When: calling validate_password()
        Then: raises ValueError
        """
        with pytest.raises(ValueError):
            validate_password(None)

    def test_validate_password_too_short(self):
        """Test password too short.

        Test: length validation
        Given: password shorter than 8 characters
        When: validating
        Then: returns False
        """
        assert validate_password("Pass1!a") is False

    def test_validate_password_too_long(self):
        """Test password too long.

        Test: length validation
        Given: password longer than 128 characters
        When: validating
        Then: returns False
        """
        long_password = "A" + "a" + "1" + "!" + "x" * 200
        assert validate_password(long_password) is False


@pytest.mark.unit
class TestUsernameValidation:
    """Test username validation."""

    def test_validate_username_valid(self):
        """Test valid username.

        Test: username format
        Given: valid username
        When: calling validate_username()
        Then: returns True
        """
        assert validate_username("user123") is True
        assert validate_username("user_name") is True
        assert validate_username("user-name") is True

    def test_validate_username_empty_raises_error(self):
        """Test empty username raises error.

        Test: validation error
        Given: empty string
        When: calling validate_username()
        Then: raises ValueError
        """
        with pytest.raises(ValueError):
            validate_username("")

    def test_validate_username_too_short(self):
        """Test username too short.

        Test: length validation
        Given: username with less than 3 characters
        When: validating
        Then: returns False
        """
        assert validate_username("ab") is False

    def test_validate_username_too_long(self):
        """Test username too long.

        Test: length validation
        Given: username with more than 32 characters
        When: validating
        Then: returns False
        """
        assert validate_username("a" * 33) is False

    def test_validate_username_invalid_characters(self):
        """Test username with invalid characters.

        Test: character validation
        Given: username with special characters
        When: validating
        Then: returns False
        """
        assert validate_username("user@name") is False
        assert validate_username("user.name") is False


@pytest.mark.unit
class TestCreditValidation:
    """Test credit amount validation."""

    def test_validate_credit_amount_positive(self):
        """Test positive credit amount.

        Test: amount validation
        Given: positive integer
        When: calling validate_credit_amount()
        Then: returns True
        """
        assert validate_credit_amount(100) is True
        assert validate_credit_amount(1) is True

    def test_validate_credit_amount_zero(self):
        """Test zero credit amount.

        Test: amount validation
        Given: zero
        When: validating
        Then: returns False
        """
        assert validate_credit_amount(0) is False

    def test_validate_credit_amount_negative(self):
        """Test negative credit amount.

        Test: amount validation
        Given: negative integer
        When: validating
        Then: returns False
        """
        assert validate_credit_amount(-100) is False

    def test_validate_credit_amount_not_integer_raises_error(self):
        """Test non-integer credit raises error.

        Test: type validation
        Given: non-integer value
        When: calling validate_credit_amount()
        Then: raises TypeError
        """
        with pytest.raises(TypeError):
            validate_credit_amount("100")

    def test_validate_credit_amount_float_raises_error(self):
        """Test float credit raises error.

        Test: type validation
        Given: float value
        When: calling validate_credit_amount()
        Then: raises TypeError
        """
        with pytest.raises(TypeError):
            validate_credit_amount(100.5)


@pytest.mark.unit
class TestVideoValidation:
    """Test video duration and payment validation."""

    def test_validate_video_duration_valid(self):
        """Test valid video duration.

        Test: duration validation
        Given: valid duration in seconds
        When: calling validate_video_duration()
        Then: returns True
        """
        assert validate_video_duration(10) is True
        assert validate_video_duration(60) is True

    def test_validate_video_duration_too_short(self):
        """Test video duration too short.

        Test: duration validation
        Given: duration less than 1 second
        When: validating
        Then: returns False
        """
        assert validate_video_duration(0) is False

    def test_validate_video_duration_too_long(self):
        """Test video duration too long.

        Test: duration validation
        Given: duration more than 120 seconds
        When: validating
        Then: returns False
        """
        assert validate_video_duration(121) is False

    def test_validate_payment_amount_valid(self):
        """Test valid payment amount.

        Test: payment validation
        Given: positive amount in cents
        When: calling validate_payment_amount()
        Then: returns True
        """
        assert validate_payment_amount(1000) is True
        assert validate_payment_amount(1) is True

    def test_validate_payment_amount_zero(self):
        """Test zero payment amount.

        Test: payment validation
        Given: zero
        When: validating
        Then: returns False
        """
        assert validate_payment_amount(0) is False

    def test_validate_payment_amount_negative(self):
        """Test negative payment amount.

        Test: payment validation
        Given: negative amount
        When: validating
        Then: returns False
        """
        assert validate_payment_amount(-100) is False
