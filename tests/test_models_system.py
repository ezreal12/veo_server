"""
Tests for app.models.system module.

System models: AdminAction, APIKey, WebhookEvent, SystemConfig, FeatureFlag
"""

import pytest
from datetime import datetime, timezone
from uuid import uuid4
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.system import AdminAction, APIKey, WebhookEvent, WebhookEventStatus, SystemConfig, FeatureFlag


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


@pytest.mark.asyncio
@pytest.mark.unit
class TestAPIKey:
    """Test APIKey model."""

    async def test_api_key_creation(self, db_session: AsyncSession):
        """Test APIKey model creation.

        Test: model instantiation
        Given: APIKey attributes
        When: creating APIKey
        Then: instance created with correct attributes
        """
        user_id = uuid4()

        api_key = APIKey(
            id=uuid4(),
            user_id=user_id,
            key_hash="hashed_api_key_abc123",
            name="Production API Key",
            is_active=True,
            last_used_at=None,
            created_at=datetime.now(timezone.utc)
        )

        assert api_key.user_id == user_id
        assert api_key.key_hash == "hashed_api_key_abc123"
        assert api_key.name == "Production API Key"
        assert api_key.is_active is True
        assert api_key.last_used_at is None
        assert isinstance(api_key.created_at, datetime)

    async def test_api_key_persistence(self, db_session: AsyncSession):
        """Test APIKey persistence.

        Test: database persistence
        Given: APIKey instance
        When: adding to database
        Then: persisted and retrievable
        """
        user_id = uuid4()

        api_key = APIKey(
            id=uuid4(),
            user_id=user_id,
            key_hash="hashed_key_xyz789",
            name="Test API Key",
            is_active=True
        )

        db_session.add(api_key)
        await db_session.commit()
        await db_session.refresh(api_key)

        # Retrieve from database
        result = await db_session.execute(
            select(APIKey).where(APIKey.id == api_key.id)
        )
        retrieved = result.scalar_one()

        assert retrieved.id == api_key.id
        assert retrieved.user_id == user_id
        assert retrieved.key_hash == "hashed_key_xyz789"
        assert retrieved.name == "Test API Key"
        assert retrieved.is_active is True
        assert retrieved.last_used_at is None
        assert retrieved.created_at is not None

    async def test_api_key_last_used_update(self, db_session: AsyncSession):
        """Test APIKey last_used_at update.

        Test: timestamp update
        Given: APIKey with last_used_at=None
        When: updating last_used_at
        Then: timestamp updated correctly
        """
        user_id = uuid4()
        api_key = APIKey(
            id=uuid4(),
            user_id=user_id,
            key_hash="hash_test",
            name="Test Key",
            is_active=True,
            last_used_at=None
        )

        db_session.add(api_key)
        await db_session.commit()

        # Update last_used_at
        now = datetime.now(timezone.utc)
        api_key.last_used_at = now
        await db_session.commit()
        await db_session.refresh(api_key)

        assert api_key.last_used_at is not None
        assert isinstance(api_key.last_used_at, datetime)

    async def test_api_key_required_fields(self, db_session: AsyncSession):
        """Test APIKey required fields.

        Test: required fields validation
        Given: APIKey without required fields
        When: attempting to persist
        Then: validation error or integrity error
        """
        # Test without user_id - should fail
        with pytest.raises(Exception):
            api_key = APIKey(
                id=uuid4(),
                key_hash="test_hash",
                name="Invalid Key"
            )
            db_session.add(api_key)
            await db_session.commit()


@pytest.mark.asyncio
@pytest.mark.unit
class TestWebhookEvent:
    """Test WebhookEvent model."""

    async def test_webhook_event_creation(self, db_session: AsyncSession):
        """Test WebhookEvent model creation.

        Test: model instantiation
        Given: WebhookEvent attributes
        When: creating WebhookEvent
        Then: instance created with correct attributes
        """
        payload = {"user_id": str(uuid4()), "action": "payment_success"}

        webhook = WebhookEvent(
            id=uuid4(),
            event_type="payment.success",
            payload=payload,
            status=WebhookEventStatus.PENDING,
            retries=0,
            created_at=datetime.now(timezone.utc)
        )

        assert webhook.event_type == "payment.success"
        assert webhook.payload == payload
        assert webhook.status == WebhookEventStatus.PENDING
        assert webhook.retries == 0

    async def test_webhook_event_persistence(self, db_session: AsyncSession):
        """Test WebhookEvent persistence.

        Test: database persistence
        Given: WebhookEvent instance
        When: adding to database
        Then: persisted and retrievable
        """
        payload = {"event": "test"}

        webhook = WebhookEvent(
            id=uuid4(),
            event_type="test.event",
            payload=payload,
            status=WebhookEventStatus.SENT,
            retries=1
        )

        db_session.add(webhook)
        await db_session.commit()
        await db_session.refresh(webhook)

        result = await db_session.execute(
            select(WebhookEvent).where(WebhookEvent.id == webhook.id)
        )
        retrieved = result.scalar_one()

        assert retrieved.id == webhook.id
        assert retrieved.event_type == "test.event"
        assert retrieved.payload == payload
        assert retrieved.status == WebhookEventStatus.SENT
        assert retrieved.retries == 1

    async def test_webhook_event_status_enum(self, db_session: AsyncSession):
        """Test WebhookEvent status enum values.

        Test: enum status
        Given: WebhookEvent with different statuses
        When: creating and persisting
        Then: status stored correctly
        """
        for status in [WebhookEventStatus.PENDING, WebhookEventStatus.SENT, WebhookEventStatus.FAILED]:
            webhook = WebhookEvent(
                id=uuid4(),
                event_type="test",
                payload={},
                status=status,
                retries=0
            )
            db_session.add(webhook)

        await db_session.commit()


@pytest.mark.asyncio
@pytest.mark.unit
class TestSystemConfig:
    """Test SystemConfig model."""

    async def test_system_config_creation(self, db_session: AsyncSession):
        """Test SystemConfig model creation.

        Test: model instantiation
        Given: SystemConfig attributes
        When: creating SystemConfig
        Then: instance created with correct attributes
        """
        value_data = {"max_upload_size": 1024000, "allowed_formats": ["mp4", "avi"]}

        config = SystemConfig(
            id=uuid4(),
            key="upload_settings",
            value=value_data,
            description="Upload configuration settings",
            updated_at=datetime.now(timezone.utc)
        )

        assert config.key == "upload_settings"
        assert config.value == value_data
        assert config.description == "Upload configuration settings"

    async def test_system_config_persistence(self, db_session: AsyncSession):
        """Test SystemConfig persistence.

        Test: database persistence
        Given: SystemConfig instance
        When: adding to database
        Then: persisted and retrievable
        """
        value_data = {"enabled": True, "rate": 100}

        config = SystemConfig(
            id=uuid4(),
            key="feature_toggle",
            value=value_data,
            description="Feature toggle config"
        )

        db_session.add(config)
        await db_session.commit()
        await db_session.refresh(config)

        result = await db_session.execute(
            select(SystemConfig).where(SystemConfig.id == config.id)
        )
        retrieved = result.scalar_one()

        assert retrieved.key == "feature_toggle"
        assert retrieved.value == value_data
        assert retrieved.description == "Feature toggle config"

    async def test_system_config_unique_key(self, db_session: AsyncSession):
        """Test SystemConfig key uniqueness.

        Test: unique key constraint
        Given: Two configs with same key
        When: attempting to persist both
        Then: second fails with unique constraint error
        """
        config1 = SystemConfig(
            id=uuid4(),
            key="unique_key",
            value={"val": 1},
            description="First"
        )

        config2 = SystemConfig(
            id=uuid4(),
            key="unique_key",
            value={"val": 2},
            description="Second"
        )

        db_session.add(config1)
        await db_session.commit()

        # Should fail due to unique constraint
        with pytest.raises(Exception):
            db_session.add(config2)
            await db_session.commit()


@pytest.mark.asyncio
@pytest.mark.unit
class TestFeatureFlag:
    """Test FeatureFlag model."""

    async def test_feature_flag_creation(self, db_session: AsyncSession):
        """Test FeatureFlag model creation.

        Test: model instantiation
        Given: FeatureFlag attributes
        When: creating FeatureFlag
        Then: instance created with correct attributes
        """
        flag = FeatureFlag(
            id=uuid4(),
            name="new_ui_enabled",
            enabled=True,
            description="Enable new UI features",
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc)
        )

        assert flag.name == "new_ui_enabled"
        assert flag.enabled is True
        assert flag.description == "Enable new UI features"

    async def test_feature_flag_persistence(self, db_session: AsyncSession):
        """Test FeatureFlag persistence.

        Test: database persistence
        Given: FeatureFlag instance
        When: adding to database
        Then: persisted and retrievable
        """
        flag = FeatureFlag(
            id=uuid4(),
            name="beta_feature",
            enabled=False,
            description="Beta feature toggle"
        )

        db_session.add(flag)
        await db_session.commit()
        await db_session.refresh(flag)

        result = await db_session.execute(
            select(FeatureFlag).where(FeatureFlag.id == flag.id)
        )
        retrieved = result.scalar_one()

        assert retrieved.name == "beta_feature"
        assert retrieved.enabled is False
        assert retrieved.description == "Beta feature toggle"

    async def test_feature_flag_unique_name(self, db_session: AsyncSession):
        """Test FeatureFlag name uniqueness.

        Test: unique name constraint
        Given: Two flags with same name
        When: attempting to persist both
        Then: second fails with unique constraint error
        """
        flag1 = FeatureFlag(
            id=uuid4(),
            name="unique_flag",
            enabled=True,
            description="First"
        )

        flag2 = FeatureFlag(
            id=uuid4(),
            name="unique_flag",
            enabled=False,
            description="Second"
        )

        db_session.add(flag1)
        await db_session.commit()

        # Should fail due to unique constraint
        with pytest.raises(Exception):
            db_session.add(flag2)
            await db_session.commit()

    async def test_feature_flag_toggle(self, db_session: AsyncSession):
        """Test FeatureFlag enable/disable toggle.

        Test: toggle functionality
        Given: FeatureFlag with enabled=True
        When: updating enabled to False
        Then: flag disabled correctly
        """
        flag = FeatureFlag(
            id=uuid4(),
            name="toggle_test",
            enabled=True,
            description="Test toggle"
        )

        db_session.add(flag)
        await db_session.commit()

        # Toggle to False
        flag.enabled = False
        await db_session.commit()
        await db_session.refresh(flag)

        assert flag.enabled is False
