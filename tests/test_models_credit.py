"""Tests for app.models.credit module."""

import pytest
from datetime import datetime
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.credit import Credit, CreditTransaction, TransactionType


@pytest.mark.unit
class TestCreditModel:
    """Test Credit model."""

    @pytest.mark.asyncio
    async def test_credit_creation(self, test_db):
        """Test Credit 모델 생성"""
        async with test_db() as session:
            # Given: User ID와 크레딧 정보
            import uuid
            user_id = uuid.uuid4()

            # When: Credit 생성
            credit = Credit(
                user_id=user_id,
                available_credits=1000.0,
                reserved_credits=0.0,
                total_spent=0.0
            )

            session.add(credit)
            await session.commit()
            await session.refresh(credit)

            # Then: 생성된 Credit 확인
            assert credit.id is not None
            assert credit.user_id == user_id
            assert credit.available_credits == 1000.0
            assert credit.reserved_credits == 0.0
            assert credit.total_spent == 0.0
            assert credit.created_at is not None
            assert credit.updated_at is not None
            assert isinstance(credit.created_at, datetime)

    @pytest.mark.asyncio
    async def test_credit_default_values(self, test_db):
        """Test Credit 기본값"""
        async with test_db() as session:
            # Given: User ID만 제공
            import uuid
            user_id = uuid.uuid4()

            # When: Credit 생성 (기본값 사용)
            credit = Credit(user_id=user_id)

            session.add(credit)
            await session.commit()
            await session.refresh(credit)

            # Then: 기본값 확인
            assert credit.available_credits == 0.0
            assert credit.reserved_credits == 0.0
            assert credit.total_spent == 0.0

    @pytest.mark.asyncio
    async def test_credit_user_uniqueness(self, test_db):
        """Test Credit의 user_id 유니크 제약"""
        async with test_db() as session:
            # Given: 동일한 user_id
            import uuid
            user_id = uuid.uuid4()

            # When: 같은 user_id로 2개의 Credit 생성 시도
            credit1 = Credit(user_id=user_id, available_credits=100.0)
            credit2 = Credit(user_id=user_id, available_credits=200.0)

            session.add(credit1)
            await session.commit()

            session.add(credit2)

            # Then: IntegrityError 발생 (user_id는 unique)
            with pytest.raises(Exception):  # SQLAlchemy IntegrityError
                await session.commit()

    @pytest.mark.asyncio
    async def test_credit_relationship_with_transactions(self, test_db):
        """Test Credit와 CreditTransaction 관계"""
        async with test_db() as session:
            # Given: Credit 생성
            import uuid
            user_id = uuid.uuid4()
            credit = Credit(user_id=user_id, available_credits=1000.0)

            session.add(credit)
            await session.commit()
            await session.refresh(credit)

            # When: Transaction 추가
            transaction = CreditTransaction(
                credit_id=credit.id,
                amount=100.0,
                type=TransactionType.PURCHASE,
                reference_id="payment_123"
            )

            session.add(transaction)
            await session.commit()

            # Refresh to load relationship
            await session.refresh(credit, attribute_names=["transactions"])

            # Then: 관계 확인
            assert len(credit.transactions) == 1
            assert credit.transactions[0].amount == 100.0
            assert credit.transactions[0].type == TransactionType.PURCHASE


@pytest.mark.unit
class TestCreditTransactionModel:
    """Test CreditTransaction model."""

    @pytest.mark.asyncio
    async def test_credit_transaction_creation(self, test_db):
        """Test CreditTransaction 모델 생성"""
        async with test_db() as session:
            # Given: Credit 생성
            import uuid
            user_id = uuid.uuid4()
            credit = Credit(user_id=user_id, available_credits=1000.0)

            session.add(credit)
            await session.commit()
            await session.refresh(credit)

            # When: Transaction 생성
            transaction = CreditTransaction(
                credit_id=credit.id,
                amount=500.0,
                type=TransactionType.USAGE,
                reference_id="video_gen_456"
            )

            session.add(transaction)
            await session.commit()
            await session.refresh(transaction)

            # Then: 생성된 Transaction 확인
            assert transaction.id is not None
            assert transaction.credit_id == credit.id
            assert transaction.amount == 500.0
            assert transaction.type == TransactionType.USAGE
            assert transaction.reference_id == "video_gen_456"
            assert transaction.timestamp is not None
            assert isinstance(transaction.timestamp, datetime)

    @pytest.mark.asyncio
    async def test_transaction_type_enum_values(self, test_db):
        """Test TransactionType Enum 값"""
        async with test_db() as session:
            # Given: Credit 생성
            import uuid
            user_id = uuid.uuid4()
            credit = Credit(user_id=user_id, available_credits=1000.0)

            session.add(credit)
            await session.commit()
            await session.refresh(credit)

            # When: 다양한 Enum 값으로 Transaction 생성
            t1 = CreditTransaction(
                credit_id=credit.id,
                amount=100.0,
                type=TransactionType.PURCHASE
            )
            t2 = CreditTransaction(
                credit_id=credit.id,
                amount=50.0,
                type=TransactionType.USAGE
            )
            t3 = CreditTransaction(
                credit_id=credit.id,
                amount=20.0,
                type=TransactionType.REFUND
            )

            session.add_all([t1, t2, t3])
            await session.commit()

            # Then: Enum 값 확인
            assert t1.type == TransactionType.PURCHASE
            assert t2.type == TransactionType.USAGE
            assert t3.type == TransactionType.REFUND
            assert t1.type.value == "PURCHASE"
            assert t2.type.value == "USAGE"
            assert t3.type.value == "REFUND"

    @pytest.mark.asyncio
    async def test_transaction_reference_id_nullable(self, test_db):
        """Test CreditTransaction의 reference_id nullable"""
        async with test_db() as session:
            # Given: Credit 생성
            import uuid
            user_id = uuid.uuid4()
            credit = Credit(user_id=user_id, available_credits=1000.0)

            session.add(credit)
            await session.commit()
            await session.refresh(credit)

            # When: reference_id 없이 Transaction 생성
            transaction = CreditTransaction(
                credit_id=credit.id,
                amount=100.0,
                type=TransactionType.PURCHASE
            )

            session.add(transaction)
            await session.commit()
            await session.refresh(transaction)

            # Then: reference_id가 None
            assert transaction.reference_id is None

    @pytest.mark.asyncio
    async def test_transaction_cascade_delete(self, test_db):
        """Test Credit 삭제 시 Transaction도 함께 삭제 (cascade)"""
        async with test_db() as session:
            # Given: Credit와 Transaction 생성
            import uuid
            user_id = uuid.uuid4()
            credit = Credit(user_id=user_id, available_credits=1000.0)

            session.add(credit)
            await session.commit()
            await session.refresh(credit)

            transaction = CreditTransaction(
                credit_id=credit.id,
                amount=100.0,
                type=TransactionType.PURCHASE
            )

            session.add(transaction)
            await session.commit()

            transaction_id = transaction.id
            credit_id = credit.id

            # When: Credit 삭제
            await session.delete(credit)
            await session.commit()

            # Then: Transaction도 삭제됨
            result = await session.execute(
                select(CreditTransaction).where(CreditTransaction.id == transaction_id)
            )
            deleted_transaction = result.scalar_one_or_none()
            assert deleted_transaction is None

    @pytest.mark.asyncio
    async def test_multiple_transactions_per_credit(self, test_db):
        """Test 하나의 Credit에 여러 Transaction 연결"""
        async with test_db() as session:
            # Given: Credit 생성
            import uuid
            user_id = uuid.uuid4()
            credit = Credit(user_id=user_id, available_credits=1000.0)

            session.add(credit)
            await session.commit()
            await session.refresh(credit)

            # When: 여러 Transaction 생성
            transactions = [
                CreditTransaction(
                    credit_id=credit.id,
                    amount=100.0,
                    type=TransactionType.PURCHASE
                ),
                CreditTransaction(
                    credit_id=credit.id,
                    amount=50.0,
                    type=TransactionType.USAGE
                ),
                CreditTransaction(
                    credit_id=credit.id,
                    amount=25.0,
                    type=TransactionType.USAGE
                ),
            ]

            session.add_all(transactions)
            await session.commit()

            # Refresh to load relationship
            await session.refresh(credit, attribute_names=["transactions"])

            # Then: 모든 Transaction이 Credit에 연결됨
            assert len(credit.transactions) == 3

    @pytest.mark.asyncio
    async def test_transaction_repr(self, test_db):
        """Test CreditTransaction __repr__ 메서드"""
        async with test_db() as session:
            # Given: Credit와 Transaction 생성
            import uuid
            user_id = uuid.uuid4()
            credit = Credit(user_id=user_id)

            session.add(credit)
            await session.commit()
            await session.refresh(credit)

            transaction = CreditTransaction(
                credit_id=credit.id,
                amount=100.0,
                type=TransactionType.PURCHASE
            )

            session.add(transaction)
            await session.commit()
            await session.refresh(transaction)

            # Then: __repr__ 포맷 확인
            repr_str = repr(transaction)
            assert "CreditTransaction" in repr_str
            assert str(transaction.id) in repr_str
            assert "PURCHASE" in repr_str
            assert "100.0" in repr_str

    @pytest.mark.asyncio
    async def test_credit_repr(self, test_db):
        """Test Credit __repr__ 메서드"""
        async with test_db() as session:
            # Given: Credit 생성
            import uuid
            user_id = uuid.uuid4()
            credit = Credit(user_id=user_id, available_credits=500.0)

            session.add(credit)
            await session.commit()
            await session.refresh(credit)

            # Then: __repr__ 포맷 확인
            repr_str = repr(credit)
            assert "Credit" in repr_str
            assert str(credit.id) in repr_str
            assert str(user_id) in repr_str
            assert "500.0" in repr_str
