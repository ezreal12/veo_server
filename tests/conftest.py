"""
Pytest configuration and shared fixtures for VEO Server tests.

Provides:
- Database fixtures (test database isolation)
- FastAPI TestClient fixture
- Mock fixtures (external APIs)
- Factory fixtures (test data creation)
- Time fixtures (frozen time for deterministic tests)
"""

import asyncio
import pytest
import pytest_asyncio
from datetime import datetime
from typing import AsyncGenerator
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

from fastapi.testclient import TestClient
from freezegun import freeze_time
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.pool import StaticPool


# ============================================================================
# Database Fixtures
# ============================================================================


@pytest.fixture(scope="session")
def event_loop():
    """Create event loop for async tests."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest_asyncio.fixture
async def test_db() -> AsyncGenerator:
    """Isolated test database for each test.

    Creates temporary SQLite database in memory.
    Tables created/dropped per test.
    """
    # Import here to avoid circular imports
    from app.models.base import Base

    # Create in-memory SQLite database
    engine = create_async_engine(
        "sqlite+aiosqlite:///:memory:",
        echo=False,
        poolclass=StaticPool,
        connect_args={"check_same_thread": False},
    )

    # Create all tables
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    # Create session factory
    from sqlalchemy.orm import sessionmaker

    async_session = sessionmaker(
        engine,
        class_=AsyncSession,
        expire_on_commit=False,
        autoflush=False,
    )

    # Unit test mode: Can run independently
    # Integration test mode: Requires app.main to override dependencies

    try:
        from app.core.database import get_db
        from app.main import app

        async def override_get_db():
            async with async_session() as session:
                yield session

        # Override dependency if app exists
        app.dependency_overrides[get_db] = override_get_db
    except ImportError:
        # Unit test only mode - no app integration
        pass

    yield async_session

    # Cleanup
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)

    await engine.dispose()


@pytest_asyncio.fixture
async def db(test_db) -> AsyncGenerator:
    """Provide database session for tests."""
    async with test_db() as session:
        yield session
        await session.rollback()


@pytest_asyncio.fixture
async def user(db: AsyncSession):
    """Create a test user with credentials."""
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


@pytest_asyncio.fixture
async def redis_mock() -> AsyncMock:
    """Mock Redis for cache/session tests."""
    mock = AsyncMock()
    mock.get = AsyncMock(return_value=None)
    mock.set = AsyncMock()
    mock.delete = AsyncMock()
    mock.exists = AsyncMock(return_value=0)
    mock.incr = AsyncMock(return_value=1)
    mock.expire = AsyncMock()
    return mock


# ============================================================================
# FastAPI TestClient Fixture
# ============================================================================


@pytest.fixture
def client() -> TestClient:
    """FastAPI TestClient for API tests.

    Provides synchronous HTTP client for testing endpoints.
    """
    from app.main import app

    return TestClient(app)


@pytest_asyncio.fixture
async def async_client():
    """Async HTTP client for async endpoint tests."""
    from httpx import AsyncClient
    from app.main import app

    async with AsyncClient(app=app, base_url="http://test") as client:
        yield client


# ============================================================================
# External API Mock Fixtures
# ============================================================================


@pytest.fixture
def mock_google_veo(mocker):
    """Mock Google Veo API client."""
    mock = mocker.patch("app.integrations.google_veo.GoogleVeoProvider.generate_video")
    mock.return_value = {
        "generation_id": "veo_job_123",
        "status": "pending",
    }
    return mock


@pytest.fixture
def mock_openai_sora(mocker):
    """Mock OpenAI Sora API client."""
    mock = mocker.patch("app.integrations.openai_sora.OpenAISoraProvider.generate_video")
    mock.return_value = {
        "generation_id": "sora_job_456",
        "status": "pending",
    }
    return mock


@pytest.fixture
def mock_stripe(mocker):
    """Mock Stripe payment processing."""
    mock = mocker.patch("stripe.PaymentIntent.create")
    mock.return_value = MagicMock(
        id="pi_123456789",
        client_secret="pi_123456789_secret_xyz",
        status="requires_payment_method",
    )
    return mock


@pytest.fixture
def mock_email_service(mocker):
    """Mock email sending service."""
    return mocker.patch("app.services.email.send_email")


@pytest.fixture
def mock_external_api(mock_google_veo, mock_stripe, mock_email_service):
    """Combined mock for all external APIs."""
    return {
        "google_veo": mock_google_veo,
        "stripe": mock_stripe,
        "email": mock_email_service,
    }


# ============================================================================
# Test Data Factory Fixtures
# ============================================================================


class UserFactory:
    """Factory for creating test user objects."""

    @staticmethod
    def create(
        email: str = None,
        username: str = None,
        password_hash: str = None,
        role: str = "user",
        status: str = "active",
    ):
        """Create a test user."""
        from app.models.user import User

        return User(
            id=uuid4(),
            email=email or f"user_{uuid4()}@example.com",
            username=username or f"user_{uuid4()}",
            password_hash=password_hash or "hashed_password",
            role=role,
            status=status,
            is_email_verified=True,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow(),
        )


class CreditFactory:
    """Factory for creating test credit objects."""

    @staticmethod
    def create(
        user_id: str = None,
        available_balance: int = 10_000,
        reserved_balance: int = 0,
    ):
        """Create a test credit."""
        from app.models.credit import Credit

        return Credit(
            id=uuid4(),
            user_id=user_id or uuid4(),
            available_balance=available_balance,
            reserved_balance=reserved_balance,
            total_balance=available_balance + reserved_balance,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow(),
        )


class VideoJobFactory:
    """Factory for creating test video job objects."""

    @staticmethod
    def create(
        user_id: str = None,
        model: str = "google-veo-2",
        status: str = "pending",
    ):
        """Create a test video job."""
        from app.models.video_job import VideoJob

        return VideoJob(
            id=uuid4(),
            user_id=user_id or uuid4(),
            external_job_id=f"veo_{uuid4()}",
            prompt="Test video prompt",
            model=model,
            duration=10,
            resolution="1080p",
            status=status,
            cost_credits=1000,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow(),
        )


class PaymentFactory:
    """Factory for creating test payment objects."""

    @staticmethod
    def create(
        user_id: str = None,
        amount_cents: int = 10_000,  # $100
        status: str = "pending",
    ):
        """Create a test payment."""
        from app.models.payment import Payment

        return Payment(
            id=uuid4(),
            user_id=user_id or uuid4(),
            amount_cents=amount_cents,
            external_payment_id=f"pi_{uuid4()}",
            status=status,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow(),
        )


@pytest.fixture
def user_factory():
    """Fixture providing UserFactory."""
    return UserFactory()


@pytest.fixture
def credit_factory():
    """Fixture providing CreditFactory."""
    return CreditFactory()


@pytest.fixture
def video_job_factory():
    """Fixture providing VideoJobFactory."""
    return VideoJobFactory()


@pytest.fixture
def payment_factory():
    """Fixture providing PaymentFactory."""
    return PaymentFactory()


# ============================================================================
# Convenience Fixtures
# ============================================================================


@pytest.fixture
def test_user(user_factory):
    """Create a test user."""
    return user_factory.create()


@pytest.fixture
def test_admin(user_factory):
    """Create a test admin user."""
    return user_factory.create(role="admin")


@pytest.fixture
def test_credit(credit_factory, test_user):
    """Create test credit for user."""
    return credit_factory.create(user_id=test_user.id)


@pytest.fixture
def test_video_job(video_job_factory, test_user):
    """Create test video job for user."""
    return video_job_factory.create(user_id=test_user.id)


# ============================================================================
# Time Fixtures
# ============================================================================


@pytest.fixture
def frozen_time():
    """Fixture for freezing time in tests.

    Usage:
        with frozen_time("2025-12-07 12:00:00"):
            assert datetime.utcnow() == datetime(2025, 12, 7, 12, 0, 0)
    """
    return freeze_time


# ============================================================================
# Authentication Fixtures
# ============================================================================


@pytest.fixture
def auth_headers(test_user) -> dict:
    """Generate auth headers with valid JWT token."""
    from app.core.security import create_access_token

    token = create_access_token(
        user_id=str(test_user.id),
        role=test_user.role,
    )
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def admin_auth_headers(test_admin) -> dict:
    """Generate auth headers with admin JWT token."""
    from app.core.security import create_access_token

    token = create_access_token(
        user_id=str(test_admin.id),
        role=test_admin.role,
    )
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def invalid_auth_headers() -> dict:
    """Generate auth headers with invalid token."""
    return {"Authorization": "Bearer invalid_token_xyz"}


@pytest.fixture
def expired_auth_headers(test_user, frozen_time) -> dict:
    """Generate auth headers with expired token."""
    from app.core.security import create_access_token

    # Create token with very short expiration
    with frozen_time("2025-01-01 00:00:00"):
        token = create_access_token(
            user_id=str(test_user.id),
            role=test_user.role,
        )

    return {"Authorization": f"Bearer {token}"}


# ============================================================================
# Configuration Fixtures
# ============================================================================


@pytest.fixture(autouse=True)
def reset_app_state():
    """Reset application state before each test."""
    # Clear any global caches
    try:
        from app.core import cache

        if hasattr(cache, "_cache"):
            cache._cache.clear()
    except (ImportError, AttributeError):
        pass

    yield


@pytest.fixture
def test_config():
    """Fixture providing test configuration."""
    from app.core.config import settings

    return settings
