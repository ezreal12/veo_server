"""
Integration tests for database transaction commits.

Tests the automatic commit behavior of get_db() dependency.
"""

import pytest
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.user import User


class TestDatabaseCommit:
    """Test automatic transaction commits in get_db()."""

    @pytest.mark.asyncio
    async def test_database_commit_persists_data(self, test_db):
        """
        Test that data persisted through get_db() is actually committed.

        This validates that the get_db() dependency properly commits
        transactions after yield completes.
        """
        # Create a user through get_db() dependency
        user_email = "commit_test@example.com"

        async for session in get_db():
            user = User(
                email=user_email,
                username="commit_test_user",
                full_name="Commit Test User",
                hashed_password="hashed_password_here",
            )
            session.add(user)
            # No explicit commit - should be auto-committed by get_db()
            break  # Exit the async generator

        # Verify in a NEW session that the data was committed
        async for session in get_db():
            result = await session.execute(
                select(User).where(User.email == user_email)
            )
            committed_user = result.scalar_one_or_none()

            assert committed_user is not None, (
                "User was not committed to database. "
                "get_db() should auto-commit after yield."
            )
            assert committed_user.email == user_email
            assert committed_user.username == "commit_test_user"
            break

    @pytest.mark.asyncio
    async def test_get_db_dependency_commits_transaction(self, test_db):
        """
        Test that get_db() commits the transaction after successful completion.

        Simulates FastAPI's dependency injection behavior.
        """
        test_username = "auto_commit_test"

        # Simulate FastAPI request lifecycle
        gen = get_db()
        session = await gen.__anext__()

        try:
            # Perform database operations
            user = User(
                email="auto_commit@example.com",
                username=test_username,
                full_name="Auto Commit Test",
                hashed_password="hashed_password",
            )
            session.add(user)
            # No explicit commit
        finally:
            # Trigger the commit by closing the generator
            try:
                await gen.__anext__()
            except StopAsyncIteration:
                pass  # Expected - generator exhausted

        # Verify data persisted in new session
        async for verify_session in get_db():
            result = await verify_session.execute(
                select(User).where(User.username == test_username)
            )
            persisted_user = result.scalar_one_or_none()

            assert persisted_user is not None, (
                "Transaction was not auto-committed"
            )
            assert persisted_user.username == test_username
            break
