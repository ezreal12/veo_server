"""
Credit Management Service.

Handles credit balance operations with pessimistic locking for concurrency control.
"""

from datetime import datetime
from typing import Optional
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import InsufficientCredit, CreditNotFound
from app.models import Credit, CreditTransaction
from app.models.base import CreditTransactionType
from app.schemas.credit import CreditResponse, CreditHistoryResponse, CreditTransactionResponse


class CreditService:
    """
    크레딧 관리 서비스.

    Pessimistic Locking (SELECT FOR UPDATE)을 사용하여 동시성 제어.
    """

    def __init__(self, db: AsyncSession):
        """
        Args:
            db: 비동기 데이터베이스 세션
        """
        self.db = db

    # Static methods for router compatibility
    @staticmethod
    async def get_user_credit(db: AsyncSession, user_id: UUID) -> dict:
        """
        Get user credit balance (router-compatible method).

        Args:
            db: Database session
            user_id: User ID

        Returns:
            dict: Credit data
        """
        result = await db.execute(select(Credit).where(Credit.user_id == user_id))
        credit = result.scalar_one_or_none()

        if credit is None:
            raise CreditNotFound(f"Credit account not found for user {user_id}")

        return {
            "user_id": str(credit.user_id),
            "balance": credit.balance,
            "lifetime_earned": credit.lifetime_earned,
            "lifetime_spent": credit.lifetime_spent,
            "created_at": credit.created_at,
            "updated_at": credit.updated_at
        }

    @staticmethod
    async def add_credits(db: AsyncSession, user_id: UUID, amount: float, reference_id: str) -> dict:
        """
        Add credits to user account (router-compatible method).

        Args:
            db: Database session
            user_id: User ID
            amount: Amount to add
            reference_id: Reference ID (payment ID, etc)

        Returns:
            dict: Transaction data

        Raises:
            CreditNotFound: Credit account not found
        """
        # Get credit with pessimistic lock
        result = await db.execute(
            select(Credit).where(Credit.user_id == user_id).with_for_update()
        )
        credit = result.scalar_one_or_none()

        if credit is None:
            raise CreditNotFound(f"Credit account not found for user {user_id}")

        # Add credits
        credit.balance += int(amount)
        credit.lifetime_earned += int(amount)

        # Create transaction record
        transaction = CreditTransaction(
            user_id=user_id,
            transaction_type=CreditTransactionType.PURCHASE,
            amount=int(amount),
            balance_before=credit.balance - int(amount),
            balance_after=credit.balance,
            reference_id=UUID(reference_id) if reference_id else None,
            description="Credit purchase"
        )
        db.add(transaction)

        await db.flush()
        await db.refresh(credit)

        return {
            "id": str(transaction.id),
            "credit_id": str(credit.id),
            "amount": transaction.amount,
            "type": transaction.transaction_type.value,
            "reference_id": str(transaction.reference_id) if transaction.reference_id else None,
            "timestamp": transaction.created_at
        }

    @staticmethod
    async def use_credits(db: AsyncSession, user_id: UUID, amount: float, reference_id: str) -> dict:
        """
        Deduct credits from user account (router-compatible method).

        Args:
            db: Database session
            user_id: User ID
            amount: Amount to deduct
            reference_id: Reference ID (video ID, etc)

        Returns:
            dict: Transaction data

        Raises:
            CreditNotFound: Credit account not found
            InsufficientCredit: Insufficient balance
        """
        # Get credit with pessimistic lock
        result = await db.execute(
            select(Credit).where(Credit.user_id == user_id).with_for_update()
        )
        credit = result.scalar_one_or_none()

        if credit is None:
            raise CreditNotFound(f"Credit account not found for user {user_id}")

        # Check balance
        if credit.balance < int(amount):
            raise InsufficientCredit(
                f"Insufficient credits. Required: {int(amount)}, Available: {credit.balance}"
            )

        # Deduct credits
        credit.balance -= int(amount)
        credit.lifetime_spent += int(amount)

        # Create transaction record
        transaction = CreditTransaction(
            user_id=user_id,
            transaction_type=CreditTransactionType.VIDEO_GENERATION,
            amount=int(amount),
            balance_before=credit.balance + int(amount),
            balance_after=credit.balance,
            reference_id=UUID(reference_id) if reference_id else None,
            description="Video generation"
        )
        db.add(transaction)

        await db.flush()
        await db.refresh(credit)

        return {
            "id": str(transaction.id),
            "credit_id": str(credit.id),
            "amount": transaction.amount,
            "type": transaction.transaction_type.value,
            "reference_id": str(transaction.reference_id) if transaction.reference_id else None,
            "timestamp": transaction.created_at
        }

    @staticmethod
    async def get_credit_history(db: AsyncSession, user_id: UUID, limit: int = 10) -> list:
        """
        Get user credit transaction history (router-compatible method).

        Args:
            db: Database session
            user_id: User ID
            limit: Maximum number of transactions (1-100)

        Returns:
            list: Transaction list
        """
        # Validate limit
        limit = max(1, min(limit, 100))

        # Get transactions (most recent first)
        result = await db.execute(
            select(CreditTransaction)
            .where(CreditTransaction.user_id == user_id)
            .order_by(CreditTransaction.created_at.desc())
            .limit(limit)
        )
        transactions = result.scalars().all()

        return [
            {
                "id": str(t.id),
                "credit_id": str(t.user_id),  # user_id is used as credit_id in transaction
                "amount": t.amount,
                "type": t.transaction_type.value,
                "reference_id": str(t.reference_id) if t.reference_id else None,
                "timestamp": t.created_at
            }
            for t in transactions
        ]

    async def get_balance(self, user_id: UUID) -> CreditResponse:
        """
        사용자의 크레딧 잔액 조회.

        Args:
            user_id: 사용자 ID

        Returns:
            CreditResponse: 크레딧 잔액 정보

        Raises:
            CreditNotFound: 크레딧 계정이 존재하지 않음
        """
        result = await self.db.execute(select(Credit).where(Credit.user_id == user_id))
        credit = result.scalar_one_or_none()

        if credit is None:
            raise CreditNotFound(f"Credit account not found for user {user_id}")

        return CreditResponse(
            user_id=credit.user_id,
            total_purchased=credit.total_purchased,
            total_spent=credit.total_spent,
            total_refunded=credit.total_refunded,
            current_balance=credit.current_balance,
            reserved_credits=credit.reserved_credits,
        )

    async def deduct_credits(
        self,
        user_id: UUID,
        amount: int,
        reason: Optional[str] = None,
        reference_id: Optional[str] = None,
        reference_type: Optional[str] = None,
    ) -> CreditResponse:
        """
        크레딧 차감 (Pessimistic Locking 사용).

        Args:
            user_id: 사용자 ID
            amount: 차감할 크레딧 (양수)
            reason: 차감 사유 (선택)
            reference_id: 참조 ID (선택)
            reference_type: 참조 타입 (선택)

        Returns:
            CreditResponse: 업데이트된 크레딧 잔액

        Raises:
            ValueError: amount가 0 이하인 경우
            CreditNotFound: 크레딧 계정이 존재하지 않음
            InsufficientCredit: 잔액 부족
        """
        if amount <= 0:
            raise ValueError(f"Deduction amount must be greater than 0, got {amount}")

        # Pessimistic Locking: SELECT FOR UPDATE
        result = await self.db.execute(
            select(Credit).where(Credit.user_id == user_id).with_for_update()  # 행 레벨 잠금
        )
        credit = result.scalar_one_or_none()

        if credit is None:
            raise CreditNotFound(f"Credit account not found for user {user_id}")

        # 잔액 확인
        if credit.current_balance < amount:
            raise InsufficientCredit(
                f"Insufficient credits. Required: {amount}, Available: {credit.current_balance}"
            )

        # 크레딧 차감
        credit.current_balance -= amount
        credit.total_spent += amount
        credit.last_transaction_at = datetime.utcnow()

        # 거래 기록 생성
        transaction = CreditTransaction(
            user_id=user_id,
            transaction_type=CreditTransactionType.DEDUCT,
            amount=amount,
            reason=reason or "Credit deduction",
            reference_id=reference_id,
            reference_type=reference_type,
            status="completed",
            completed_at=datetime.utcnow(),
        )
        self.db.add(transaction)

        await self.db.flush()
        await self.db.refresh(credit)

        return CreditResponse(
            user_id=credit.user_id,
            total_purchased=credit.total_purchased,
            total_spent=credit.total_spent,
            total_refunded=credit.total_refunded,
            current_balance=credit.current_balance,
            reserved_credits=credit.reserved_credits,
        )

    async def refund_credits(
        self,
        user_id: UUID,
        amount: int,
        reason: Optional[str] = None,
        reference_id: Optional[str] = None,
        reference_type: Optional[str] = None,
    ) -> CreditResponse:
        """
        크레딧 환급 (Pessimistic Locking 사용).

        Args:
            user_id: 사용자 ID
            amount: 환급할 크레딧 (양수)
            reason: 환급 사유 (선택)
            reference_id: 참조 ID (선택)
            reference_type: 참조 타입 (선택)

        Returns:
            CreditResponse: 업데이트된 크레딧 잔액

        Raises:
            ValueError: amount가 0 이하인 경우
            CreditNotFound: 크레딧 계정이 존재하지 않음
        """
        if amount <= 0:
            raise ValueError(f"Refund amount must be greater than 0, got {amount}")

        # Pessimistic Locking: SELECT FOR UPDATE
        result = await self.db.execute(
            select(Credit).where(Credit.user_id == user_id).with_for_update()  # 행 레벨 잠금
        )
        credit = result.scalar_one_or_none()

        if credit is None:
            raise CreditNotFound(f"Credit account not found for user {user_id}")

        # 크레딧 환급
        credit.current_balance += amount
        credit.total_refunded += amount
        credit.last_transaction_at = datetime.utcnow()

        # 거래 기록 생성
        transaction = CreditTransaction(
            user_id=user_id,
            transaction_type=CreditTransactionType.REFUND,
            amount=amount,
            reason=reason or "Credit refund",
            reference_id=reference_id,
            reference_type=reference_type,
            status="completed",
            completed_at=datetime.utcnow(),
        )
        self.db.add(transaction)

        await self.db.flush()
        await self.db.refresh(credit)

        return CreditResponse(
            user_id=credit.user_id,
            total_purchased=credit.total_purchased,
            total_spent=credit.total_spent,
            total_refunded=credit.total_refunded,
            current_balance=credit.current_balance,
            reserved_credits=credit.reserved_credits,
        )

    async def get_transactions(
        self,
        user_id: UUID,
        page: int = 1,
        limit: int = 10,
    ) -> CreditHistoryResponse:
        """
        사용자의 크레딧 거래 이력 조회 (페이지네이션).

        Args:
            user_id: 사용자 ID
            page: 페이지 번호 (1부터 시작)
            limit: 페이지 크기

        Returns:
            CreditHistoryResponse: 거래 이력 목록 및 페이지네이션 정보
        """
        # 전체 거래 수 조회
        count_result = await self.db.execute(
            select(CreditTransaction).where(CreditTransaction.user_id == user_id)
        )
        total_count = len(count_result.scalars().all())

        # 페이지네이션 거래 조회 (최신순)
        offset = (page - 1) * limit
        result = await self.db.execute(
            select(CreditTransaction)
            .where(CreditTransaction.user_id == user_id)
            .order_by(CreditTransaction.created_at.desc())
            .offset(offset)
            .limit(limit)
        )
        transactions = result.scalars().all()

        # 스키마로 변환
        transaction_responses = [
            CreditTransactionResponse(
                id=t.id,
                user_id=t.user_id,
                transaction_type=t.transaction_type,
                amount=t.amount,
                reason=t.reason,
                reference_id=t.reference_id,
                reference_type=t.reference_type,
                status=t.status,
                created_at=t.created_at,
            )
            for t in transactions
        ]

        return CreditHistoryResponse(
            transactions=transaction_responses,
            total_count=total_count,
            page=page,
            page_size=limit,
        )
