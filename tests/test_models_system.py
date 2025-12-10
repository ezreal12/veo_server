"""
Tests for app.models.system module.

System models: AdminAction, APIKey, WebhookEvent, SystemConfig, FeatureFlag
"""

import pytest
from datetime import datetime, timezone
from uuid import uuid4
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.system import AdminAction


@pytest.mark.asyncio
@pytest.mark.unit
class TestAdminAction:
    """Test AdminAction model."""

    async def test_admin_action_creation(self, db_session: AsyncSession):
        """Test AdminAction model creation.

        Test: model instantiation
        Given: AdminAction attributes
        When: creating AdminAction
        Then: instance created with correct attributes
        """
        admin_id = uuid4()
        target_id = uuid4()

        admin_action = AdminAction(
            id=uuid4(),
            admin_id=admin_id,
            action_type="USER_SUSPEND",
            target_resource="User",
            target_id=target_id,
            reason="Violated terms of service",
            created_at=datetime.now(timezone.utc)
        )

        assert admin_action.admin_id == admin_id
        assert admin_action.action_type == "USER_SUSPEND"
        assert admin_action.target_resource == "User"
        assert admin_action.target_id == target_id
        assert admin_action.reason == "Violated terms of service"
        assert isinstance(admin_action.created_at, datetime)

    async def test_admin_action_persistence(self, db_session: AsyncSession):
        """Test AdminAction persistence.

        Test: database persistence
        Given: AdminAction instance
        When: adding to database
        Then: persisted and retrievable
        """
        admin_id = uuid4()
        target_id = uuid4()

        admin_action = AdminAction(
            id=uuid4(),
            admin_id=admin_id,
            action_type="CONTENT_DELETE",
            target_resource="Video",
            target_id=target_id,
            reason="Copyright violation"
        )

        db_session.add(admin_action)
        await db_session.commit()
        await db_session.refresh(admin_action)

        # Retrieve from database
        result = await db_session.execute(
            select(AdminAction).where(AdminAction.id == admin_action.id)
        )
        retrieved = result.scalar_one()

        assert retrieved.id == admin_action.id
        assert retrieved.admin_id == admin_id
        assert retrieved.action_type == "CONTENT_DELETE"
        assert retrieved.target_resource == "Video"
        assert retrieved.target_id == target_id
        assert retrieved.reason == "Copyright violation"
        assert retrieved.created_at is not None

    async def test_admin_action_required_fields(self, db_session: AsyncSession):
        """Test AdminAction required fields.

        Test: required fields validation
        Given: AdminAction without required fields
        When: attempting to persist
        Then: validation error or integrity error
        """
        # Test without admin_id - should fail
        with pytest.raises(Exception):
            admin_action = AdminAction(
                id=uuid4(),
                action_type="USER_SUSPEND",
                target_resource="User",
                target_id=uuid4()
            )
            db_session.add(admin_action)
            await db_session.commit()
