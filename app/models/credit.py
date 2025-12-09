"""Credit and CreditTransaction models.

This module defines the Credit model (user credit account with optimistic locking)
and CreditTransaction model (credit transaction history for audit trail).
"""

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import BigInteger, Boolean, Column, DateTime, Enum, ForeignKey, Index, Integer, String
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import relationship

from app.models.base import BaseModel, CreditTransactionType

if TYPE_CHECKING:
    from app.models.user import User


class Credit(BaseModel):
    """User credit account model with optimistic locking.

    Stores user credit balance and cumulative information.
    Uses version field for optimistic locking to prevent concurrent update conflicts.
    """
    __tablename__ = "credits"

    # Foreign Key: User relationship
    user_id = Column(PG_UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, unique=True)

    # Credit balance fields
    total_purchased = Column(BigInteger, default=0, nullable=False)  # Total credits purchased
    total_spent = Column(BigInteger, default=0, nullable=False)      # Total credits spent
    total_refunded = Column(BigInteger, default=0, nullable=False)   # Total credits refunded
    current_balance = Column(BigInteger, default=0, nullable=False)  # Current balance (calculated)
    reserved_credits = Column(BigInteger, default=0, nullable=False)  # Reserved credits for pending operations

    # Optimistic Locking (prevent concurrent update conflicts)
    version = Column(Integer, default=0, nullable=False)  # Version for optimistic locking

    # Last update information
    last_transaction_at = Column(DateTime(timezone=True), nullable=True)  # Last transaction time

    # Relationships (will be populated when needed, using TYPE_CHECKING)
    # user = relationship("User", back_populates="credit_account", uselist=False)
    # transactions = relationship(
    #     "CreditTransaction",
    #     back_populates="credit",
    #     cascade="all, delete-orphan"
    # )

    # Indexes
    __table_args__ = (
        Index("idx_credits_user_id", "user_id"),  # Already unique, but explicit
        Index("idx_credits_created_at", "created_at"),
        Index("idx_credits_balance", "current_balance"),  # Balance query performance
    )


class CreditTransaction(BaseModel):
    """Credit transaction history model.

    Records all credit changes for audit trail and tracking.
    Each transaction records the type, amount, and optional reference/reason.
    """
    __tablename__ = "credit_transactions"

    # Foreign Key: User
    user_id = Column(PG_UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)

    # Foreign Key: Credit (will be activated later)
    # credit_id = Column(PG_UUID(as_uuid=True), ForeignKey("credits.id"), nullable=False)

    # Transaction type
    transaction_type = Column(Enum(CreditTransactionType), nullable=False)

    # Transaction amount (always positive, direction determined by transaction_type)
    amount = Column(BigInteger, nullable=False)

    # Transaction details
    reason = Column(String(255), nullable=True)  # Transaction reason (optional)
    reference_id = Column(String(128), nullable=True)  # Reference ID (payment_id, video_job_id, etc.)
    reference_type = Column(String(50), nullable=True)  # Reference type (video, payment, etc.)

    # Transaction status
    status = Column(String(50), nullable=False)  # Transaction status (pending, completed, failed, canceled)
    completed_at = Column(DateTime(timezone=True), nullable=True)  # Transaction completion time

    # Reversal information
    is_reversed = Column(Boolean, default=False, nullable=False)  # Whether transaction is reversed
    reversed_by_transaction_id = Column(
        PG_UUID(as_uuid=True),
        ForeignKey("credit_transactions.id"),
        nullable=True
    )  # Transaction ID that reversed this transaction

    # Relationships (will be populated when needed, using TYPE_CHECKING)
    # user = relationship("User", back_populates="credit_transactions")
    # credit = relationship("Credit", back_populates="transactions")

    # Indexes
    __table_args__ = (
        Index("idx_credit_transactions_user_id", "user_id"),
        Index("idx_credit_transactions_created_at", "created_at"),
        Index("idx_credit_transactions_type", "transaction_type"),
        Index("idx_credit_transactions_reference_id", "reference_id"),
        Index("idx_credit_transactions_status", "status"),  # Status query performance
        Index("idx_credit_transactions_reference", "reference_id", "reference_type"),  # Composite index
    )
