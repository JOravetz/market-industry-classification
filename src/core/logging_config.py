"""
Professional Logging Configuration Module for JJO Industry Classification

This module provides centralized logging configuration with:
- Multiple log levels and handlers
- File and console logging with rotation
- Structured logging format
- Environment-based configuration
- Logger factory functions
- Production-ready error handling

Author: JJO Industry Classification Team
"""

import json
import logging
import logging.handlers
import os
import sys
import traceback
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional, Union


class StructuredFormatter(logging.Formatter):
    """
    Custom formatter that provides structured logging with consistent format
    across all log messages. Supports both JSON and text formats.
    """

    def __init__(self, format_type: str = "text", include_traceback: bool = True):
        """
        Initialize the structured formatter.

        Args:
            format_type: Either 'text' or 'json' for output format
            include_traceback: Whether to include traceback in error logs
        """
        self.format_type = format_type.lower()
        self.include_traceback = include_traceback

        if self.format_type == "json":
            super().__init__()
        else:
            # Text format with detailed information
            format_string = (
                "%(asctime)s | %(levelname)-8s | %(name)s:%(lineno)d | "
                "%(funcName)s() | %(message)s"
            )
            super().__init__(format_string, datefmt="%Y-%m-%d %H:%M:%S")

    def format(self, record: logging.LogRecord) -> str:
        """
        Format the log record according to the specified format type.

        Args:
            record: The log record to format

        Returns:
            Formatted log message string
        """
        try:
            if self.format_type == "json":
                return self._format_json(record)
            else:
                return self._format_text(record)
        except Exception as e:
            # Fallback to basic formatting if custom formatting fails
            return f"LOGGING_ERROR: {str(e)} | Original: {record.getMessage()}"

    def _format_json(self, record: logging.LogRecord) -> str:
        """Format log record as JSON."""
        log_data = {
            "timestamp": datetime.fromtimestamp(record.created).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno,
            "message": record.getMessage(),
            "thread": record.thread,
            "thread_name": record.threadName,
            "process": record.process,
        }

        # Add exception info if present
        if record.exc_info and self.include_traceback:
            log_data["exception"] = {
                "type": record.exc_info[0].__name__ if record.exc_info[0] else None,
                "message": str(record.exc_info[1]) if record.exc_info[1] else None,
                "traceback": traceback.format_exception(*record.exc_info),
            }

        # Add extra fields if present
        if hasattr(record, "__dict__"):
            extra_fields = {
                k: v
                for k, v in record.__dict__.items()
                if k
                not in {
                    "name",
                    "msg",
                    "args",
                    "levelname",
                    "levelno",
                    "pathname",
                    "filename",
                    "module",
                    "lineno",
                    "funcName",
                    "created",
                    "msecs",
                    "relativeCreated",
                    "thread",
                    "threadName",
                    "processName",
                    "process",
                    "message",
                    "exc_info",
                    "exc_text",
                    "stack_info",
                }
            }
            if extra_fields:
                log_data["extra"] = extra_fields

        return json.dumps(log_data, default=str)

    def _format_text(self, record: logging.LogRecord) -> str:
        """Format log record as structured text."""
        formatted = super().format(record)

        # Add exception traceback if present
        if record.exc_info and self.include_traceback:
            formatted += "\n" + "".join(traceback.format_exception(*record.exc_info))

        return formatted


class LoggingConfig:
    """
    Centralized logging configuration manager for the JJO Industry Classification project.

    This class handles all aspects of logging configuration including:
    - Setting up handlers for different log levels
    - Configuring file rotation
    - Environment-based configuration
    - Logger factory methods
    """

    # Default configuration settings
    DEFAULT_LOG_LEVEL = logging.INFO
    DEFAULT_LOG_DIR = "logs"
    DEFAULT_MAX_BYTES = 10 * 1024 * 1024  # 10MB
    DEFAULT_BACKUP_COUNT = 5
    DEFAULT_FORMAT_TYPE = "text"

    # Log level mappings
    LOG_LEVELS = {
        "DEBUG": logging.DEBUG,
        "INFO": logging.INFO,
        "WARNING": logging.WARNING,
        "ERROR": logging.ERROR,
        "CRITICAL": logging.CRITICAL,
    }

    def __init__(
        self,
        log_dir: Optional[str] = None,
        log_level: Optional[Union[str, int]] = None,
        format_type: str = "text",
        enable_console: bool = True,
        enable_file_logging: bool = True,
        max_bytes: int = DEFAULT_MAX_BYTES,
        backup_count: int = DEFAULT_BACKUP_COUNT,
    ):
        """
        Initialize the logging configuration.

        Args:
            log_dir: Directory for log files (default: 'logs')
            log_level: Logging level (default: INFO)
            format_type: Format type 'text' or 'json' (default: 'text')
            enable_console: Enable console logging (default: True)
            enable_file_logging: Enable file logging (default: True)
            max_bytes: Maximum bytes per log file (default: 10MB)
            backup_count: Number of backup files to keep (default: 5)
        """
        self.log_dir = Path(log_dir or self.DEFAULT_LOG_DIR)
        self.log_level = self._parse_log_level(log_level or self.DEFAULT_LOG_LEVEL)
        self.format_type = format_type
        self.enable_console = enable_console
        self.enable_file_logging = enable_file_logging
        self.max_bytes = max_bytes
        self.backup_count = backup_count

        # Track configured loggers to avoid duplicate handlers
        self._configured_loggers = set()

        # Initialize logging configuration
        self._setup_logging_environment()

    def _parse_log_level(self, level: Union[str, int]) -> int:
        """
        Parse log level from string or integer.

        Args:
            level: Log level as string or integer

        Returns:
            Log level as integer

        Raises:
            ValueError: If log level is invalid
        """
        if isinstance(level, int):
            return level

        if isinstance(level, str):
            level_upper = level.upper()
            if level_upper in self.LOG_LEVELS:
                return self.LOG_LEVELS[level_upper]

        raise ValueError(
            f"Invalid log level: {level}. "
            f"Valid levels: {list(self.LOG_LEVELS.keys())}"
        )

    def _setup_logging_environment(self):
        """Set up the logging environment and create necessary directories."""
        try:
            # Create log directory if it doesn't exist
            if self.enable_file_logging:
                self.log_dir.mkdir(parents=True, exist_ok=True)

            # Set root logger level
            logging.getLogger().setLevel(self.log_level)

            # Remove default handlers to avoid duplicate logs
            root_logger = logging.getLogger()
            for handler in root_logger.handlers[:]:
                root_logger.removeHandler(handler)

        except Exception as e:
            # If setup fails, fall back to basic configuration
            logging.basicConfig(
                level=self.log_level,
                format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
            )
            logging.error(f"Failed to setup logging environment: {e}")

    def _create_formatter(
        self, format_type: Optional[str] = None
    ) -> StructuredFormatter:
        """
        Create a formatter instance.

        Args:
            format_type: Override format type for this formatter

        Returns:
            Configured formatter instance
        """
        fmt_type = format_type or self.format_type
        return StructuredFormatter(format_type=fmt_type, include_traceback=True)

    def _create_console_handler(self) -> logging.StreamHandler:
        """
        Create and configure console handler.

        Returns:
            Configured console handler
        """
        handler = logging.StreamHandler(sys.stdout)
        handler.setLevel(self.log_level)
        handler.setFormatter(
            self._create_formatter("text")
        )  # Always use text for console
        return handler

    def _create_file_handler(
        self, filename: str, level: int = None, format_type: Optional[str] = None
    ) -> logging.handlers.RotatingFileHandler:
        """
        Create and configure rotating file handler.

        Args:
            filename: Name of the log file
            level: Log level for this handler
            format_type: Format type for this handler

        Returns:
            Configured rotating file handler
        """
        file_path = self.log_dir / filename
        handler = logging.handlers.RotatingFileHandler(
            file_path,
            maxBytes=self.max_bytes,
            backupCount=self.backup_count,
            encoding="utf-8",
        )
        handler.setLevel(level or self.log_level)
        handler.setFormatter(self._create_formatter(format_type))
        return handler

    def _create_error_file_handler(self) -> logging.handlers.RotatingFileHandler:
        """
        Create dedicated error file handler for ERROR and CRITICAL logs.

        Returns:
            Configured error file handler
        """
        return self._create_file_handler(
            filename="errors.log", level=logging.ERROR, format_type=self.format_type
        )

    def _should_add_console_handler(self, add_console_handler: Optional[bool]) -> bool:
        """Determine if console handler should be added.

        Args:
            add_console_handler: Override setting or None

        Returns:
            True if console handler should be added
        """
        return (
            add_console_handler
            if add_console_handler is not None
            else self.enable_console
        )

    def _should_add_file_handler(self, add_file_handler: Optional[bool]) -> bool:
        """Determine if file handler should be added.

        Args:
            add_file_handler: Override setting or None

        Returns:
            True if file handler should be added
        """
        return (
            add_file_handler
            if add_file_handler is not None
            else self.enable_file_logging
        )

    def _add_console_handler_to_logger(self, logger: logging.Logger):
        """Add console handler to logger.

        Args:
            logger: Logger to add handler to
        """
        console_handler = self._create_console_handler()
        logger.addHandler(console_handler)

    def _add_file_handlers_to_logger(
        self, logger: logging.Logger, log_file: Optional[str], name: str
    ):
        """Add file handlers to logger.

        Args:
            logger: Logger to add handlers to
            log_file: Custom log file name or None
            name: Logger name for default file naming
        """
        # Main log file
        main_file = log_file or f"{name.replace('.', '_')}.log"
        file_handler = self._create_file_handler(main_file)
        logger.addHandler(file_handler)

        # Error log file
        error_handler = self._create_error_file_handler()
        logger.addHandler(error_handler)

    def _add_extra_handlers_to_logger(
        self, logger: logging.Logger, extra_handlers: Optional[list]
    ):
        """Add extra handlers to logger.

        Args:
            logger: Logger to add handlers to
            extra_handlers: List of handlers to add or None
        """
        if extra_handlers:
            for handler in extra_handlers:
                logger.addHandler(handler)

    def configure_logger(
        self,
        name: str,
        log_file: Optional[str] = None,
        level: Optional[Union[str, int]] = None,
        add_console_handler: Optional[bool] = None,
        add_file_handler: Optional[bool] = None,
        extra_handlers: Optional[list] = None,
    ) -> logging.Logger:
        """
        Configure a logger with specified settings.

        Args:
            name: Logger name
            log_file: Specific log file for this logger
            level: Log level override for this logger
            add_console_handler: Override console handler setting
            add_file_handler: Override file handler setting
            extra_handlers: Additional handlers to add

        Returns:
            Configured logger instance
        """
        logger = logging.getLogger(name)

        # Avoid reconfiguring the same logger
        if name in self._configured_loggers:
            return logger

        # Clear existing handlers to avoid duplicates
        logger.handlers.clear()
        logger.propagate = False

        # Set logger level
        logger_level = self._parse_log_level(level) if level else self.log_level
        logger.setLevel(logger_level)

        try:
            # Add console handler if requested
            if self._should_add_console_handler(add_console_handler):
                self._add_console_handler_to_logger(logger)

            # Add file handlers if requested
            if self._should_add_file_handler(add_file_handler):
                self._add_file_handlers_to_logger(logger, log_file, name)

            # Add extra handlers
            self._add_extra_handlers_to_logger(logger, extra_handlers)

            self._configured_loggers.add(name)

        except Exception as e:
            # Fallback to basic logger if configuration fails
            logging.basicConfig(level=logger_level)
            logger.error(f"Failed to configure logger {name}: {e}")

        return logger

    def get_logger(self, name: str) -> logging.Logger:
        """
        Get or create a logger with default configuration.

        Args:
            name: Logger name (typically __name__)

        Returns:
            Configured logger instance
        """
        return self.configure_logger(name)

    def create_module_logger(self, module_name: str) -> logging.Logger:
        """
        Create a logger specifically for a module with appropriate file naming.

        Args:
            module_name: Name of the module

        Returns:
            Configured logger for the module
        """
        # Create a clean filename from module name
        clean_name = module_name.replace("src.", "").replace(".", "_")
        log_file = f"{clean_name}.log"

        return self.configure_logger(name=module_name, log_file=log_file)

    def create_component_logger(
        self, component: str, subcomponent: Optional[str] = None
    ) -> logging.Logger:
        """
        Create a logger for a specific component or subcomponent.

        Args:
            component: Main component name (e.g., 'scrapers', 'processors')
            subcomponent: Subcomponent name (e.g., 'sec_api', 'sic_downloader')

        Returns:
            Configured logger for the component
        """
        if subcomponent:
            logger_name = f"{component}.{subcomponent}"
            log_file = f"{component}_{subcomponent}.log"
        else:
            logger_name = component
            log_file = f"{component}.log"

        return self.configure_logger(name=logger_name, log_file=log_file)

    def setup_application_logging(self) -> Dict[str, logging.Logger]:
        """
        Set up logging for the entire application with component-specific loggers.

        Returns:
            Dictionary of configured loggers by component
        """
        loggers = {}

        # Main application components
        components = ["scrapers", "processors", "database", "api", "utils", "core"]

        for component in components:
            loggers[component] = self.create_component_logger(component)

        # Root application logger
        loggers["app"] = self.configure_logger("jjo_industry_classification")

        return loggers

    def add_file_handler_to_existing_logger(
        self, logger_name: str, filename: str, level: Optional[Union[str, int]] = None
    ):
        """
        Add a file handler to an existing logger.

        Args:
            logger_name: Name of the existing logger
            filename: Log file name
            level: Log level for the handler
        """
        logger = logging.getLogger(logger_name)
        handler_level = self._parse_log_level(level) if level else self.log_level

        file_handler = self._create_file_handler(filename, level=handler_level)
        logger.addHandler(file_handler)

    def set_log_level(self, level: Union[str, int], logger_name: Optional[str] = None):
        """
        Change log level for a specific logger or all loggers.

        Args:
            level: New log level
            logger_name: Specific logger name, or None for root logger
        """
        new_level = self._parse_log_level(level)

        if logger_name:
            logger = logging.getLogger(logger_name)
            logger.setLevel(new_level)
        else:
            logging.getLogger().setLevel(new_level)
            self.log_level = new_level

    def get_log_stats(self) -> Dict[str, Any]:
        """
        Get statistics about current logging configuration.

        Returns:
            Dictionary with logging statistics
        """
        stats = {
            "log_level": logging.getLevelName(self.log_level),
            "log_directory": str(self.log_dir),
            "configured_loggers": len(self._configured_loggers),
            "logger_names": list(self._configured_loggers),
            "format_type": self.format_type,
            "console_enabled": self.enable_console,
            "file_logging_enabled": self.enable_file_logging,
            "max_file_size_mb": self.max_bytes / (1024 * 1024),
            "backup_count": self.backup_count,
        }

        # Get log file information if file logging is enabled
        if self.enable_file_logging and self.log_dir.exists():
            log_files = list(self.log_dir.glob("*.log*"))
            stats["log_files"] = [str(f.name) for f in log_files]
            stats["total_log_files"] = len(log_files)

            # Calculate total log size
            total_size = sum(f.stat().st_size for f in log_files if f.is_file())
            stats["total_log_size_mb"] = total_size / (1024 * 1024)

        return stats


# Global logging configuration instance
_global_config: Optional[LoggingConfig] = None


def init_logging(
    log_dir: Optional[str] = None,
    log_level: Optional[Union[str, int]] = None,
    format_type: str = "text",
    enable_console: bool = True,
    enable_file_logging: bool = True,
    **kwargs,
) -> LoggingConfig:
    """
    Initialize global logging configuration.

    Args:
        log_dir: Directory for log files
        log_level: Logging level
        format_type: Format type 'text' or 'json'
        enable_console: Enable console logging
        enable_file_logging: Enable file logging
        **kwargs: Additional configuration options

    Returns:
        Global logging configuration instance
    """
    global _global_config

    # Check for environment variables
    env_log_level = os.getenv("LOG_LEVEL", log_level)
    env_log_dir = os.getenv("LOG_DIR", log_dir)
    env_format_type = os.getenv("LOG_FORMAT", format_type)

    _global_config = LoggingConfig(
        log_dir=env_log_dir,
        log_level=env_log_level,
        format_type=env_format_type,
        enable_console=enable_console,
        enable_file_logging=enable_file_logging,
        **kwargs,
    )

    return _global_config


def get_logger(name: str) -> logging.Logger:
    """
    Get a logger using the global configuration.

    Args:
        name: Logger name (typically __name__)

    Returns:
        Configured logger instance

    Raises:
        RuntimeError: If logging hasn't been initialized
    """
    global _global_config

    if _global_config is None:
        # Initialize with default settings if not already done
        _global_config = init_logging()

    return _global_config.get_logger(name)


def get_component_logger(
    component: str, subcomponent: Optional[str] = None
) -> logging.Logger:
    """
    Get a component-specific logger using the global configuration.

    Args:
        component: Main component name
        subcomponent: Optional subcomponent name

    Returns:
        Configured component logger

    Raises:
        RuntimeError: If logging hasn't been initialized
    """
    global _global_config

    if _global_config is None:
        _global_config = init_logging()

    return _global_config.create_component_logger(component, subcomponent)


def setup_application_logging(**kwargs) -> Dict[str, logging.Logger]:
    """
    Set up logging for the entire application.

    Args:
        **kwargs: Configuration options for logging initialization

    Returns:
        Dictionary of configured loggers by component
    """
    global _global_config

    if _global_config is None:
        _global_config = init_logging(**kwargs)

    return _global_config.setup_application_logging()


# Convenience functions for common use cases
def get_scraper_logger(scraper_name: str) -> logging.Logger:
    """Get a logger for a scraper component."""
    return get_component_logger("scrapers", scraper_name)


def get_processor_logger(processor_name: str) -> logging.Logger:
    """Get a logger for a processor component."""
    return get_component_logger("processors", processor_name)


def get_database_logger(db_component: str = None) -> logging.Logger:
    """Get a logger for database operations."""
    return get_component_logger("database", db_component)


def get_api_logger(api_component: str = None) -> logging.Logger:
    """Get a logger for API operations."""
    return get_component_logger("api", api_component)


def get_utils_logger(util_name: str = None) -> logging.Logger:
    """Get a logger for utility functions."""
    return get_component_logger("utils", util_name)


# Example usage and testing functions
def test_logging_configuration():
    """Test the logging configuration with sample messages."""
    # Initialize logging
    config = init_logging(log_level="DEBUG", format_type="text")

    # Test different loggers
    app_logger = get_logger("test_app")
    scraper_logger = get_scraper_logger("test_scraper")
    processor_logger = get_processor_logger("test_processor")

    # Test different log levels
    app_logger.debug("Debug message from app logger")
    app_logger.info("Info message from app logger")
    app_logger.warning("Warning message from app logger")
    app_logger.error("Error message from app logger")

    scraper_logger.info("Scraper operation completed")
    processor_logger.info("Processing data batch")

    # Test exception logging
    try:
        raise ValueError("Test exception for logging")
    except Exception:
        app_logger.exception("Test exception caught")

    # Print configuration stats
    stats = config.get_log_stats()
    print(f"Logging configuration stats: {stats}")


if __name__ == "__main__":
    # Run test if module is executed directly
    test_logging_configuration()
