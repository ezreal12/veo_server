"""Tests for app.core.security module."""

import pytest
import jwt
from datetime import timedelta
from uuid import uuid4
from app.core.security import (
    hash_password,
    verify_password,
    create_access_token,
    create_refresh_token,
    verify_token,
)
from app.core.config import settings


@pytest.mark.unit
class TestPasswordHashing:
    """Test password hashing functions."""

    def test_hash_password_returns_string(self):
        """Test hash_password returns a hashed string."""
        password = "MySecurePassword123!"
        hashed = hash_password(password)
        assert isinstance(hashed, str)
        assert hashed != password

    def test_hash_password_produces_different_hash_each_time(self):
        """Test hash_password produces different hashes (due to salt)."""
        password = "MySecurePassword123!"
        hash1 = hash_password(password)
        hash2 = hash_password(password)
        assert hash1 != hash2

    def test_verify_password_returns_true_for_correct_password(self):
        """Test verify_password returns True for correct password."""
        password = "MySecurePassword123!"
        hashed = hash_password(password)
        assert verify_password(password, hashed) is True

    def test_verify_password_returns_false_for_wrong_password(self):
        """Test verify_password returns False for wrong password."""
        password = "MySecurePassword123!"
        wrong_password = "WrongPassword456!"
        hashed = hash_password(password)
        assert verify_password(wrong_password, hashed) is False

    def test_hash_password_bcrypt_12_rounds(self):
        """Test password is hashed with bcrypt 12 rounds."""
        password = "TestPassword123!"
        hashed = hash_password(password)
        assert hashed.startswith("$2b$12$")


@pytest.mark.unit
class TestJWTTokens:
    """Test JWT token creation and verification."""

    def test_create_access_token_returns_string(self):
        """Test create_access_token returns a JWT string."""
        user_id = uuid4()
        token = create_access_token(user_id=str(user_id))
        assert isinstance(token, str)
        assert len(token) > 0
        assert token.count(".") == 2

    def test_create_access_token_default_expiration_15_minutes(self):
        """Test access token defaults to 15 minute expiration."""
        user_id = uuid4()
        token = create_access_token(user_id=str(user_id))
        decoded = jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=["HS256"])
        assert "exp" in decoded
        assert "iat" in decoded
        exp_delta = decoded["exp"] - decoded["iat"]
        assert 14 * 60 <= exp_delta <= 16 * 60

    def test_create_access_token_custom_expiration(self):
        """Test create_access_token accepts custom expiration."""
        user_id = uuid4()
        custom_delta = timedelta(minutes=30)
        token = create_access_token(user_id=str(user_id), expires_delta=custom_delta)
        decoded = jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=["HS256"])
        exp_delta = decoded["exp"] - decoded["iat"]
        assert 29 * 60 <= exp_delta <= 31 * 60

    def test_create_access_token_contains_user_id(self):
        """Test access token payload contains user_id."""
        user_id = uuid4()
        user_id_str = str(user_id)
        token = create_access_token(user_id=user_id_str)
        decoded = jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=["HS256"])
        assert decoded["user_id"] == user_id_str

    def test_create_refresh_token_returns_string(self):
        """Test create_refresh_token returns a JWT string."""
        user_id = uuid4()
        token = create_refresh_token(user_id=str(user_id))
        assert isinstance(token, str)
        assert len(token) > 0

    def test_create_refresh_token_default_expiration_7_days(self):
        """Test refresh token defaults to 7 day expiration."""
        user_id = uuid4()
        token = create_refresh_token(user_id=str(user_id))
        decoded = jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=["HS256"])
        exp_delta = decoded["exp"] - decoded["iat"]
        assert 604_400 <= exp_delta <= 605_000

    def test_verify_token_decodes_valid_token(self):
        """Test verify_token successfully decodes valid token."""
        user_id = uuid4()
        user_id_str = str(user_id)
        token = create_access_token(user_id=user_id_str)
        decoded = verify_token(token)
        assert decoded["user_id"] == user_id_str

    def test_verify_token_raises_on_invalid_token(self):
        """Test verify_token raises exception for invalid token."""
        from jose import JWTError
        invalid_token = "invalid.jwt.token"
        with pytest.raises(JWTError):
            verify_token(invalid_token)

    def test_verify_token_raises_on_expired_token(self):
        """Test verify_token raises exception for expired token."""
        from app.core.exceptions import TokenExpired
        user_id = uuid4()
        expired_token = create_access_token(
            user_id=str(user_id),
            expires_delta=timedelta(seconds=-1)
        )
        with pytest.raises(TokenExpired):
            verify_token(expired_token)

    def test_get_user_id_from_token(self):
        """Test extracting user_id from token."""
        user_id = uuid4()
        user_id_str = str(user_id)
        token = create_access_token(user_id=user_id_str)
        decoded = verify_token(token)
        extracted_id = decoded["user_id"]
        assert extracted_id == user_id_str

    def test_get_user_id_from_token_raises_on_invalid_token(self):
        """Test extracting user_id from invalid token raises exception."""
        from jose import JWTError
        with pytest.raises(JWTError):
            verify_token("invalid.token")

    def test_token_uses_hs256_algorithm(self):
        """Test token uses HS256 algorithm."""
        user_id = uuid4()
        token = create_access_token(user_id=str(user_id))
        header = jwt.get_unverified_header(token)
        assert header["alg"] == "HS256"
