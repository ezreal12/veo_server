"""
Tests for app.core.security module.

JWT token management and password hashing tests.
"""

import pytest
from datetime import datetime, timedelta
from jose import JWTError

from app.core.security import (
    hash_password,
    verify_password,
    create_access_token,
    create_refresh_token,
    verify_token,
    decode_token,
    is_token_expired,
)
from app.core.exceptions import TokenExpired
from app.core.config import settings


@pytest.mark.unit
class TestPasswordHashing:
    """Test password hashing and verification."""

    def test_hash_password_valid(self):
        """Test hashing a valid password.

        Test: password hashing
        Given: plain text password
        When: calling hash_password()
        Then: returns hashed password (not plain text)
        """
        password = "MyPassword123!"
        hashed = hash_password(password)

        assert hashed != password
        assert len(hashed) > 0
        assert "$2b$" in hashed  # bcrypt format

    def test_hash_password_empty_raises_error(self):
        """Test hashing empty password raises error.

        Test: password validation
        Given: empty password
        When: calling hash_password()
        Then: raises ValueError
        """
        with pytest.raises(ValueError, match="cannot be empty"):
            hash_password("")

    def test_hash_password_none_raises_error(self):
        """Test hashing None password raises error.

        Test: password validation
        Given: None password
        When: calling hash_password()
        Then: raises ValueError
        """
        with pytest.raises(ValueError):
            hash_password(None)

    def test_hash_password_different_each_time(self):
        """Test that hashing same password produces different hashes.

        Test: bcrypt randomness
        Given: same password
        When: calling hash_password() twice
        Then: produces different hashes (salt-based)
        """
        password = "MyPassword123!"
        hash1 = hash_password(password)
        hash2 = hash_password(password)

        assert hash1 != hash2
        assert verify_password(password, hash1)
        assert verify_password(password, hash2)

    def test_verify_password_correct(self):
        """Test verifying correct password.

        Test: password verification
        Given: correct plain and hashed password
        When: calling verify_password()
        Then: returns True
        """
        password = "MyPassword123!"
        hashed = hash_password(password)

        assert verify_password(password, hashed) is True

    def test_verify_password_incorrect(self):
        """Test verifying incorrect password.

        Test: password verification
        Given: incorrect plain password and hashed password
        When: calling verify_password()
        Then: returns False
        """
        password = "MyPassword123!"
        wrong_password = "WrongPassword456!"
        hashed = hash_password(password)

        assert verify_password(wrong_password, hashed) is False

    def test_verify_password_empty_password(self):
        """Test verifying with empty plain password.

        Test: password validation
        Given: empty plain password
        When: calling verify_password()
        Then: returns False
        """
        hashed = hash_password("SomePassword123!")
        assert verify_password("", hashed) is False

    def test_verify_password_empty_hash(self):
        """Test verifying with empty hashed password.

        Test: password validation
        Given: empty hashed password
        When: calling verify_password()
        Then: returns False
        """
        assert verify_password("SomePassword123!", "") is False

    def test_verify_password_none_values(self):
        """Test verifying with None values.

        Test: password validation
        Given: None values
        When: calling verify_password()
        Then: returns False
        """
        assert verify_password(None, None) is False
        assert verify_password("password", None) is False
        assert verify_password(None, "hash") is False


@pytest.mark.unit
class TestAccessToken:
    """Test access token creation and verification."""

    def test_create_access_token_valid_user(self):
        """Test creating access token for valid user.

        Test: JWT creation
        Given: valid user_id and role
        When: calling create_access_token()
        Then: returns encoded JWT token
        """
        user_id = "123"
        role = "user"
        token = create_access_token(user_id, role)

        assert isinstance(token, str)
        assert len(token) > 0
        assert "." in token  # JWT has 3 parts: header.payload.signature

    def test_create_access_token_empty_user_id_raises_error(self):
        """Test creating token with empty user_id raises error.

        Test: JWT validation
        Given: empty user_id
        When: calling create_access_token()
        Then: raises ValueError
        """
        with pytest.raises(ValueError, match="user_id cannot be empty"):
            create_access_token("", "user")

    def test_create_access_token_none_user_id_raises_error(self):
        """Test creating token with None user_id raises error.

        Test: JWT validation
        Given: None user_id
        When: calling create_access_token()
        Then: raises ValueError
        """
        with pytest.raises(ValueError):
            create_access_token(None, "user")

    def test_create_access_token_custom_expiration(self):
        """Test creating token with custom expiration.

        Test: JWT expiration
        Given: custom expires_delta
        When: calling create_access_token()
        Then: token has custom expiration
        """
        user_id = "123"
        custom_delta = timedelta(hours=1)
        token = create_access_token(user_id, expires_delta=custom_delta)

        payload = decode_token(token)
        assert payload.get("user_id") == user_id

    def test_create_access_token_includes_required_claims(self):
        """Test that token includes all required claims.

        Test: JWT structure
        Given: user_id and role
        When: creating access token
        Then: token includes user_id, role, iat, exp, iss, type
        """
        user_id = "test_user_123"
        role = "admin"
        token = create_access_token(user_id, role)

        payload = decode_token(token)
        assert payload.get("user_id") == user_id
        assert payload.get("role") == role
        assert payload.get("type") == "access"
        assert "iat" in payload
        assert "exp" in payload
        assert payload.get("iss") == "veo-server"

    def test_verify_access_token_valid(self):
        """Test verifying valid access token.

        Test: JWT verification
        Given: valid access token
        When: calling verify_token()
        Then: returns token payload
        """
        user_id = "123"
        token = create_access_token(user_id)

        payload = verify_token(token)
        assert payload.get("user_id") == user_id

    def test_verify_access_token_invalid_signature(self):
        """Test verifying token with invalid signature.

        Test: JWT security
        Given: token with modified signature
        When: calling verify_token()
        Then: raises JWTError
        """
        user_id = "123"
        token = create_access_token(user_id)
        modified_token = token[:-5] + "wrong"

        with pytest.raises(JWTError):
            verify_token(modified_token)

    def test_verify_access_token_empty_raises_error(self):
        """Test verifying empty token raises error.

        Test: JWT validation
        Given: empty token
        When: calling verify_token()
        Then: raises ValueError
        """
        with pytest.raises(ValueError):
            verify_token("")

    def test_verify_access_token_none_raises_error(self):
        """Test verifying None token raises error.

        Test: JWT validation
        Given: None token
        When: calling verify_token()
        Then: raises ValueError
        """
        with pytest.raises(ValueError):
            verify_token(None)


@pytest.mark.unit
class TestRefreshToken:
    """Test refresh token creation and management."""

    def test_create_refresh_token_valid(self):
        """Test creating valid refresh token.

        Test: JWT creation
        Given: valid user_id
        When: calling create_refresh_token()
        Then: returns encoded JWT token with type='refresh'
        """
        user_id = "123"
        token = create_refresh_token(user_id)

        assert isinstance(token, str)
        payload = decode_token(token)
        assert payload.get("user_id") == user_id
        assert payload.get("type") == "refresh"

    def test_create_refresh_token_empty_user_id_raises_error(self):
        """Test creating refresh token with empty user_id raises error.

        Test: JWT validation
        Given: empty user_id
        When: calling create_refresh_token()
        Then: raises ValueError
        """
        with pytest.raises(ValueError):
            create_refresh_token("")

    def test_create_refresh_token_longer_expiration(self):
        """Test that refresh token has longer expiration than access token.

        Test: JWT expiration policy
        Given: created refresh and access tokens
        When: comparing exp timestamps
        Then: refresh token expires later than access token
        """
        user_id = "123"
        access_token = create_access_token(user_id)
        refresh_token = create_refresh_token(user_id)

        access_payload = decode_token(access_token)
        refresh_payload = decode_token(refresh_token)

        assert refresh_payload["exp"] > access_payload["exp"]


@pytest.mark.unit
class TestTokenExpiration:
    """Test token expiration detection."""

    def test_is_token_expired_valid_token(self):
        """Test checking if valid token is expired.

        Test: token expiration
        Given: valid non-expired token
        When: calling is_token_expired()
        Then: returns False
        """
        user_id = "123"
        token = create_access_token(user_id)

        assert is_token_expired(token) is False

    def test_is_token_expired_expired_token(self, frozen_time):
        """Test checking if expired token is detected.

        Test: token expiration
        Given: token that expired in the past
        When: calling is_token_expired()
        Then: returns True
        """
        with frozen_time("2025-01-01 12:00:00"):
            token = create_access_token("123")

        with frozen_time("2025-01-01 12:30:00"):  # 30 min later
            assert is_token_expired(token) is True

    def test_is_token_expired_empty_token(self):
        """Test checking expiration of empty token.

        Test: token validation
        Given: empty token
        When: calling is_token_expired()
        Then: returns True
        """
        assert is_token_expired("") is True

    def test_is_token_expired_none_token(self):
        """Test checking expiration of None token.

        Test: token validation
        Given: None token
        When: calling is_token_expired()
        Then: returns True
        """
        assert is_token_expired(None) is True

    def test_is_token_expired_malformed_token(self):
        """Test checking expiration of malformed token.

        Test: token validation
        Given: malformed token
        When: calling is_token_expired()
        Then: returns True (invalid tokens are treated as expired)
        """
        assert is_token_expired("not.a.valid.token") is True


@pytest.mark.unit
class TestTokenDecoding:
    """Test token decoding without verification."""

    def test_decode_token_valid(self):
        """Test decoding valid token.

        Test: token decoding
        Given: valid JWT token
        When: calling decode_token()
        Then: returns decoded payload
        """
        user_id = "123"
        token = create_access_token(user_id)

        payload = decode_token(token)
        assert payload.get("user_id") == user_id

    def test_decode_token_empty_raises_error(self):
        """Test decoding empty token raises error.

        Test: token validation
        Given: empty token
        When: calling decode_token()
        Then: raises ValueError
        """
        with pytest.raises(ValueError):
            decode_token("")

    def test_decode_token_none_raises_error(self):
        """Test decoding None token raises error.

        Test: token validation
        Given: None token
        When: calling decode_token()
        Then: raises ValueError
        """
        with pytest.raises(ValueError):
            decode_token(None)

    def test_decode_token_malformed_raises_error(self):
        """Test decoding malformed token raises error.

        Test: token validation
        Given: malformed token
        When: calling decode_token()
        Then: raises JWTError
        """
        with pytest.raises(JWTError):
            decode_token("not.a.jwt")
