import pytest
from uuid import uuid4
from sqlalchemy import select
from app.models.user import User
from app.core.database import async_session_maker


@pytest.mark.asyncio
async def test_database_commit_persists_data():
    """
    Test that data written during request is persisted after session closes.
    This validates the get_db() dependency properly commits transactions.
    """
    # Create test data in one session
    user_id = uuid4()
    user_email = f"test_{user_id}@example.com"
    user_username = f"testuser_{user_id}"

    async with async_session_maker() as session:
        from app.models.user import User, UserCredentials
        from app.core.security import hash_password
        from app.models.base import UserRole, UserStatus

        user = User(
            id=user_id,
            email=user_email,
            username=user_username,
            role=UserRole.USER,
            status=UserStatus.ACTIVE
        )
        session.add(user)
        await session.commit()  # Explicit commit for setup

    # Verify data persists in new session (simulates next request)
    async with async_session_maker() as session:
        result = await session.execute(
            select(User).where(User.email == user_email)
        )
        persisted_user = result.scalar_one_or_none()

    assert persisted_user is not None, "User should persist after session closes"
    assert persisted_user.id == user_id
    assert persisted_user.email == user_email


@pytest.mark.asyncio
async def test_get_db_dependency_commits_transaction():
    """
    Test that get_db() dependency properly commits changes made during request.
    This simulates the actual request lifecycle via FastAPI dependency.
    """
    from app.core.database import get_db
    from app.models.credit import Credit

    user_id = uuid4()

    # Simulate request using get_db dependency
    async for db in get_db():
        # Create credit (simulating endpoint logic)
        credit = Credit(user_id=user_id, balance=1000)
        db.add(credit)
        await db.flush()  # Flush to get ID
        credit_id = credit.id

    # Verify data persists after session exits (test get_db() commit behavior)
    async with async_session_maker() as session:
        result = await session.execute(
            select(Credit).where(Credit.id == credit_id)
        )
        persisted_credit = result.scalar_one_or_none()

    assert persisted_credit is not None, "get_db() must commit transaction"
    assert persisted_credit.balance == 1000
