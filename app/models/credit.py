"""Credit and CreditTransaction models.

This module defines the Credit model (user credit account with optimistic locking)
and CreditTransaction model (credit transaction history for audit trail).
"""

from typing import TYPE_CHECKING

from sqlalchemy import (
    BigInteger,
    Boolean,
    Column,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Integer,
    String,
)
from sqlalchemy.types import Enum as SQLEnum

from app.models.base import BaseModel, CreditTransactionType, GUID

if TYPE_CHECKING:
    pass


class Credit(BaseModel):
    """User credit account model.

    Stores user credit balance and cumulative information.
    """

    __tablename__ = "credits"

    # Foreign Key: User relationship
    user_id = Column(GUID, ForeignKey("users.id"), nullable=False, unique=True)

    # Credit balance fields (match migration schema)
    balance = Column(Integer, default=0, nullable=False)  # Current balance
    lifetime_earned = Column(Integer, default=0, nullable=False)  # Total credits earned
    lifetime_spent = Column(Integer, default=0, nullable=False)  # Total credits spent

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
        Index("ix_credits_balance", "balance"),  # Balance query performance
    )


class CreditTransaction(BaseModel):
    """Credit transaction history model.

    Records all credit changes for audit trail and tracking.
    Each transaction records the type, amount, and balance snapshots.
    """

    __tablename__ = "credit_transactions"

    # Foreign Key: User
    user_id = Column(GUID, ForeignKey("users.id"), nullable=False)

    # Transaction type (match migration enum: purchase, video_generation, refund, admin_adjustment)
    transaction_type = Column(SQLEnum(CreditTransactionType, native_enum=False, values_callable=lambda x: [e.value for e in x]), nullable=False)

    # Transaction amount
    amount = Column(Integer, nullable=False)

    # Balance snapshots
    balance_before = Column(Integer, nullable=False)  # Balance before transaction
    balance_after = Column(Integer, nullable=False)  # Balance after transaction

    # Optional description
    description = Column(String(), nullable=True)

    # Reference ID for linking to related resources
    reference_id = Column(GUID, nullable=True)  # Reference ID (payment_id, video_job_id, etc.)

    # Relationships (will be populated when needed, using TYPE_CHECKING)
    # user = relationship("User", back_populates="credit_transactions")

    # Indexes
    __table_args__ = (
        Index("ix_credit_transactions_user_id", "user_id"),
        Index("ix_credit_transactions_created_at", "created_at"),
        Index("ix_credit_transactions_transaction_type", "transaction_type"),
        Index("ix_credit_transactions_reference_id", "reference_id"),
    )
