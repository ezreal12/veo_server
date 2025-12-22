"""User and UserCredentials models.

This module defines the User model (user information) and UserCredentials model
(authentication and login tracking).
"""

from typing import TYPE_CHECKING

from sqlalchemy import Boolean, Column, DateTime, Enum, ForeignKey, Index, Integer, String
from sqlalchemy.orm import relationship

from app.models.base import BaseModel, UserRole, UserStatus, GUID
from sqlalchemy.types import Enum as SQLEnum

if TYPE_CHECKING:
    pass


class User(BaseModel):
    """User information model.

    Stores user account information including email, username, role, and status.
    Password is stored in the separate UserCredentials table.
    """

    __tablename__ = "users"

    # Identifiers
    username = Column(String(50), unique=True, nullable=False)
    email = Column(String(100), unique=True, nullable=False)

    # Status
    role = Column(SQLEnum(UserRole, native_enum=False, values_callable=lambda x: [e.value for e in x]), nullable=False)
    status = Column(SQLEnum(UserStatus, native_enum=False, values_callable=lambda x: [e.value for e in x]), nullable=False)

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

    # Admin actions
    admin_actions = relationship(
        "AdminAction",
        back_populates="admin",
        foreign_keys="AdminAction.admin_id",
        cascade="all, delete-orphan"
    )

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

    Stores password and authentication-related information.
    """

    __tablename__ = "user_credentials"

    user_id = Column(GUID, ForeignKey("users.id"), nullable=False, unique=True)

    # Password
    hashed_password = Column(String(255), nullable=False)
    password_changed_at = Column(DateTime(timezone=True), nullable=True)

    # Login tracking
    failed_login_attempts = Column(Integer, default=0, nullable=False)
    last_login_at = Column(DateTime(timezone=True), nullable=True)

    # Relationships
    user = relationship("User", foreign_keys=[user_id])
