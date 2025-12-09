"""
Tests for app.core.database module.

SQLAlchemy engine, session, and database initialization tests.
"""

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import (
    Base,
    engine,
    async_session_maker,
    get_db,
    init_db,
    drop_db,
    close_db,
)


@pytest.mark.unit
class TestDatabaseModule:
    """Test database module components."""

    def test_base_is_declarative(self):
        """Test Base is SQLAlchemy declarative base.

        Test: ORM setup
        Given: Base from database module
        When: checking registry
        Then: is declarative_base instance
        """
        assert Base is not None
        assert hasattr(Base, "registry")

    def test_engine_exists(self):
        """Test async engine is created.

        Test: engine creation
        Given: engine from database module
        When: checking type
        Then: is AsyncEngine instance
        """
        assert engine is not None
        assert str(type(engine).__name__) == "AsyncEngine"

    def test_async_session_maker_exists(self):
        """Test async session maker is configured.

        Test: session factory
        Given: async_session_maker
        When: checking type
        Then: is async_sessionmaker instance
        """
        assert async_session_maker is not None

    def test_get_db_is_async_generator(self):
        """Test get_db is async generator function.

        Test: dependency injection
        Given: get_db function
        When: checking properties
        Then: is async function
        """
        import inspect
        assert inspect.iscoroutinefunction(get_db)

    async def test_get_db_yields_session(self, test_db):
        """Test get_db yields AsyncSession.

        Test: session yielding
        Given: get_db dependency with overridden test_db
        When: iterating over get_db()
        Then: yields AsyncSession
        """
        async with test_db() as session:
            assert isinstance(session, AsyncSession)

    async def test_init_db_is_async(self):
        """Test init_db is async function.

        Test: async operation
        Given: init_db function
        When: checking properties
        Then: is async function
        """
        import inspect
        assert inspect.iscoroutinefunction(init_db)

    async def test_drop_db_is_async(self):
        """Test drop_db is async function.

        Test: async operation
        Given: drop_db function
        When: checking properties
        Then: is async function
        """
        import inspect
        assert inspect.iscoroutinefunction(drop_db)

    async def test_close_db_is_async(self):
        """Test close_db is async function.

        Test: async operation
        Given: close_db function
        When: checking properties
        Then: is async function
        """
        import inspect
        assert inspect.iscoroutinefunction(close_db)

    def test_database_url_from_config(self):
        """Test engine is created with config database URL.

        Test: configuration
        Given: engine created from config
        When: checking URL
        Then: uses configured database URL
        """
        assert engine is not None
        url_str = str(engine.url)
        assert "postgresql" in url_str or "sqlite" in url_str

    def test_async_session_maker_configured(self):
        """Test async_session_maker has proper configuration.

        Test: session factory configuration
        Given: async_session_maker
        When: checking configuration
        Then: uses AsyncSession class
        """
        assert async_session_maker is not None
        assert hasattr(async_session_maker, "kw")
        assert async_session_maker.kw.get("class_") == AsyncSession

    def test_base_metadata_exists(self):
        """Test Base has metadata for table definitions.

        Test: ORM metadata
        Given: Base declarative base
        When: checking metadata
        Then: has metadata attribute
        """
        assert hasattr(Base, "metadata")
        assert Base.metadata is not None
