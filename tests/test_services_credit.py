"""
Tests for CreditService

크레딧 조회, 추가, 사용, 거래 내역 조회 등 크레딧 서비스 테스트
"""

import pytest
from uuid import uuid4, UUID
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.services.credit import CreditService
from app.models import Credit, CreditTransaction, User, TransactionType
from app.core.exceptions import InsufficientCredit, CreditNotFound


# ============================================================================
# Test: get_user_credit()
# ============================================================================

@pytest.mark.asyncio
async def test_get_user_credit_success(db_session: AsyncSession):
    """Test successful credit balance retrieval"""
    # Arrange: Create user and credit
    user = User(
        id=uuid4(),
        email="test@example.com",
        password_hash="hashed_password",
        is_active=True
    )
    db_session.add(user)
    await db_session.flush()

    credit = Credit(
        id=uuid4(),
        user_id=user.id,
        available_credits=1000.0,
        reserved_credits=100.0,
        total_spent=500.0
    )
    db_session.add(credit)
    await db_session.commit()

    # Act
    result = await CreditService.get_user_credit(db_session, user.id)

    # Assert
    assert result.user_id == user.id
    assert result.available_credits == 1000.0
    assert result.reserved_credits == 100.0
    assert result.total_spent == 500.0


@pytest.mark.asyncio
async def test_get_user_credit_not_found(db_session: AsyncSession):
    """Test credit retrieval for non-existent user"""
    # Arrange
    non_existent_user_id = uuid4()

    # Act & Assert
    with pytest.raises(CreditNotFound):
        await CreditService.get_user_credit(db_session, non_existent_user_id)


# ============================================================================
# Test: add_credits()
# ============================================================================

@pytest.mark.asyncio
async def test_add_credits_success(db_session: AsyncSession):
    """Test successful credit addition"""
    # Arrange: Create user and credit
    user = User(
        id=uuid4(),
        email="test2@example.com",
        password_hash="hashed_password",
        is_active=True
    )
    db_session.add(user)
    await db_session.flush()

    credit = Credit(
        id=uuid4(),
        user_id=user.id,
        available_credits=1000.0,
        reserved_credits=0.0,
        total_spent=0.0
    )
    db_session.add(credit)
    await db_session.commit()

    # Act
    transaction = await CreditService.add_credits(
        db_session,
        user.id,
        500.0,
        "payment_12345"
    )

    # Assert: Check transaction
    assert transaction.amount == 500.0
    assert transaction.type == "PURCHASE"
    assert transaction.reference_id == "payment_12345"
    assert transaction.credit_id == credit.id

    # Assert: Check credit balance updated
    await db_session.refresh(credit)
    assert credit.available_credits == 1500.0


@pytest.mark.asyncio
async def test_add_credits_user_not_found(db_session: AsyncSession):
    """Test credit addition for non-existent user"""
    # Arrange
    non_existent_user_id = uuid4()

    # Act & Assert
    with pytest.raises(CreditNotFound):
        await CreditService.add_credits(
            db_session,
            non_existent_user_id,
            500.0,
            "payment_12345"
        )


@pytest.mark.asyncio
async def test_add_credits_creates_transaction_record(db_session: AsyncSession):
    """Test that credit addition creates transaction record"""
    # Arrange
    user = User(
        id=uuid4(),
        email="test3@example.com",
        password_hash="hashed_password",
        is_active=True
    )
    db_session.add(user)
    await db_session.flush()

    credit = Credit(
        id=uuid4(),
        user_id=user.id,
        available_credits=0.0,
        reserved_credits=0.0,
        total_spent=0.0
    )
    db_session.add(credit)
    await db_session.commit()

    # Act
    transaction = await CreditService.add_credits(
        db_session,
        user.id,
        250.0,
        "payment_67890"
    )

    # Assert: Transaction exists in database
    stmt = select(CreditTransaction).where(CreditTransaction.id == transaction.id)
    result = await db_session.execute(stmt)
    db_transaction = result.scalars().first()

    assert db_transaction is not None
    assert db_transaction.amount == 250.0
    assert db_transaction.type == TransactionType.PURCHASE
    assert db_transaction.reference_id == "payment_67890"


# ============================================================================
# Test: use_credits()
# ============================================================================

@pytest.mark.asyncio
async def test_use_credits_success(db_session: AsyncSession):
    """Test successful credit usage"""
    # Arrange: Create user and credit with sufficient balance
    user = User(
        id=uuid4(),
        email="test4@example.com",
        password_hash="hashed_password",
        is_active=True
    )
    db_session.add(user)
    await db_session.flush()

    credit = Credit(
        id=uuid4(),
        user_id=user.id,
        available_credits=1000.0,
        reserved_credits=0.0,
        total_spent=0.0
    )
    db_session.add(credit)
    await db_session.commit()

    # Act
    transaction = await CreditService.use_credits(
        db_session,
        user.id,
        300.0,
        "video_gen_12345"
    )

    # Assert: Check transaction
    assert transaction.amount == 300.0
    assert transaction.type == "USAGE"
    assert transaction.reference_id == "video_gen_12345"

    # Assert: Check balances updated
    await db_session.refresh(credit)
    assert credit.available_credits == 700.0
    assert credit.total_spent == 300.0


@pytest.mark.asyncio
async def test_use_credits_insufficient_balance(db_session: AsyncSession):
    """Test credit usage with insufficient balance"""
    # Arrange: Create user with low credit balance
    user = User(
        id=uuid4(),
        email="test5@example.com",
        password_hash="hashed_password",
        is_active=True
    )
    db_session.add(user)
    await db_session.flush()

    credit = Credit(
        id=uuid4(),
        user_id=user.id,
        available_credits=100.0,
        reserved_credits=0.0,
        total_spent=0.0
    )
    db_session.add(credit)
    await db_session.commit()

    # Act & Assert
    with pytest.raises(InsufficientCredit):
        await CreditService.use_credits(
            db_session,
            user.id,
            500.0,  # Requesting more than available
            "video_gen_67890"
        )


@pytest.mark.asyncio
async def test_use_credits_user_not_found(db_session: AsyncSession):
    """Test credit usage for non-existent user"""
    # Arrange
    non_existent_user_id = uuid4()

    # Act & Assert
    with pytest.raises(CreditNotFound):
        await CreditService.use_credits(
            db_session,
            non_existent_user_id,
            100.0,
            "video_gen_12345"
        )


@pytest.mark.asyncio
async def test_use_credits_creates_transaction_record(db_session: AsyncSession):
    """Test that credit usage creates transaction record"""
    # Arrange
    user = User(
        id=uuid4(),
        email="test6@example.com",
        password_hash="hashed_password",
        is_active=True
    )
    db_session.add(user)
    await db_session.flush()

    credit = Credit(
        id=uuid4(),
        user_id=user.id,
        available_credits=1000.0,
        reserved_credits=0.0,
        total_spent=0.0
    )
    db_session.add(credit)
    await db_session.commit()

    # Act
    transaction = await CreditService.use_credits(
        db_session,
        user.id,
        200.0,
        "video_gen_99999"
    )

    # Assert: Transaction exists in database
    stmt = select(CreditTransaction).where(CreditTransaction.id == transaction.id)
    result = await db_session.execute(stmt)
    db_transaction = result.scalars().first()

    assert db_transaction is not None
    assert db_transaction.amount == 200.0
    assert db_transaction.type == TransactionType.USAGE
    assert db_transaction.reference_id == "video_gen_99999"


# ============================================================================
# Test: get_credit_history()
# ============================================================================

@pytest.mark.asyncio
async def test_get_credit_history_success(db_session: AsyncSession):
    """Test successful credit transaction history retrieval"""
    # Arrange: Create user, credit, and transactions
    user = User(
        id=uuid4(),
        email="test7@example.com",
        password_hash="hashed_password",
        is_active=True
    )
    db_session.add(user)
    await db_session.flush()

    credit = Credit(
        id=uuid4(),
        user_id=user.id,
        available_credits=1000.0,
        reserved_credits=0.0,
        total_spent=0.0
    )
    db_session.add(credit)
    await db_session.flush()

    # Add 3 transactions
    trans1 = CreditTransaction(
        id=uuid4(),
        credit_id=credit.id,
        amount=500.0,
        type=TransactionType.PURCHASE,
        reference_id="payment_1"
    )
    trans2 = CreditTransaction(
        id=uuid4(),
        credit_id=credit.id,
        amount=200.0,
        type=TransactionType.USAGE,
        reference_id="video_1"
    )
    trans3 = CreditTransaction(
        id=uuid4(),
        credit_id=credit.id,
        amount=300.0,
        type=TransactionType.PURCHASE,
        reference_id="payment_2"
    )
    db_session.add_all([trans1, trans2, trans3])
    await db_session.commit()

    # Act
    history = await CreditService.get_credit_history(db_session, user.id, limit=10)

    # Assert
    assert len(history) == 3
    assert all(isinstance(t.credit_id, UUID) for t in history)

    # Verify transactions are ordered by timestamp (most recent first)
    timestamps = [t.timestamp for t in history]
    assert timestamps == sorted(timestamps, reverse=True)


@pytest.mark.asyncio
async def test_get_credit_history_with_limit(db_session: AsyncSession):
    """Test credit history retrieval with limit"""
    # Arrange: Create user, credit, and 5 transactions
    user = User(
        id=uuid4(),
        email="test8@example.com",
        password_hash="hashed_password",
        is_active=True
    )
    db_session.add(user)
    await db_session.flush()

    credit = Credit(
        id=uuid4(),
        user_id=user.id,
        available_credits=1000.0,
        reserved_credits=0.0,
        total_spent=0.0
    )
    db_session.add(credit)
    await db_session.flush()

    # Add 5 transactions
    for i in range(5):
        transaction = CreditTransaction(
            id=uuid4(),
            credit_id=credit.id,
            amount=100.0 * (i + 1),
            type=TransactionType.PURCHASE,
            reference_id=f"payment_{i}"
        )
        db_session.add(transaction)
    await db_session.commit()

    # Act: Request only 3 transactions
    history = await CreditService.get_credit_history(db_session, user.id, limit=3)

    # Assert: Should return only 3 most recent
    assert len(history) == 3


@pytest.mark.asyncio
async def test_get_credit_history_empty(db_session: AsyncSession):
    """Test credit history retrieval with no transactions"""
    # Arrange: Create user and credit with no transactions
    user = User(
        id=uuid4(),
        email="test9@example.com",
        password_hash="hashed_password",
        is_active=True
    )
    db_session.add(user)
    await db_session.flush()

    credit = Credit(
        id=uuid4(),
        user_id=user.id,
        available_credits=0.0,
        reserved_credits=0.0,
        total_spent=0.0
    )
    db_session.add(credit)
    await db_session.commit()

    # Act
    history = await CreditService.get_credit_history(db_session, user.id, limit=10)

    # Assert
    assert len(history) == 0


@pytest.mark.asyncio
async def test_get_credit_history_user_not_found(db_session: AsyncSession):
    """Test credit history retrieval for non-existent user"""
    # Arrange
    non_existent_user_id = uuid4()

    # Act: Should return empty list for non-existent user
    history = await CreditService.get_credit_history(db_session, non_existent_user_id, limit=10)

    # Assert
    assert len(history) == 0
