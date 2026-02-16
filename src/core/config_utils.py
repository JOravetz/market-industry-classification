"""
Configuration Utilities for JJO Industry Classification

This module provides utility functions for configuration management,
including environment variable handling, configuration validation,
and helper functions for common configuration tasks.

Usage:
    from src.core.config_utils import (
        load_config_for_environment,
        validate_api_keys,
        setup_logging_from_config,
        create_database_url
    )
"""

import logging
import os
import shutil
import tempfile
from pathlib import Path
from typing import Any, Dict, Optional, Union
from urllib.parse import urlparse

from .config import ApplicationConfig, ConfigManager
from .config_schema import ConfigSchema

logger = logging.getLogger(__name__)


def load_config_for_environment(
    environment: str, config_dir: Optional[Union[str, Path]] = None
) -> ApplicationConfig:
    """
    Load configuration for a specific environment.

    Args:
        environment: Environment name (development, testing, staging, production)
        config_dir: Directory containing environment-specific config files

    Returns:
        ApplicationConfig: Loaded configuration
    """
    if config_dir is None:
        config_dir = Path(__file__).parent.parent.parent / "config"
    else:
        config_dir = Path(config_dir)

    # Try to find environment-specific config file
    for extension in [".yaml", ".yml", ".json"]:
        config_file = config_dir / f"{environment}{extension}"
        if config_file.exists():
            logger.info(f"Loading configuration from {config_file}")
            return ConfigManager(
                config_file=config_file, environment=environment
            ).get_config()

    # Fallback to default configuration
    logger.warning(
        f"No configuration file found for environment '{environment}', using defaults"
    )
    return ConfigManager(environment=environment).get_config()


def validate_api_keys(config: ApplicationConfig) -> Dict[str, bool]:
    """
    Validate API keys and external service configurations.

    Args:
        config: Application configuration

    Returns:
        Dict[str, bool]: Validation results for each service
    """
    validation_results = {}

    # Validate SEC API key
    if config.api.sec_api_key:
        # Basic validation - should be a non-empty string
        validation_results["sec_api_key"] = (
            isinstance(config.api.sec_api_key, str)
            and len(config.api.sec_api_key.strip()) > 0
        )
    else:
        validation_results["sec_api_key"] = False
        logger.warning("SEC API key not configured")

    # Validate API URLs
    for service, url in [
        ("sec_api", config.api.sec_base_url),
        ("osha_api", config.api.osha_base_url),
    ]:
        try:
            parsed = urlparse(str(url))
            validation_results[f"{service}_url"] = bool(parsed.scheme and parsed.netloc)
        except Exception:
            validation_results[f"{service}_url"] = False

    return validation_results


def setup_logging_from_config(config: ApplicationConfig) -> None:
    """
    Setup logging configuration based on application config.

    Args:
        config: Application configuration
    """
    import logging.handlers

    # Create logger
    root_logger = logging.getLogger()
    root_logger.setLevel(getattr(logging, config.logging.level))

    # Clear existing handlers
    root_logger.handlers.clear()

    # Create formatter
    formatter = logging.Formatter(
        fmt=config.logging.format, datefmt=config.logging.date_format
    )

    # Console handler
    if config.logging.console_output:
        console_handler = logging.StreamHandler()
        console_handler.setFormatter(formatter)
        root_logger.addHandler(console_handler)

    # File handler
    if config.logging.file_path:
        log_path = Path(config.logging.file_path)
        log_path.parent.mkdir(parents=True, exist_ok=True)

        # Rotating file handler
        file_handler = logging.handlers.RotatingFileHandler(
            filename=log_path,
            maxBytes=config.logging.max_file_size_mb * 1024 * 1024,
            backupCount=config.logging.backup_count,
            encoding="utf-8",
        )
        file_handler.setFormatter(formatter)
        root_logger.addHandler(file_handler)

    logger.info(f"Logging configured for {config.environment} environment")


def _create_sqlite_url(database: str) -> str:
    """Create SQLite database URL.

    Args:
        database: Database name or path

    Returns:
        SQLite database URL
    """
    if database == ":memory:":
        return "sqlite:///:memory:"

    db_path = Path(database)
    if not db_path.is_absolute():
        # Make relative to project root
        project_root = Path(__file__).parent.parent.parent
        db_path = project_root / db_path

    return f"sqlite:///{db_path}"


def _create_auth_string(username: Optional[str], password: Optional[str]) -> str:
    """Create authentication string for database URL.

    Args:
        username: Database username
        password: Database password

    Returns:
        Authentication string (empty if no username)
    """
    if not username:
        return ""

    auth = username
    if password:
        auth += f":{password}"
    return f"{auth}@"


def _create_postgresql_url(
    host: str,
    port: Optional[int],
    database: str,
    username: Optional[str],
    password: Optional[str],
) -> str:
    """Create PostgreSQL database URL.

    Args:
        host: Database host
        port: Database port
        database: Database name
        username: Database username
        password: Database password

    Returns:
        PostgreSQL database URL
    """
    port = port or 5432
    auth = _create_auth_string(username, password)
    return f"postgresql://{auth}{host}:{port}/{database}"


def _create_mysql_url(
    host: str,
    port: Optional[int],
    database: str,
    username: Optional[str],
    password: Optional[str],
) -> str:
    """Create MySQL database URL.

    Args:
        host: Database host
        port: Database port
        database: Database name
        username: Database username
        password: Database password

    Returns:
        MySQL database URL
    """
    port = port or 3306
    auth = _create_auth_string(username, password)
    return f"mysql://{auth}{host}:{port}/{database}"


def _add_url_parameters(url: str, **kwargs) -> str:
    """Add query parameters to URL.

    Args:
        url: Base URL
        **kwargs: Parameters to add

    Returns:
        URL with parameters
    """
    if kwargs:
        params = "&".join(f"{k}={v}" for k, v in kwargs.items())
        url += f"?{params}"
    return url


def create_database_url(
    db_type: str,
    host: str = "localhost",
    port: Optional[int] = None,
    database: str = "jjo_industry_classification",
    username: Optional[str] = None,
    password: Optional[str] = None,
    **kwargs,
) -> str:
    """
    Create a database URL from components.

    Args:
        db_type: Database type (sqlite, postgresql, mysql)
        host: Database host
        port: Database port
        database: Database name
        username: Database username
        password: Database password
        **kwargs: Additional connection parameters

    Returns:
        str: Database URL
    """
    db_type_lower = db_type.lower()

    if db_type_lower == "sqlite":
        return _create_sqlite_url(database)
    elif db_type_lower == "postgresql":
        url = _create_postgresql_url(host, port, database, username, password)
    elif db_type_lower == "mysql":
        url = _create_mysql_url(host, port, database, username, password)
    else:
        raise ValueError(f"Unsupported database type: {db_type}")

    # Add additional parameters
    return _add_url_parameters(url, **kwargs)


def get_environment_from_various_sources() -> str:
    """
    Determine the current environment from various sources.

    Returns:
        str: Environment name
    """
    # Check environment variables in order of preference
    env_vars = [
        "JJO_ENVIRONMENT",
        "ENVIRONMENT",
        "ENV",
        "FLASK_ENV",
        "DJANGO_SETTINGS_MODULE",
    ]

    for env_var in env_vars:
        value = os.getenv(env_var)
        if value:
            # Map common values
            value = value.lower()
            if value in ["dev", "devel"]:
                return "development"
            elif value in ["test", "tests"]:
                return "testing"
            elif value in ["stage"]:
                return "staging"
            elif value in ["prod"]:
                return "production"
            elif value in ["development", "testing", "staging", "production"]:
                return value

    # Default to development
    return "development"


def create_temp_config(config_dict: Dict[str, Any], format: str = "yaml") -> Path:
    """
    Create a temporary configuration file for testing.

    Args:
        config_dict: Configuration dictionary
        format: File format ('yaml' or 'json')

    Returns:
        Path: Path to temporary configuration file
    """
    import json

    import yaml

    suffix = f".{format}"
    temp_file = tempfile.NamedTemporaryFile(
        mode="w", suffix=suffix, delete=False, encoding="utf-8"
    )

    try:
        if format == "yaml":
            yaml.dump(config_dict, temp_file, default_flow_style=False, indent=2)
        elif format == "json":
            json.dump(config_dict, temp_file, indent=2)
        else:
            raise ValueError(f"Unsupported format: {format}")

        temp_file.flush()
        return Path(temp_file.name)

    finally:
        temp_file.close()


def backup_config_file(
    config_file: Union[str, Path], backup_dir: Optional[Union[str, Path]] = None
) -> Path:
    """
    Create a backup copy of a configuration file.

    Args:
        config_file: Path to configuration file
        backup_dir: Directory to store backup (defaults to same directory)

    Returns:
        Path: Path to backup file
    """
    config_path = Path(config_file)

    if backup_dir:
        backup_dir = Path(backup_dir)
        backup_dir.mkdir(parents=True, exist_ok=True)
        backup_path = backup_dir / f"{config_path.stem}.backup{config_path.suffix}"
    else:
        backup_path = config_path.with_suffix(f".backup{config_path.suffix}")

    shutil.copy2(config_path, backup_path)
    logger.info(f"Configuration backed up to {backup_path}")

    return backup_path


def merge_configs(
    base_config: Dict[str, Any], override_config: Dict[str, Any]
) -> Dict[str, Any]:
    """
    Merge two configuration dictionaries recursively.

    Args:
        base_config: Base configuration dictionary
        override_config: Override configuration dictionary

    Returns:
        Dict[str, Any]: Merged configuration
    """
    result = base_config.copy()

    for key, value in override_config.items():
        if key in result and isinstance(result[key], dict) and isinstance(value, dict):
            result[key] = merge_configs(result[key], value)
        else:
            result[key] = value

    return result


def validate_config_file(config_file: Union[str, Path]) -> bool:
    """
    Validate a configuration file against the schema.

    Args:
        config_file: Path to configuration file

    Returns:
        bool: True if valid, False otherwise
    """
    try:
        ConfigSchema.from_file(config_file)
        logger.info(f"Configuration file {config_file} is valid")
        return True
    except Exception as e:
        logger.error(f"Configuration file {config_file} is invalid: {e}")
        return False


def get_config_summary(config: ApplicationConfig) -> Dict[str, Any]:
    """
    Get a summary of the current configuration for logging/debugging.

    Args:
        config: Application configuration

    Returns:
        Dict[str, Any]: Configuration summary
    """
    return {
        "environment": config.environment,
        "debug": config.debug,
        "testing": config.testing,
        "database_type": (
            config.database.url.split("://")[0]
            if "://" in config.database.url
            else "unknown"
        ),
        "has_sec_api_key": bool(config.api.sec_api_key),
        "log_level": config.logging.level,
        "cache_enabled": config.processing.enable_caching,
        "selenium_headless": config.scraping.selenium_headless,
        "max_workers": config.processing.max_workers,
    }


# Environment-specific configuration helpers
def is_development() -> bool:
    """Check if running in development environment."""
    env = get_environment_from_various_sources()
    return env == "development"


def is_testing() -> bool:
    """Check if running in testing environment."""
    env = get_environment_from_various_sources()
    return env == "testing"


def is_production() -> bool:
    """Check if running in production environment."""
    env = get_environment_from_various_sources()
    return env == "production"


def require_api_key(config: ApplicationConfig, service: str = "sec") -> str:
    """
    Require an API key to be configured, raising an error if missing.

    Args:
        config: Application configuration
        service: Service name (currently only 'sec' supported)

    Returns:
        str: API key

    Raises:
        ValueError: If API key is not configured
    """
    if service == "sec":
        if not config.api.sec_api_key:
            raise ValueError(
                "SEC API key is required but not configured. "
                "Set the JJO_SEC_API_KEY environment variable or configure it in your config file."
            )
        return config.api.sec_api_key
    else:
        raise ValueError(f"Unknown service: {service}")


if __name__ == "__main__":
    # Example usage
    print("Configuration utilities example:")

    # Load development configuration
    dev_config = load_config_for_environment("development")
    print(f"Loaded development config: {get_config_summary(dev_config)}")

    # Validate API keys
    api_validation = validate_api_keys(dev_config)
    print(f"API validation results: {api_validation}")

    # Create database URL
    db_url = create_database_url(
        "postgresql", "localhost", 5432, "mydb", "user", "pass"
    )
    print(f"Created database URL: {db_url}")
