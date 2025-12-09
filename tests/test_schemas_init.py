"""
Tests for app.schemas.__init__ module.

Schemas module exports and imports.
"""

import pytest


@pytest.mark.unit
class TestSchemasModuleExports:
    """Test schemas module exists and is importable."""

    def test_schemas_module_exists(self):
        """Test schemas module can be imported.

        Test: module import
        Given: schemas module
        When: importing
        Then: import succeeds
        """
        try:
            import app.schemas
        except ImportError:
            pytest.fail("Cannot import app.schemas module")

    def test_schemas_module_has_all_attribute(self):
        """Test schemas module has __all__ attribute.

        Test: module exports
        Given: schemas module
        When: checking __all__
        Then: __all__ attribute exists
        """
        import app.schemas
        assert hasattr(app.schemas, "__all__")
