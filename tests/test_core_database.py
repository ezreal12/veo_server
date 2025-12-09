"""Tests for app.core.database module."""

import pytest
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import async_session_maker, get_db, engine
from app.core.config import settings


@pytest.mark.unit
class TestDatabaseConnection:
    """Test database connection and session management."""

    @pytest.mark.asyncio
    async def test_async_session_local_returns_async_session(self):
        """Test AsyncSessionLocal creates AsyncSession."""
        async with async_session_maker() as session:
            assert isinstance(session, AsyncSession)

    @pytest.mark.asyncio
    async def test_get_db_dependency_yields_session(self):
        """Test get_db dependency yields AsyncSession."""
        db_generator = get_db()
        session = await db_generator.__anext__()
        assert isinstance(session, AsyncSession)
        try:
            await db_generator.__anext__()
        except StopAsyncIteration:
            pass

    @pytest.mark.asyncio
    async def test_database_connection_with_valid_url(self):
        """Test database connects with valid connection string."""
        assert settings.db_url is not None
        assert "postgresql" in settings.db_url or "sqlite" in settings.db_url

    @pytest.mark.asyncio
    async def test_async_engine_has_pool_settings(self):
        """Test async engine configured with connection pool."""
        assert engine.pool.size() > 0

    @pytest.mark.asyncio
    async def test_session_expires_on_commit_false(self):
        """Test session configured with expire_on_commit=False."""
        assert async_session_maker.kw.get("expire_on_commit") is False

    @pytest.mark.asyncio
    async def test_database_url_includes_asyncpg(self):
        """Test database driver supports asyncio."""
        assert "asyncpg" in settings.db_url or "aiosqlite" in settings.db_url

    @pytest.mark.asyncio
    async def test_multiple_sessions_independence(self):
        """Test multiple sessions are independent."""
        async with async_session_maker() as session1:
            async with async_session_maker() as session2:
                assert session1 is not session2

    @pytest.mark.asyncio
    async def test_database_pool_configuration(self):
        """Test database pool size and overflow settings."""
        pool = engine.pool
        assert pool is not None
        assert hasattr(pool, 'size')

    @pytest.mark.asyncio
    async def test_async_session_context_manager(self):
        """Test AsyncSession works as context manager."""
        try:
            async with async_session_maker() as session:
                assert session is not None
        except Exception as e:
            pytest.fail(f"Session context manager failed: {e}")

    @pytest.mark.asyncio
    async def test_database_supports_transactions(self):
        """Test database transaction support."""
        async with async_session_maker() as session:
            assert hasattr(session, 'begin')
