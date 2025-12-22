"""
VEO Server - Database Configuration

SQLAlchemy 비동기 엔진, 세션, Base 모델 설정
"""

from typing import AsyncGenerator

from sqlalchemy.ext.asyncio import (
    create_async_engine,
    AsyncSession,
    async_sessionmaker,
)
from sqlalchemy.orm import declarative_base
from sqlalchemy.pool import QueuePool

from app.core.config import settings


Base = declarative_base()


# Create async engine
engine = create_async_engine(
    settings.db_url,
    echo=settings.APP_DEBUG,
    future=True,
    pool_pre_ping=True,
    poolclass=QueuePool,
    pool_size=20,
    max_overflow=0,
    connect_args={"timeout": 30},
)

# Create async session factory
async_session_maker = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """
    FastAPI dependency for database session.

    Automatically commits transaction after request completes successfully,
    or rolls back on exception.

    Yields:
        AsyncSession: Database session

    Usage:
        @app.get("/users")
        async def get_users(db: AsyncSession = Depends(get_db)):
            ...
    """
    async with async_session_maker() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


async def init_db() -> None:
    """
    Initialize database (create all tables).

    Should be called once at application startup.
    """
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def drop_db() -> None:
    """
    Drop all tables from database.

    WARNING: This will delete all data!
    Only use for testing or development.
    """
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


async def close_db() -> None:
    """
    Close database connections.

    Should be called at application shutdown.
    """
    await engine.dispose()
