"""
API endpoint test fixtures.
Provides: client fixture, test user, sample data
"""

import pytest
from httpx import AsyncClient
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.pool import StaticPool
from sqlalchemy.orm import sessionmaker

from app.main import app
from app.core.database import get_db
from app.models.base import Base
from app.models import User, UserCredentials, Credit
from app.core.security import hash_password, create_access_token


@pytest.fixture
async def test_db():
    """Create test database"""
    engine = create_async_engine(
        "sqlite+aiosqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async_session = sessionmaker(
        engine, class_=AsyncSession, expire_on_commit=False
    )

    async with async_session() as session:
        yield session

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest.fixture
def client(test_db):
    """FastAPI test client with overridden DB dependency"""
    async def override_get_db():
        yield test_db

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()


@pytest.fixture
async def test_user(test_db):
    """Create test user with initial credits and JWT token"""
    from uuid import uuid4

    user = User(
        id=uuid4(),
        email="test@example.com",
        username="testuser",
        password_hash=hash_password("TestPassword123!"),
        role="user",
        is_email_verified=True
    )

    credentials = UserCredentials(
        user_id=user.id,
        failed_login_attempts=0
    )

    credit = Credit(
        user_id=user.id,
        total_purchased=10000,
        total_spent=0,
        total_refunded=0,
        current_balance=10000,
        reserved_credits=0
    )

    test_db.add(user)
    test_db.add(credentials)
    test_db.add(credit)
    await test_db.commit()

    # Generate JWT token for user
    user.token = create_access_token(str(user.id))

    return user


@pytest.fixture
async def async_client(test_db):
    """Async FastAPI test client with overridden DB dependency"""
    async def override_get_db():
        yield test_db

    app.dependency_overrides[get_db] = override_get_db

    async with AsyncClient(app=app, base_url="http://test") as ac:
        yield ac

    app.dependency_overrides.clear()


@pytest.fixture
async def mock_db_session():
    """Mock database session for testing"""
    from unittest.mock import MagicMock
    mock_session = MagicMock(spec=AsyncSession)
    return mock_session
