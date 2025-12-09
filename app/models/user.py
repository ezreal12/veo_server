"""User and UserCredentials models.

This module defines the User model (user information) and UserCredentials model
(authentication and login tracking).
"""

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, Column, DateTime, Enum, ForeignKey, Index, Integer, String
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import relationship

from app.models.base import BaseModel, UserRole, UserStatus

if TYPE_CHECKING:
    from app.models.credit import Credit, CreditTransaction
    from app.models.payment import Payment
    from app.models.video import Video
    from app.models.logging import AuditLog


class User(BaseModel):
    """User information model.

    Stores user account information including credentials, profile data,
    and current credit balance (denormalized for performance).
    """
    __tablename__ = "users"

    # Identifiers
    email = Column(String(254), unique=True, nullable=False, index=True)
    username = Column(String(32), unique=True, nullable=False, index=True)
    password_hash = Column(String(128), nullable=False)

    # Profile
    first_name = Column(String(128), nullable=True)
    last_name = Column(String(128), nullable=True)
    avatar_url = Column(String(2048), nullable=True)

    # Status
    role = Column(Enum(UserRole), default=UserRole.USER, nullable=False, index=True)
    status = Column(Enum(UserStatus), default=UserStatus.ACTIVE, nullable=False, index=True)
    is_email_verified = Column(Boolean, default=False, nullable=False)

    # Credits (denormalized from Credit table for performance)
    current_credits = Column(Integer, default=0, nullable=False)

    # Timestamps
    last_login_at = Column(DateTime(timezone=True), nullable=True)

    # Relationships (will be populated when other models are implemented)
    # Commenting out until Credit, CreditTransaction, Video, Payment, AuditLog are implemented
    # credit_account = relationship(
    #     "Credit",
    #     back_populates="user",
    #     uselist=False,
    #     cascade="all, delete-orphan"
    # )
    # credit_transactions = relationship(
    #     "CreditTransaction",
    #     back_populates="user",
    #     cascade="all, delete-orphan"
    # )
    # videos = relationship(
    #     "Video",
    #     back_populates="user",
    #     cascade="all, delete-orphan"
    # )
    # payments = relationship(
    #     "Payment",
    #     back_populates="user",
    #     cascade="all, delete-orphan"
    # )
    # audit_logs = relationship(
    #     "AuditLog",
    #     back_populates="user",
    #     cascade="all, delete-orphan"
    # )

    # Indexes
    __table_args__ = (
        Index("idx_users_email", "email"),
        Index("idx_users_username", "username"),
        Index("idx_users_status", "status"),
        Index("idx_users_role", "role"),
        Index("idx_users_created_at", "created_at"),
    )


class UserCredentials(BaseModel):
    """User credentials and login attempt tracking.

    Stores authentication-related information including 2FA settings,
    failed login attempts, and account lockout status.
    """
    __tablename__ = "user_credentials"

    user_id = Column(PG_UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, unique=True)

    # Login attempts
    failed_login_attempts = Column(Integer, default=0, nullable=False)
    locked_until = Column(DateTime(timezone=True), nullable=True)

    # 2FA
    two_factor_enabled = Column(Boolean, default=False, nullable=False)
    two_factor_secret = Column(String(32), nullable=True)

    # Relationships
    user = relationship("User", foreign_keys=[user_id])

    # Indexes
    __table_args__ = (
        Index("idx_user_credentials_user_id", "user_id"),
    )
