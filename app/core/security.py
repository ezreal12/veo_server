"""
VEO Server - Security Utilities

JWT token 생성/검증, 비밀번호 해싱, 암호화 관련 유틸리티
"""

from datetime import datetime, timedelta
from typing import Optional, Any
from uuid import UUID

import bcrypt
from jose import JWTError, jwt

from app.core.config import settings
from app.core.exceptions import TokenExpired, InvalidCredentials


# ============================================================================
# Password Utilities
# ============================================================================

def hash_password(password: str) -> str:
    """
    Hash a password using bcrypt.

    Args:
        password: Plain text password

    Returns:
        Hashed password

    Raises:
        ValueError: If password is empty
    """
    if not password:
        raise ValueError("Password cannot be empty")

    # Convert to bytes and hash
    password_bytes = password.encode('utf-8')
    salt = bcrypt.gensalt(rounds=settings.BCRYPT_ROUNDS)
    hashed = bcrypt.hashpw(password_bytes, salt)

    return hashed.decode('utf-8')


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    Verify a plain password against a hashed password.

    Args:
        plain_password: Plain text password
        hashed_password: Hashed password

    Returns:
        True if password matches, False otherwise
    """
    if not plain_password or not hashed_password:
        return False

    try:
        password_bytes = plain_password.encode('utf-8')
        hashed_bytes = hashed_password.encode('utf-8')
        return bcrypt.checkpw(password_bytes, hashed_bytes)
    except Exception:
        return False


# ============================================================================
# JWT Token Utilities
# ============================================================================

def create_access_token(
    user_id: str,
    role: str = "user",
    expires_delta: Optional[timedelta] = None,
) -> str:
    """
    Create a JWT access token.

    Args:
        user_id: User ID
        role: User role (default: "user")
        expires_delta: Token expiration time (default: 15 minutes)

    Returns:
        Encoded JWT token

    Raises:
        ValueError: If user_id is empty
    """
    if not user_id:
        raise ValueError("user_id cannot be empty")

    now = datetime.utcnow()
    expires_delta = expires_delta or timedelta(
        minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES
    )
    expire = now + expires_delta

    payload = {
        "user_id": str(user_id),
        "role": role,
        "iat": now,
        "exp": expire,
        "iss": "veo-server",
        "type": "access",
    }

    encoded_jwt = jwt.encode(
        payload,
        settings.JWT_SECRET_KEY,
        algorithm=settings.JWT_ALGORITHM,
    )
    return encoded_jwt


def create_refresh_token(
    user_id: str,
    expires_delta: Optional[timedelta] = None,
) -> str:
    """
    Create a JWT refresh token.

    Args:
        user_id: User ID
        expires_delta: Token expiration time (default: 7 days)

    Returns:
        Encoded JWT token

    Raises:
        ValueError: If user_id is empty
    """
    if not user_id:
        raise ValueError("user_id cannot be empty")

    now = datetime.utcnow()
    expires_delta = expires_delta or timedelta(
        days=settings.REFRESH_TOKEN_EXPIRE_DAYS
    )
    expire = now + expires_delta

    payload = {
        "user_id": str(user_id),
        "iat": now,
        "exp": expire,
        "iss": "veo-server",
        "type": "refresh",
    }

    encoded_jwt = jwt.encode(
        payload,
        settings.JWT_SECRET_KEY,
        algorithm=settings.JWT_ALGORITHM,
    )
    return encoded_jwt


def verify_token(token: str) -> dict[str, Any]:
    """
    Verify and decode a JWT token.

    Args:
        token: JWT token string

    Returns:
        Decoded token payload

    Raises:
        JWTError: If token is invalid or expired
        TokenExpired: If token has expired
    """
    if not token:
        raise ValueError("Token cannot be empty")

    try:
        payload = jwt.decode(
            token,
            settings.JWT_SECRET_KEY,
            algorithms=[settings.JWT_ALGORITHM],
        )
        return payload
    except JWTError as e:
        if "exp" in str(e).lower():
            raise TokenExpired("Token has expired")
        raise


def decode_token(token: str) -> dict[str, Any]:
    """
    Decode a JWT token without verification.

    WARNING: This should only be used for debugging or when you've
    already verified the token elsewhere.

    Args:
        token: JWT token string

    Returns:
        Decoded token payload

    Raises:
        JWTError: If token cannot be decoded
    """
    if not token:
        raise ValueError("Token cannot be empty")

    try:
        payload = jwt.decode(
            token,
            options={"verify_signature": False},
        )
        return payload
    except JWTError:
        raise


def is_token_expired(token: str) -> bool:
    """
    Check if a token has expired.

    Args:
        token: JWT token string

    Returns:
        True if token is expired, False otherwise
    """
    if not token:
        return True

    try:
        payload = jwt.decode(
            token,
            settings.JWT_SECRET_KEY,
            algorithms=[settings.JWT_ALGORITHM],
        )
        exp = payload.get("exp")
        if not exp:
            return True
        return datetime.utcfromtimestamp(exp) < datetime.utcnow()
    except JWTError:
        return True
