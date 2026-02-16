"""
Centralized logging configuration for JJO Industry Classification System.

This module provides a unified logging system with file rotation, custom formatting,
and context-aware logging capabilities.
"""

import logging
import logging.handlers
import sys
from functools import lru_cache
from typing import Any, Dict, Optional

from .settings import get_logging_config, get_settings


class ContextFilter(logging.Filter):
    """Add context information to log records."""

    def __init__(self, context: Dict[str, Any]):
        super().__init__()
        self.context = context

    def filter(self, record: logging.LogRecord) -> bool:
        """Add context to the log record."""
        for key, value in self.context.items():
            setattr(record, key, value)
        return True


class ColorFormatter(logging.Formatter):
    """Custom formatter with color support for console output."""

    # ANSI color codes
    colors = {
        "DEBUG": "\033[36m",  # Cyan
        "INFO": "\033[32m",  # Green
        "WARNING": "\033[33m",  # Yellow
        "ERROR": "\033[31m",  # Red
        "CRITICAL": "\033[35m",  # Magenta
        "RESET": "\033[0m",  # Reset
    }

    def format(self, record: logging.LogRecord) -> str:
        """Format log record with colors for terminal output."""
        if sys.stdout.isatty():  # Only colorize for terminals
            levelname = record.levelname
            if levelname in self.colors:
                record.levelname = (
                    f"{self.colors[levelname]}{levelname}{self.colors['RESET']}"
                )
        return super().format(record)


def setup_logger(
    name: str,
    log_file: Optional[str] = None,
    level: Optional[str] = None,
    propagate: bool = False,
    add_context: Optional[Dict[str, Any]] = None,
) -> logging.Logger:
    """
    Set up a logger with file and console handlers.

    Args:
        name: Logger name (usually __name__)
        log_file: Specific log file name (optional)
        level: Log level (optional, defaults to config)
        propagate: Whether to propagate to parent logger
        add_context: Additional context to add to all log records

    Returns:
        Configured logger instance
    """
    config = get_logging_config()
    settings = get_settings()

    # Create logger
    logger = logging.getLogger(name)
    logger.setLevel(level or config.log_level)
    logger.propagate = propagate

    # Remove existing handlers to avoid duplicates
    logger.handlers = []

    # Console handler with color formatting
    console_handler = logging.StreamHandler(sys.stdout)
    console_formatter = ColorFormatter(config.log_format)
    console_handler.setFormatter(console_formatter)
    logger.addHandler(console_handler)

    # File handler with rotation
    if config.enable_file_logging:
        if log_file is None:
            # Default log file based on module name
            log_file = f"{name.replace('.', '_')}.log"

        log_path = config.log_dir / log_file

        # Create rotating file handler
        file_handler = logging.handlers.TimedRotatingFileHandler(
            filename=log_path,
            when=config.log_rotation,
            interval=1,
            backupCount=config.log_retention_days,
            encoding="utf-8",
        )

        # Add timestamp to rotated files
        file_handler.suffix = "%Y-%m-%d"

        # File formatter (no colors)
        file_formatter = logging.Formatter(config.log_format)
        file_handler.setFormatter(file_formatter)
        logger.addHandler(file_handler)

    # Add context filter if provided
    if add_context:
        context_filter = ContextFilter(add_context)
        for handler in logger.handlers:
            handler.addFilter(context_filter)

    # Add environment info to first log
    if not hasattr(logger, "_initialized"):
        logger.info(
            f"Logger initialized for {name} in {settings.environment} environment"
        )
        logger._initialized = True

    return logger


@lru_cache(maxsize=None)
def get_logger(name: str) -> logging.Logger:
    """
    Get or create a cached logger instance.

    Args:
        name: Logger name

    Returns:
        Logger instance
    """
    return setup_logger(name)


def log_execution_time(func):
    """
    Decorator to log function execution time.

    Usage:
        @log_execution_time
        def my_function():
            pass
    """
    import time
    from functools import wraps

    @wraps(func)
    def wrapper(*args, **kwargs):
        logger = get_logger(func.__module__)
        start_time = time.time()

        try:
            result = func(*args, **kwargs)
            elapsed_time = time.time() - start_time
            logger.debug(f"{func.__name__} completed in {elapsed_time:.3f} seconds")
            return result
        except Exception as e:
            elapsed_time = time.time() - start_time
            logger.error(
                f"{func.__name__} failed after {elapsed_time:.3f} seconds: {str(e)}"
            )
            raise

    return wrapper


def log_api_call(service: str):
    """
    Decorator to log API calls with service name.

    Args:
        service: Name of the API service (e.g., 'SEC', 'Alpaca')

    Usage:
        @log_api_call('SEC')
        def fetch_company_data():
            pass
    """

    def decorator(func):
        from functools import wraps

        @wraps(func)
        def wrapper(*args, **kwargs):
            logger = get_logger(func.__module__)
            logger.info(f"Making {service} API call: {func.__name__}")

            try:
                result = func(*args, **kwargs)
                logger.debug(f"{service} API call successful: {func.__name__}")
                return result
            except Exception as e:
                logger.error(f"{service} API call failed: {func.__name__} - {str(e)}")
                raise

        return wrapper

    return decorator


class LogContext:
    """Context manager for temporarily adding context to logs."""

    def __init__(self, logger: logging.Logger, **context):
        self.logger = logger
        self.context = context
        self.filter = ContextFilter(context)

    def __enter__(self):
        """Add context filter to all handlers."""
        for handler in self.logger.handlers:
            handler.addFilter(self.filter)
        return self

    def __exit__(self, exc_type, exc_val, _exc_tb):
        """Remove context filter from all handlers."""
        for handler in self.logger.handlers:
            handler.removeFilter(self.filter)


# Convenience function for module-level logger setup
def configure_root_logger():
    """Configure the root logger with our settings."""
    config = get_logging_config()

    logging.basicConfig(
        level=config.log_level,
        format=config.log_format,
        handlers=[],  # We'll add our own handlers
    )

    # Set up root logger with our configuration
    root_logger = logging.getLogger()
    root_logger.handlers = []  # Clear any existing handlers

    # Add our configured handlers
    setup_logger("", log_file="application.log", propagate=False)


# Initialize root logger on import
configure_root_logger()
