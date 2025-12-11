"""
Tests for app.utils.__init__ module.

Utils module exports and imports.
"""

import pytest


@pytest.mark.unit
class TestUtilsModuleExports:
    """Test utils module properly exports all components."""

    def test_utils_module_imports_constants(self):
        """Test utils module exports constants.

        Test: import
        Given: utils module
        When: importing constants
        Then: constants are available
        """
        from app.utils import USER_ROLES, VIDEO_MODELS, PAYMENT_STATUSES

        assert USER_ROLES is not None
        assert VIDEO_MODELS is not None
        assert PAYMENT_STATUSES is not None

    def test_utils_module_imports_validators(self):
        """Test utils module exports validators.

        Test: import
        Given: utils module
        When: importing validators
        Then: validators are available
        """
        from app.utils import (
            validate_email,
            validate_password,
            validate_username,
        )

        assert validate_email is not None
        assert validate_password is not None
        assert validate_username is not None

    def test_utils_module_imports_converters(self):
        """Test utils module exports converters.

        Test: import
        Given: utils module
        When: importing converters
        Then: converters are available
        """
        from app.utils import (
            to_uuid,
            to_int,
            to_str,
            to_bool,
            to_dict,
        )

        assert to_uuid is not None
        assert to_int is not None
        assert to_str is not None
        assert to_bool is not None
        assert to_dict is not None

    def test_utils_module_imports_helpers(self):
        """Test utils module exports helpers.

        Test: import
        Given: utils module
        When: importing helpers
        Then: helpers are available
        """
        from app.utils import (
            generate_uuid,
            generate_random_string,
            hash_string,
            now_utc,
            chunk_list,
            flatten_dict,
            safe_get,
            merge_dicts,
        )

        assert generate_uuid is not None
        assert generate_random_string is not None
        assert hash_string is not None
        assert now_utc is not None
        assert chunk_list is not None
        assert flatten_dict is not None
        assert safe_get is not None
        assert merge_dicts is not None
