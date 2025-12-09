"""
Tests for app.core.logging module.

Logging configuration tests.
"""

import pytest
import logging

from app.core.logging import get_logging_config, setup_logging, get_logger
from app.core.config import settings


@pytest.mark.unit
class TestLoggingConfiguration:
    """Test logging configuration."""

    def test_get_logging_config_returns_dict(self):
        """Test get_logging_config returns dictionary.

        Test: configuration
        Given: no arguments
        When: calling get_logging_config()
        Then: returns dict with required keys
        """
        config = get_logging_config()

        assert isinstance(config, dict)
        assert "version" in config
        assert "formatters" in config
        assert "handlers" in config
        assert "loggers" in config

    def test_logging_config_has_handlers(self):
        """Test logging config has console and file handlers.

        Test: handlers
        Given: logging configuration
        When: checking handlers
        Then: has console and file handlers
        """
        config = get_logging_config()

        assert "console" in config["handlers"]
        assert "file" in config["handlers"]

    def test_logging_config_has_formatters(self):
        """Test logging config has standard and json formatters.

        Test: formatters
        Given: logging configuration
        When: checking formatters
        Then: has standard and json formatters
        """
        config = get_logging_config()

        assert "standard" in config["formatters"]
        assert "json" in config["formatters"]

    def test_logging_config_app_logger(self):
        """Test logging config has app logger.

        Test: logger configuration
        Given: logging configuration
        When: checking loggers
        Then: has app logger
        """
        config = get_logging_config()

        assert "app" in config["loggers"]
        assert config["loggers"]["app"]["level"] == settings.LOG_LEVEL

    def test_logging_config_log_level_from_settings(self):
        """Test logging config uses settings log level.

        Test: settings integration
        Given: logging configuration
        When: checking log level
        Then: matches settings.LOG_LEVEL
        """
        config = get_logging_config()

        assert config["loggers"]["app"]["level"] == settings.LOG_LEVEL
        assert config["handlers"]["console"]["level"] == settings.LOG_LEVEL

    def test_setup_logging_does_not_raise(self):
        """Test setup_logging completes without error.

        Test: setup
        Given: no arguments
        When: calling setup_logging()
        Then: completes without raising error
        """
        try:
            setup_logging()
        except Exception as e:
            pytest.fail(f"setup_logging() raised {type(e).__name__}: {e}")

    def test_get_logger_returns_logger(self):
        """Test get_logger returns Logger instance.

        Test: logger creation
        Given: logger name
        When: calling get_logger()
        Then: returns logging.Logger instance
        """
        logger = get_logger(__name__)

        assert isinstance(logger, logging.Logger)
        assert logger.name == __name__

    def test_get_logger_caches_instances(self):
        """Test get_logger returns same instance for same name.

        Test: logger caching
        Given: same logger name called twice
        When: getting logger
        Then: returns same instance
        """
        logger1 = get_logger("test_logger")
        logger2 = get_logger("test_logger")

        assert logger1 is logger2

    def test_logging_config_json_format_when_configured(self):
        """Test logging uses JSON format when configured.

        Test: format selection
        Given: LOG_FORMAT = "json"
        When: getting logging config
        Then: uses json formatter for handlers
        """
        config = get_logging_config()

        if settings.LOG_FORMAT == "json":
            assert config["handlers"]["console"]["formatter"] == "json"
            assert config["handlers"]["file"]["formatter"] == "json"
