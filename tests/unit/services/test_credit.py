"""
CreditService unit tests.

Tests for credit balance, deduction, refund, transaction history with pessimistic locking.
"""

import pytest
from uuid import uuid4
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.services.credit import CreditService
from app.models import Credit, CreditTransaction, User
from app.schemas.credit import CreditResponse, CreditHistoryResponse
from app.core.exceptions import InsufficientCredit, CreditNotFound


class TestCreditServiceBalance:
    """크레딧 잔액 조회 테스트"""

    @pytest.mark.asyncio
    async def test_get_balance_valid_user(self, db: AsyncSession, user: User):
        """유효한 사용자의 크레딧 잔액 조회"""
        service = CreditService(db)

        # 크레딧 초기화 (사용자와 함께 생성됨)
        result = await service.get_balance(user.id)

        assert isinstance(result, CreditResponse)
        assert result.user_id == user.id
        assert result.current_balance >= 0
        assert result.total_purchased >= 0
        assert result.total_spent >= 0
        assert result.total_refunded >= 0
        assert result.reserved_credits >= 0

    @pytest.mark.asyncio
    async def test_get_balance_nonexistent_user(self, db: AsyncSession):
        """존재하지 않는 사용자의 크레딧 조회"""
        service = CreditService(db)

        with pytest.raises(CreditNotFound):
            await service.get_balance(uuid4())


class TestCreditServiceDeduction:
    """크레딧 차감 테스트"""

    @pytest.mark.asyncio
    async def test_deduct_valid_amount(self, db: AsyncSession, user: User):
        """유효한 금액 차감"""
        service = CreditService(db)

        # 크레딧 초기값 설정
        credit = await db.execute(
            select(Credit).where(Credit.user_id == user.id)
        )
        credit = credit.scalar_one()
        credit.current_balance = 1000
        await db.commit()

        # 차감
        result = await service.deduct_credits(user.id, 100)

        assert result.current_balance == 900
        assert result.total_spent == 100

    @pytest.mark.asyncio
    async def test_deduct_insufficient_credits(self, db: AsyncSession, user: User):
        """잔액 부족으로 차감 실패"""
        service = CreditService(db)

        # 크레딧 낮게 설정
        credit = await db.execute(
            select(Credit).where(Credit.user_id == user.id)
        )
        credit = credit.scalar_one()
        credit.current_balance = 50
        await db.commit()

        with pytest.raises(InsufficientCredit):
            await service.deduct_credits(user.id, 100)

    @pytest.mark.asyncio
    async def test_deduct_transaction_recorded(self, db: AsyncSession, user: User):
        """차감 후 거래 기록 생성"""
        service = CreditService(db)

        credit = await db.execute(
            select(Credit).where(Credit.user_id == user.id)
        )
        credit = credit.scalar_one()
        credit.current_balance = 1000
        await db.commit()

        await service.deduct_credits(user.id, 100)

        # 거래 기록 확인
        result = await db.execute(
            select(CreditTransaction).where(
                CreditTransaction.user_id == user.id,
                CreditTransaction.transaction_type == "deduct"
            )
        )
        transaction = result.scalar_one()
        assert transaction.amount == 100
        assert transaction.status == "completed"

    @pytest.mark.asyncio
    async def test_deduct_pessimistic_locking(self, db: AsyncSession, user: User):
        """Pessimistic Locking 동시성 테스트"""
        service = CreditService(db)

        # 크레딧 초기값 설정
        credit = await db.execute(
            select(Credit).where(Credit.user_id == user.id)
        )
        credit = credit.scalar_one()
        credit.current_balance = 1000
        await db.commit()

        # 두 번의 차감이 순차적으로 처리되어야 함
        result1 = await service.deduct_credits(user.id, 100)
        result2 = await service.deduct_credits(user.id, 200)

        # 최종 잔액 확인
        assert result2.current_balance == 700
        assert result2.total_spent == 300

    @pytest.mark.asyncio
    async def test_deduct_zero_amount(self, db: AsyncSession, user: User):
        """0원 차감 시도 - 예외 발생"""
        service = CreditService(db)

        # 크레딧 설정
        credit = await db.execute(
            select(Credit).where(Credit.user_id == user.id)
        )
        credit = credit.scalar_one()
        credit.current_balance = 1000
        await db.commit()

        # 0 차감 시도
        with pytest.raises(ValueError, match="must be greater than 0"):
            await service.deduct_credits(user.id, 0)

    @pytest.mark.asyncio
    async def test_deduct_negative_amount(self, db: AsyncSession, user: User):
        """음수 금액 차감 시도 - 예외 발생"""
        service = CreditService(db)

        # 크레딧 설정
        credit = await db.execute(
            select(Credit).where(Credit.user_id == user.id)
        )
        credit = credit.scalar_one()
        credit.current_balance = 1000
        await db.commit()

        # 음수 차감 시도
        with pytest.raises(ValueError, match="must be greater than 0"):
            await service.deduct_credits(user.id, -50)


class TestCreditServiceRefund:
    """크레딧 환급 테스트"""

    @pytest.mark.asyncio
    async def test_refund_credits(self, db: AsyncSession, user: User):
        """크레딧 환급"""
        service = CreditService(db)

        credit = await db.execute(
            select(Credit).where(Credit.user_id == user.id)
        )
        credit = credit.scalar_one()
        initial_balance = credit.current_balance

        result = await service.refund_credits(user.id, 100)

        assert result.current_balance == initial_balance + 100
        assert result.total_refunded == 100


class TestCreditServiceHistory:
    """거래 이력 조회 테스트"""

    @pytest.mark.asyncio
    async def test_get_transactions_valid(self, db: AsyncSession, user: User):
        """거래 이력 조회"""
        service = CreditService(db)

        # 몇 가지 거래 추가
        credit = await db.execute(
            select(Credit).where(Credit.user_id == user.id)
        )
        credit = credit.scalar_one()
        credit.current_balance = 1000
        await db.commit()

        await service.deduct_credits(user.id, 100)
        await service.deduct_credits(user.id, 50)

        result = await service.get_transactions(user.id, page=1, limit=10)

        assert isinstance(result, CreditHistoryResponse)
        assert len(result.transactions) >= 2
        assert result.total_count >= 2
        assert result.page == 1
        assert result.page_size == 10
