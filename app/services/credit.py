"""
VEO Server - Credit Service

Credit and transaction management service.
Handles credit balance operations and transaction history.
"""

from typing import List
from uuid import UUID
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Credit, CreditTransaction, TransactionType
from app.schemas import CreditRead, CreditTransactionRead
from app.core.exceptions import InsufficientCredit, CreditNotFound


class CreditService:
    """Credit management service"""

    @staticmethod
    async def get_user_credit(
        db: AsyncSession,
        user_id: UUID
    ) -> CreditRead:
        """Get user's credit balance

        Args:
            db: Database session
            user_id: User's UUID

        Returns:
            CreditRead: User's credit balance information

        Raises:
            CreditNotFound: If user's credit record not found
        """
        stmt = select(Credit).where(Credit.user_id == user_id)
        result = await db.execute(stmt)
        credit = result.scalars().first()

        if not credit:
            raise CreditNotFound(f"Credit not found for user {user_id}")

        return CreditRead.model_validate(credit, from_attributes=True)

    @staticmethod
    async def add_credits(
        db: AsyncSession,
        user_id: UUID,
        amount: float,
        reference_id: str
    ) -> CreditTransactionRead:
        """Add credits to user account

        Creates a PURCHASE transaction and updates available balance.

        Args:
            db: Database session
            user_id: User's UUID
            amount: Amount of credits to add (must be positive)
            reference_id: Reference ID (e.g., payment ID)

        Returns:
            CreditTransactionRead: Transaction record

        Raises:
            CreditNotFound: If user's credit record not found
        """
        stmt = select(Credit).where(Credit.user_id == user_id)
        result = await db.execute(stmt)
        credit = result.scalars().first()

        if not credit:
            raise CreditNotFound(f"Credit not found for user {user_id}")

        # Add credits
        credit.available_credits += amount

        # Record transaction
        transaction = CreditTransaction(
            credit_id=credit.id,
            amount=amount,
            type=TransactionType.PURCHASE,
            reference_id=reference_id
        )
        db.add(transaction)
        await db.commit()
        await db.refresh(transaction)

        # Convert to dict and serialize enum to string
        transaction_dict = {
            "id": transaction.id,
            "credit_id": transaction.credit_id,
            "amount": transaction.amount,
            "type": transaction.type.value,  # Convert enum to string
            "reference_id": transaction.reference_id,
            "timestamp": transaction.timestamp,
            "created_at": transaction.timestamp,
            "updated_at": transaction.timestamp
        }
        return CreditTransactionRead.model_validate(transaction_dict)

    @staticmethod
    async def use_credits(
        db: AsyncSession,
        user_id: UUID,
        amount: float,
        reference_id: str
    ) -> CreditTransactionRead:
        """Use credits for video generation

        Creates a USAGE transaction and deducts from available balance.

        Args:
            db: Database session
            user_id: User's UUID
            amount: Amount of credits to use (must be positive)
            reference_id: Reference ID (e.g., video generation ID)

        Returns:
            CreditTransactionRead: Transaction record

        Raises:
            CreditNotFound: If user's credit record not found
            InsufficientCredit: If user has insufficient balance
        """
        stmt = select(Credit).where(Credit.user_id == user_id)
        result = await db.execute(stmt)
        credit = result.scalars().first()

        if not credit:
            raise CreditNotFound(f"Credit not found for user {user_id}")

        if credit.available_credits < amount:
            raise InsufficientCredit(
                f"Insufficient credits: {credit.available_credits} < {amount}"
            )

        # Deduct credits
        credit.available_credits -= amount
        credit.total_spent += amount

        # Record transaction
        transaction = CreditTransaction(
            credit_id=credit.id,
            amount=amount,
            type=TransactionType.USAGE,
            reference_id=reference_id
        )
        db.add(transaction)
        await db.commit()
        await db.refresh(transaction)

        # Convert to dict and serialize enum to string
        transaction_dict = {
            "id": transaction.id,
            "credit_id": transaction.credit_id,
            "amount": transaction.amount,
            "type": transaction.type.value,  # Convert enum to string
            "reference_id": transaction.reference_id,
            "timestamp": transaction.timestamp,
            "created_at": transaction.timestamp,
            "updated_at": transaction.timestamp
        }
        return CreditTransactionRead.model_validate(transaction_dict)

    @staticmethod
    async def get_credit_history(
        db: AsyncSession,
        user_id: UUID,
        limit: int = 10
    ) -> List[CreditTransactionRead]:
        """Get user's credit transaction history

        Returns transactions ordered by timestamp (most recent first).

        Args:
            db: Database session
            user_id: User's UUID
            limit: Maximum number of transactions to return (default: 10)

        Returns:
            List[CreditTransactionRead]: List of transaction records
        """
        stmt = (
            select(CreditTransaction)
            .join(Credit)
            .where(Credit.user_id == user_id)
            .order_by(CreditTransaction.timestamp.desc())
            .limit(limit)
        )
        result = await db.execute(stmt)
        transactions = result.scalars().all()

        # Convert transactions to dict format with serialized enums
        result = []
        for t in transactions:
            trans_dict = {
                "id": t.id,
                "credit_id": t.credit_id,
                "amount": t.amount,
                "type": t.type.value,  # Convert enum to string
                "reference_id": t.reference_id,
                "timestamp": t.timestamp,
                "created_at": t.timestamp,
                "updated_at": t.timestamp
            }
            result.append(CreditTransactionRead.model_validate(trans_dict))
        return result
