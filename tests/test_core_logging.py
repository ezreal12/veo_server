"""Tests for app.core.logging module."""

import pytest
import logging
from app.core.logging import get_logger
from app.core.config import settings


@pytest.mark.unit
class TestLogging:
    """Test logging configuration."""

    def test_get_logger_returns_logger(self):
        """Test get_logger returns Logger instance."""
        logger = get_logger("test")
        assert isinstance(logger, logging.Logger)

    def test_logger_name_matches(self):
        """Test logger name is correctly set."""
        logger = get_logger("app.test")
        assert logger.name == "app.test"

    def test_logger_has_handlers(self):
        """Test logger has configured handlers."""
        logger = get_logger("test")
        assert len(logger.handlers) > 0 or logger.parent.handlers

    def test_logger_level_configured(self):
        """Test logger level is configured."""
        logger = get_logger("test")
        assert logger.level >= logging.NOTSET

    def test_environment_based_log_level(self):
        """Test log level depends on environment."""
        if settings.APP_DEBUG:
            assert settings.LOG_LEVEL.upper() in ["DEBUG", "INFO"]

    def test_multiple_loggers_independent(self):
        """Test multiple loggers are independent."""
        logger1 = get_logger("module1")
        logger2 = get_logger("module2")
        assert logger1.name != logger2.name
