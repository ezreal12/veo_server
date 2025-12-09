"""
Tests for app.utils.constants module.

Global constants definition and accessibility tests.
"""

import pytest

from app.utils import constants


@pytest.mark.unit
class TestUserConstants:
    """Test user-related constants."""

    def test_user_roles_defined(self):
        """Test user roles are defined.

        Test: constants definition
        Given: constants module
        When: checking user roles
        Then: all roles are defined
        """
        assert constants.USER_ROLE_USER == "user"
        assert constants.USER_ROLE_PREMIUM == "premium"
        assert constants.USER_ROLE_ADMIN == "admin"

    def test_user_roles_list(self):
        """Test user roles list is accessible.

        Test: constants list
        Given: USER_ROLES constant
        When: checking value
        Then: is list with all roles
        """
        assert "user" in constants.USER_ROLES
        assert "premium" in constants.USER_ROLES
        assert "admin" in constants.USER_ROLES

    def test_user_statuses_defined(self):
        """Test user status constants are defined.

        Test: constants definition
        Given: constants module
        When: checking statuses
        Then: all statuses are defined
        """
        assert constants.USER_STATUS_ACTIVE == "active"
        assert constants.USER_STATUS_INACTIVE == "inactive"
        assert constants.USER_STATUS_SUSPENDED == "suspended"
        assert constants.USER_STATUS_DELETED == "deleted"


@pytest.mark.unit
class TestVideoConstants:
    """Test video-related constants."""

    def test_video_models_defined(self):
        """Test video model constants are defined.

        Test: constants definition
        Given: constants module
        When: checking video models
        Then: all models are defined
        """
        assert constants.VIDEO_MODEL_GOOGLE_VEO_2 == "google-veo-2"
        assert constants.VIDEO_MODEL_GOOGLE_VEO_1 == "google-veo-1"
        assert constants.VIDEO_MODEL_OPENAI_SORA == "openai-sora"

    def test_video_models_list(self):
        """Test video models list is accessible.

        Test: constants list
        Given: VIDEO_MODELS constant
        When: checking value
        Then: is list with all models
        """
        assert "google-veo-2" in constants.VIDEO_MODELS
        assert "openai-sora" in constants.VIDEO_MODELS

    def test_video_resolutions_defined(self):
        """Test video resolution constants are defined.

        Test: constants definition
        Given: constants module
        When: checking resolutions
        Then: all resolutions are defined
        """
        assert constants.VIDEO_RESOLUTION_720P == "720p"
        assert constants.VIDEO_RESOLUTION_1080P == "1080p"
        assert constants.VIDEO_RESOLUTION_4K == "4k"

    def test_video_duration_bounds(self):
        """Test video duration boundary constants.

        Test: boundary constants
        Given: duration constants
        When: checking values
        Then: min is 1, max is 120
        """
        assert constants.VIDEO_DURATION_MIN == 1
        assert constants.VIDEO_DURATION_MAX == 120

    def test_video_job_statuses_defined(self):
        """Test video job status constants.

        Test: constants definition
        Given: constants module
        When: checking statuses
        Then: all statuses are defined
        """
        assert constants.VIDEO_JOB_STATUS_PENDING == "pending"
        assert constants.VIDEO_JOB_STATUS_PROCESSING == "processing"
        assert constants.VIDEO_JOB_STATUS_COMPLETED == "completed"
        assert constants.VIDEO_JOB_STATUS_FAILED == "failed"
        assert constants.VIDEO_JOB_STATUS_CANCELLED == "cancelled"


@pytest.mark.unit
class TestPaymentConstants:
    """Test payment-related constants."""

    def test_payment_statuses_defined(self):
        """Test payment status constants.

        Test: constants definition
        Given: constants module
        When: checking statuses
        Then: all statuses are defined
        """
        assert constants.PAYMENT_STATUS_PENDING == "pending"
        assert constants.PAYMENT_STATUS_COMPLETED == "completed"
        assert constants.PAYMENT_STATUS_FAILED == "failed"

    def test_payment_statuses_list(self):
        """Test payment statuses list.

        Test: constants list
        Given: PAYMENT_STATUSES constant
        When: checking value
        Then: is list with all statuses
        """
        assert "pending" in constants.PAYMENT_STATUSES
        assert "completed" in constants.PAYMENT_STATUSES
        assert "failed" in constants.PAYMENT_STATUSES


@pytest.mark.unit
class TestCreditConstants:
    """Test credit-related constants."""

    def test_credit_defaults_defined(self):
        """Test credit default constants.

        Test: constants definition
        Given: constants module
        When: checking credit defaults
        Then: values are defined
        """
        assert constants.CREDIT_DEFAULT_BALANCE == 10_000
        assert constants.CREDIT_COST_VIDEO_720P == 100
        assert constants.CREDIT_COST_VIDEO_1080P == 200
        assert constants.CREDIT_COST_VIDEO_4K == 500


@pytest.mark.unit
class TestValidationConstants:
    """Test validation-related constants."""

    def test_email_validation_constants(self):
        """Test email validation constants.

        Test: constants definition
        Given: constants module
        When: checking email constants
        Then: min/max length defined
        """
        assert constants.EMAIL_MIN_LENGTH == 5
        assert constants.EMAIL_MAX_LENGTH == 255

    def test_password_validation_constants(self):
        """Test password validation constants.

        Test: constants definition
        Given: constants module
        When: checking password constants
        Then: min/max length defined
        """
        assert constants.PASSWORD_MIN_LENGTH == 8
        assert constants.PASSWORD_MAX_LENGTH == 128

    def test_username_validation_constants(self):
        """Test username validation constants.

        Test: constants definition
        Given: constants module
        When: checking username constants
        Then: min/max length defined
        """
        assert constants.USERNAME_MIN_LENGTH == 3
        assert constants.USERNAME_MAX_LENGTH == 32

    def test_pagination_constants(self):
        """Test pagination constants.

        Test: constants definition
        Given: constants module
        When: checking pagination constants
        Then: values are defined
        """
        assert constants.PAGINATION_DEFAULT_LIMIT == 20
        assert constants.PAGINATION_MAX_LIMIT == 100
        assert constants.PAGINATION_DEFAULT_OFFSET == 0

    def test_token_ttl_constants(self):
        """Test token TTL constants.

        Test: constants definition
        Given: constants module
        When: checking token TTL
        Then: access=15min, refresh=7days
        """
        assert constants.TOKEN_EXPIRE_ACCESS == 15 * 60  # 15 minutes
        assert constants.TOKEN_EXPIRE_REFRESH == 7 * 24 * 60 * 60  # 7 days
