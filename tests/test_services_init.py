"""
Tests for app.services.__init__ module.

Services module exports and imports.
"""

import pytest


@pytest.mark.unit
class TestServicesModuleExports:
    """Test services module exists and is importable."""

    def test_services_module_exists(self):
        """Test services module can be imported.

        Test: module import
        Given: services module
        When: importing
        Then: import succeeds
        """
        try:
            import app.services
        except ImportError:
            pytest.fail("Cannot import app.services module")

    def test_services_module_has_all_attribute(self):
        """Test services module has __all__ attribute.

        Test: module exports
        Given: services module
        When: checking __all__
        Then: __all__ attribute exists
        """
        import app.services
        assert hasattr(app.services, "__all__")
