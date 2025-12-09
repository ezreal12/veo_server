"""
Integration tests for utils module.

Tests covering utils functions working together.
"""

import pytest

from app.utils import (
    validate_email,
    validate_password,
    validate_username,
    generate_uuid,
    generate_random_code,
    hash_string,
    safe_get,
    merge_dicts,
)


@pytest.mark.integration
class TestValidatorIntegration:
    """Test validators working together."""

    def test_complete_signup_validation(self):
        """Test validating complete signup data.

        Test: validation flow
        Given: signup data
        When: validating each field
        Then: all fields validate correctly
        """
        email = "user@example.com"
        password = "Secure@Pass2025"
        username = "john_doe"

        assert validate_email(email) is True
        assert validate_password(password) is True
        assert validate_username(username) is True

    def test_validation_failure_handling(self):
        """Test handling validation failures.

        Test: error handling
        Given: invalid data
        When: validating
        Then: returns False or raises error
        """
        invalid_email = "not-an-email"
        weak_password = "weak"
        invalid_username = "a"

        assert validate_email(invalid_email) is False
        assert validate_password(weak_password) is False
        assert validate_username(invalid_username) is False


@pytest.mark.integration
class TestHelperIntegration:
    """Test helper functions working together."""

    def test_user_data_generation(self):
        """Test generating complete user data.

        Test: data generation
        Given: no inputs
        When: generating user data
        Then: all components are unique and valid
        """
        user_id = generate_uuid()
        verification_code = generate_random_code(6)
        password_hash = hash_string("password")

        assert user_id is not None
        assert len(verification_code) == 6
        assert verification_code.isdigit()
        assert len(password_hash) > 0

    def test_nested_data_manipulation(self):
        """Test working with nested data structures.

        Test: data manipulation
        Given: nested dictionary
        When: merging and accessing
        Then: operations work correctly
        """
        user_data = {
            "id": "123",
            "profile": {"name": "John", "age": 30}
        }
        extra_data = {"role": "admin", "status": "active"}

        merged = merge_dicts(user_data, extra_data)

        assert safe_get(merged, "profile.name") == "John"
        assert safe_get(merged, "role") == "admin"
        assert safe_get(merged, "profile.age") == 30


@pytest.mark.integration
class TestDataConversionFlow:
    """Test data type conversion workflows."""

    def test_user_data_conversion(self):
        """Test converting user data between types.

        Test: conversion flow
        Given: mixed type user data
        When: converting
        Then: all types are correct
        """
        from app.utils import to_str, to_int, to_bool

        user_id = "550e8400"
        age_str = "30"
        is_active_str = "true"

        user_id_str = to_str(user_id)
        age_int = to_int(age_str)
        is_active = to_bool(is_active_str)

        assert isinstance(user_id_str, str)
        assert isinstance(age_int, int)
        assert isinstance(is_active, bool)
        assert age_int == 30
        assert is_active is True


@pytest.mark.integration
class TestSecurityIntegration:
    """Test security functions with utils."""

    def test_password_hashing_with_validators(self):
        """Test password validation and hashing together.

        Test: security flow
        Given: password
        When: validating and hashing
        Then: both operations succeed
        """
        password = "Secure@Pass2025"

        assert validate_password(password) is True

        from app.core.security import hash_password, verify_password
        hashed = hash_password(password)

        assert verify_password(password, hashed) is True

    def test_token_generation_with_uuid(self):
        """Test generating token for user with UUID.

        Test: security flow
        Given: user UUID
        When: creating token
        Then: token is valid
        """
        user_id = generate_uuid()

        from app.core.security import create_access_token, verify_token
        token = create_access_token(user_id)

        payload = verify_token(token)
        assert payload["user_id"] == user_id
