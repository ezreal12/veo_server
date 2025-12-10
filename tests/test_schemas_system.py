"""
Tests for System schemas.

Tests for admin action, API key, webhook, system config-related Pydantic schemas.
"""

import pytest
from uuid import uuid4
from datetime import datetime
from pydantic import ValidationError

from app.schemas.system import (
    AdminActionRead,
    APIKeyCreate,
    APIKeyRead,
    WebhookEventRead,
    SystemConfigRead,
    FeatureFlagRead,
)


@pytest.mark.unit
class TestAdminActionSchema:
    """Test admin action schema."""

    def test_admin_action_read_valid(self):
        """Test valid AdminActionRead schema.

        Test: schema validation
        Given: valid admin action data
        When: creating AdminActionRead instance
        Then: instance created successfully
        """
        data = {
            "id": uuid4(),
            "admin_id": uuid4(),
            "action_type": "DELETE_USER",
            "target_resource": "user",
            "target_id": str(uuid4()),
            "reason": "Spam account",
            "created_at": datetime.now(),
            "updated_at": datetime.now(),
        }
        schema = AdminActionRead(**data)
        assert schema.action_type == "DELETE_USER"
        assert schema.target_resource == "user"
        assert schema.reason == "Spam account"

    def test_admin_action_read_without_reason(self):
        """Test AdminActionRead without optional reason field.

        Test: schema validation
        Given: admin action data without reason
        When: creating AdminActionRead instance
        Then: instance created successfully with reason=None
        """
        data = {
            "id": uuid4(),
            "admin_id": uuid4(),
            "action_type": "UPDATE_CONFIG",
            "target_resource": "config",
            "target_id": "sys_config_1",
            "created_at": datetime.now(),
            "updated_at": datetime.now(),
        }
        schema = AdminActionRead(**data)
        assert schema.reason is None


@pytest.mark.unit
class TestAPIKeySchemas:
    """Test API key schemas."""

    def test_api_key_create_valid(self):
        """Test valid APIKeyCreate schema.

        Test: schema validation
        Given: valid API key data
        When: creating APIKeyCreate instance
        Then: instance created successfully
        """
        user_id = uuid4()
        data = {
            "user_id": user_id,
            "name": "Production API Key",
        }
        schema = APIKeyCreate(**data)
        assert schema.user_id == user_id
        assert schema.name == "Production API Key"

    def test_api_key_read_valid(self):
        """Test valid APIKeyRead schema.

        Test: schema validation
        Given: valid API key read data
        When: creating APIKeyRead instance
        Then: instance created successfully
        """
        data = {
            "id": uuid4(),
            "user_id": uuid4(),
            "name": "Test API Key",
            "is_active": True,
            "last_used_at": datetime.now(),
            "created_at": datetime.now(),
            "updated_at": datetime.now(),
        }
        schema = APIKeyRead(**data)
        assert schema.name == "Test API Key"
        assert schema.is_active is True
        assert schema.last_used_at is not None

    def test_api_key_read_never_used(self):
        """Test APIKeyRead with never-used key (last_used_at=None).

        Test: schema validation
        Given: API key data without last_used_at
        When: creating APIKeyRead instance
        Then: instance created successfully with last_used_at=None
        """
        data = {
            "id": uuid4(),
            "user_id": uuid4(),
            "name": "New API Key",
            "is_active": False,
            "created_at": datetime.now(),
            "updated_at": datetime.now(),
        }
        schema = APIKeyRead(**data)
        assert schema.last_used_at is None


@pytest.mark.unit
class TestWebhookEventSchema:
    """Test webhook event schema."""

    def test_webhook_event_read_valid(self):
        """Test valid WebhookEventRead schema.

        Test: schema validation
        Given: valid webhook event data
        When: creating WebhookEventRead instance
        Then: instance created successfully
        """
        data = {
            "id": uuid4(),
            "event_type": "payment.success",
            "payload": {"user_id": str(uuid4()), "amount": 100.0},
            "status": "SENT",
            "retries": 0,
            "created_at": datetime.now(),
            "updated_at": datetime.now(),
        }
        schema = WebhookEventRead(**data)
        assert schema.event_type == "payment.success"
        assert schema.status == "SENT"
        assert schema.retries == 0
        assert "user_id" in schema.payload

    def test_webhook_event_read_with_retries(self):
        """Test WebhookEventRead with retry count.

        Test: schema validation
        Given: webhook event data with retries
        When: creating WebhookEventRead instance
        Then: instance created successfully
        """
        data = {
            "id": uuid4(),
            "event_type": "video.completed",
            "payload": {"video_id": str(uuid4())},
            "status": "FAILED",
            "retries": 3,
            "created_at": datetime.now(),
            "updated_at": datetime.now(),
        }
        schema = WebhookEventRead(**data)
        assert schema.retries == 3
        assert schema.status == "FAILED"

    def test_webhook_event_invalid_status(self):
        """Test invalid webhook status validation.

        Test: schema validation
        Given: invalid status value
        When: creating WebhookEventRead instance
        Then: ValidationError raised
        """
        with pytest.raises(ValidationError) as exc_info:
            WebhookEventRead(
                id=uuid4(),
                event_type="test.event",
                payload={},
                status="INVALID_STATUS",
                created_at=datetime.now(),
                updated_at=datetime.now(),
            )
        assert "status" in str(exc_info.value)

    def test_webhook_event_invalid_retries(self):
        """Test invalid retries validation (must be >= 0).

        Test: schema validation
        Given: negative retries value
        When: creating WebhookEventRead instance
        Then: ValidationError raised
        """
        with pytest.raises(ValidationError) as exc_info:
            WebhookEventRead(
                id=uuid4(),
                event_type="test.event",
                payload={},
                status="PENDING",
                retries=-1,
                created_at=datetime.now(),
                updated_at=datetime.now(),
            )
        assert "retries" in str(exc_info.value)


@pytest.mark.unit
class TestSystemConfigSchema:
    """Test system config schema."""

    def test_system_config_read_valid(self):
        """Test valid SystemConfigRead schema.

        Test: schema validation
        Given: valid system config data
        When: creating SystemConfigRead instance
        Then: instance created successfully
        """
        data = {
            "id": uuid4(),
            "key": "max_upload_size",
            "value": {"size_mb": 100, "unit": "MB"},
            "description": "Maximum file upload size",
            "created_at": datetime.now(),
            "updated_at": datetime.now(),
        }
        schema = SystemConfigRead(**data)
        assert schema.key == "max_upload_size"
        assert schema.value["size_mb"] == 100
        assert schema.description == "Maximum file upload size"

    def test_system_config_read_without_description(self):
        """Test SystemConfigRead without optional description.

        Test: schema validation
        Given: system config data without description
        When: creating SystemConfigRead instance
        Then: instance created successfully with description=None
        """
        data = {
            "id": uuid4(),
            "key": "api_rate_limit",
            "value": {"requests_per_minute": 60},
            "created_at": datetime.now(),
            "updated_at": datetime.now(),
        }
        schema = SystemConfigRead(**data)
        assert schema.description is None


@pytest.mark.unit
class TestFeatureFlagSchema:
    """Test feature flag schema."""

    def test_feature_flag_read_valid(self):
        """Test valid FeatureFlagRead schema.

        Test: schema validation
        Given: valid feature flag data
        When: creating FeatureFlagRead instance
        Then: instance created successfully
        """
        data = {
            "id": uuid4(),
            "name": "enable_new_ui",
            "enabled": True,
            "description": "Enable new UI design",
            "created_at": datetime.now(),
            "updated_at": datetime.now(),
        }
        schema = FeatureFlagRead(**data)
        assert schema.name == "enable_new_ui"
        assert schema.enabled is True
        assert schema.description == "Enable new UI design"

    def test_feature_flag_read_disabled(self):
        """Test FeatureFlagRead with disabled flag.

        Test: schema validation
        Given: disabled feature flag data
        When: creating FeatureFlagRead instance
        Then: instance created successfully
        """
        data = {
            "id": uuid4(),
            "name": "beta_feature",
            "enabled": False,
            "created_at": datetime.now(),
            "updated_at": datetime.now(),
        }
        schema = FeatureFlagRead(**data)
        assert schema.enabled is False
        assert schema.description is None
