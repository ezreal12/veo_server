"""
Tests for app.models.__init__ module.

Models module exports and imports.
"""

import pytest


@pytest.mark.unit
class TestModelsModuleExports:
    """Test models module exists and is importable."""

    def test_models_module_exists(self):
        """Test models module can be imported.

        Test: module import
        Given: models module
        When: importing
        Then: import succeeds
        """
        try:
            import app.models
        except ImportError:
            pytest.fail("Cannot import app.models module")

    def test_models_module_has_all_attribute(self):
        """Test models module has __all__ attribute.

        Test: module exports
        Given: models module
        When: checking __all__
        Then: __all__ attribute exists
        """
        import app.models
        assert hasattr(app.models, "__all__")
