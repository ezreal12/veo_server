"""
Services test configuration - provides db fixture for service tests.
"""

import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession
from uuid import uuid4


@pytest_asyncio.fixture
async def db(test_db):
    """Provides database session for service tests."""
    # test_db is a sessionmaker, not a session
    async with test_db() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


@pytest_asyncio.fixture
async def user(db: AsyncSession):
    """Create a test user with credentials and credit."""
    from app.models import User, Credit
    from app.core.security import hash_password

    # Create user
    user = User(
        email=f"testuser_{uuid4()}@example.com",
        username=f"testuser_{uuid4()}",
        password_hash=hash_password("SecurePass123!"),
        first_name="Test",
        last_name="User",
        role="user",
        is_email_verified=False,
        current_credits=0,
    )
    db.add(user)
    await db.flush()

    # Create credit
    credit = Credit(
        user_id=user.id,
        current_balance=0,
        total_purchased=0,
        total_spent=0,
        total_refunded=0,
        reserved_credits=0,
    )
    db.add(credit)

    await db.commit()
    await db.refresh(user)

    return user
