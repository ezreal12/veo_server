"""
Tests for app.core.__init__ module.

Core module exports and imports.
"""

import pytest


@pytest.mark.unit
class TestCoreModuleExports:
    """Test core module properly exports all components."""

    def test_core_module_imports_settings(self):
        """Test core module exports settings.

        Test: import
        Given: core module
        When: importing settings
        Then: settings is available
        """
        from app.core import settings

        assert settings is not None

    def test_core_module_imports_database(self):
        """Test core module exports database components.

        Test: import
        Given: core module
        When: importing database functions
        Then: functions are available
        """
        from app.core import Base, get_db, init_db, drop_db, close_db

        assert Base is not None
        assert get_db is not None
        assert init_db is not None
        assert drop_db is not None
        assert close_db is not None

    def test_core_module_imports_security(self):
        """Test core module exports security functions.

        Test: import
        Given: core module
        When: importing security functions
        Then: functions are available
        """
        from app.core import (
            hash_password,
            verify_password,
            create_access_token,
            create_refresh_token,
            verify_token,
            decode_token,
            is_token_expired,
        )

        assert hash_password is not None
        assert verify_password is not None
        assert create_access_token is not None
        assert create_refresh_token is not None
        assert verify_token is not None
        assert decode_token is not None
        assert is_token_expired is not None

    def test_core_module_imports_dependencies(self):
        """Test core module exports dependency functions.

        Test: import
        Given: core module
        When: importing dependencies
        Then: functions are available
        """
        from app.core import (
            get_current_user,
            get_current_admin,
            get_optional_user,
            verify_user_owns_resource,
        )

        assert get_current_user is not None
        assert get_current_admin is not None
        assert get_optional_user is not None
        assert verify_user_owns_resource is not None

    def test_core_module_imports_exceptions(self):
        """Test core module exports exception classes.

        Test: import
        Given: core module
        When: importing exceptions
        Then: exceptions are available
        """
        from app.core import (
            VeoException,
            Unauthorized,
            InvalidCredentials,
            TokenExpired,
            Forbidden,
            NotFound,
            InsufficientCredit,
        )

        assert VeoException is not None
        assert Unauthorized is not None
        assert InvalidCredentials is not None
        assert TokenExpired is not None
        assert Forbidden is not None
        assert NotFound is not None
        assert InsufficientCredit is not None

    def test_core_module_imports_logging(self):
        """Test core module exports logging functions.

        Test: import
        Given: core module
        When: importing logging functions
        Then: functions are available
        """
        from app.core import setup_logging, get_logger

        assert setup_logging is not None
        assert get_logger is not None
