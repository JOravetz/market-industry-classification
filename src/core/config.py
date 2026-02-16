"""
Professional Configuration Management System for JJO Industry Classification

This module provides a comprehensive configuration management system with:
- Environment variable handling
- Configuration file support (YAML/JSON)
- Default values and validation
- Type checking
- Configuration schema
- Environment-specific configs (dev/prod/test)
- API key management
- Database configuration

Usage:
    from src.core.config import config, ConfigManager

    # Access configuration values
    database_url = config.database.url
    api_key = config.api.sec_api_key

    # Load custom configuration
    custom_config = ConfigManager(config_file="custom_config.yaml")
"""

import json
import logging
import os
import tempfile
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional, Union
from urllib.parse import urlparse

import yaml

# Configure logging
logger = logging.getLogger(__name__)


class Environment(Enum):
    """Supported environment types."""

    DEVELOPMENT = "development"
    TESTING = "testing"
    STAGING = "staging"
    PRODUCTION = "production"


class LogLevel(Enum):
    """Supported log levels."""

    DEBUG = "DEBUG"
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"


@dataclass
class DatabaseConfig:
    """Database configuration settings."""

    url: str = "sqlite:///data/cache/sic_database.db"
    pool_size: int = 10
    max_overflow: int = 20
    pool_timeout: int = 30
    pool_recycle: int = 3600
    echo: bool = False
    echo_pool: bool = False

    def __post_init__(self):
        """Validate database configuration."""
        if not self.url:
            raise ValueError("Database URL cannot be empty")

        # Ensure SQLite path exists for relative paths
        if self.url.startswith("sqlite:///") and not self.url.startswith("sqlite:////"):
            db_path = Path(self.url.replace("sqlite:///", ""))
            if not db_path.is_absolute():
                # Make path relative to project root
                project_root = Path(__file__).parent.parent.parent
                full_path = project_root / db_path
                full_path.parent.mkdir(parents=True, exist_ok=True)
                self.url = f"sqlite:///{full_path}"


@dataclass
class APIConfig:
    """API configuration settings."""

    sec_api_key: Optional[str] = None
    sec_base_url: str = "https://data.sec.gov"
    sec_rate_limit: int = 10  # requests per second
    osha_base_url: str = "https://www.osha.gov"
    request_timeout: int = 30
    max_retries: int = 3
    retry_backoff_factor: float = 0.3
    user_agent: str = "JJO-Industry-Classification/1.0"

    def __post_init__(self):
        """Validate API configuration."""
        # Validate URLs
        for url_field in ["sec_base_url", "osha_base_url"]:
            url = getattr(self, url_field)
            parsed = urlparse(url)
            if not all([parsed.scheme, parsed.netloc]):
                raise ValueError(f"Invalid URL for {url_field}: {url}")


@dataclass
class ScrapingConfig:
    """Web scraping configuration settings."""

    selenium_timeout: int = 30
    selenium_implicit_wait: int = 10
    selenium_page_load_timeout: int = 30
    selenium_headless: bool = True
    selenium_window_size: tuple = (1920, 1080)
    requests_timeout: int = 30
    requests_max_retries: int = 3
    requests_backoff_factor: float = 0.3
    respect_robots_txt: bool = True
    concurrent_requests: int = 5
    delay_between_requests: float = 1.0


@dataclass
class ProcessingConfig:
    """Data processing configuration settings."""

    batch_size: int = 1000
    chunk_size: int = 10000
    max_workers: int = 4
    memory_limit_mb: int = 1024
    temp_dir: str = os.path.join(tempfile.gettempdir(), "jjo_industry_classification")
    enable_caching: bool = True
    cache_ttl_seconds: int = 3600

    def __post_init__(self):
        """Ensure temp directory exists."""
        Path(self.temp_dir).mkdir(parents=True, exist_ok=True)


@dataclass
class LoggingConfig:
    """Logging configuration settings."""

    level: str = LogLevel.INFO.value
    format: str = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    date_format: str = "%Y-%m-%d %H:%M:%S"
    file_path: Optional[str] = "logs/application.log"
    max_file_size_mb: int = 10
    backup_count: int = 5
    console_output: bool = True

    def __post_init__(self):
        """Validate logging configuration."""
        if self.level not in [level.value for level in LogLevel]:
            raise ValueError(f"Invalid log level: {self.level}")

        if self.file_path:
            log_dir = Path(self.file_path).parent
            log_dir.mkdir(parents=True, exist_ok=True)


@dataclass
class SecurityConfig:
    """Security configuration settings."""

    api_key_encryption: bool = False
    encryption_key: Optional[str] = None
    allowed_hosts: List[str] = field(default_factory=lambda: ["localhost", "127.0.0.1"])
    max_request_size_mb: int = 100
    rate_limit_per_minute: int = 60

    def __post_init__(self):
        """Validate security configuration."""
        if self.api_key_encryption and not self.encryption_key:
            logger.warning("API key encryption enabled but no encryption key provided")


@dataclass
class ApplicationConfig:
    """Main application configuration."""

    # Environment settings
    environment: str = Environment.DEVELOPMENT.value
    debug: bool = False
    testing: bool = False

    # Component configurations
    database: DatabaseConfig = field(default_factory=DatabaseConfig)
    api: APIConfig = field(default_factory=APIConfig)
    scraping: ScrapingConfig = field(default_factory=ScrapingConfig)
    processing: ProcessingConfig = field(default_factory=ProcessingConfig)
    logging: LoggingConfig = field(default_factory=LoggingConfig)
    security: SecurityConfig = field(default_factory=SecurityConfig)

    # Application-specific settings
    project_name: str = "JJO Industry Classification"
    version: str = "1.0.0"
    description: str = "Industry classification system using SIC codes"

    def __post_init__(self):
        """Validate and adjust configuration based on environment."""
        if self.environment not in [env.value for env in Environment]:
            raise ValueError(f"Invalid environment: {self.environment}")

        # Adjust settings based on environment
        if self.environment == Environment.PRODUCTION.value:
            self.debug = False
            self.database.echo = False
            self.logging.level = LogLevel.WARNING.value
            self.scraping.selenium_headless = True
        elif self.environment == Environment.DEVELOPMENT.value:
            self.debug = True
            self.database.echo = True
            self.logging.level = LogLevel.DEBUG.value
        elif self.environment == Environment.TESTING.value:
            self.testing = True
            self.debug = True
            self.database.url = "sqlite:///:memory:"
            self.logging.level = LogLevel.DEBUG.value


class ConfigManager:
    """
    Configuration manager for loading and managing application settings.

    Supports loading configuration from:
    1. Environment variables
    2. Configuration files (YAML/JSON)
    3. Default values

    Configuration precedence (highest to lowest):
    1. Environment variables
    2. Configuration file
    3. Default values
    """

    def __init__(
        self,
        config_file: Optional[Union[str, Path]] = None,
        environment: Optional[str] = None,
    ):
        """
        Initialize configuration manager.

        Args:
            config_file: Path to configuration file (YAML or JSON)
            environment: Override environment setting
        """
        self.config_file = Path(config_file) if config_file else None
        self.environment = environment or os.getenv(
            "JJO_ENVIRONMENT", Environment.DEVELOPMENT.value
        )
        self._config_data = {}
        self._load_configuration()

    def _load_configuration(self) -> None:
        """Load configuration from all sources."""
        # Start with default configuration
        self._config_data = self._get_default_config()

        # Override with configuration file if provided
        if self.config_file and self.config_file.exists():
            file_config = self._load_config_file()
            self._merge_config(self._config_data, file_config)

        # Override with environment variables
        env_config = self._load_environment_variables()
        self._merge_config(self._config_data, env_config)

        # Apply environment-specific overrides
        self._apply_environment_overrides()

    def _get_default_config(self) -> Dict[str, Any]:
        """Get default configuration values."""
        return {
            "environment": self.environment,
            "database": {
                "url": "sqlite:///data/cache/sic_database.db",
                "pool_size": 10,
                "max_overflow": 20,
                "echo": False,
            },
            "api": {
                "sec_base_url": "https://data.sec.gov",
                "sec_rate_limit": 10,
                "request_timeout": 30,
                "user_agent": "JJO-Industry-Classification/1.0",
            },
            "scraping": {
                "selenium_timeout": 30,
                "selenium_headless": True,
                "requests_timeout": 30,
                "concurrent_requests": 5,
            },
            "processing": {
                "batch_size": 1000,
                "max_workers": 4,
                "enable_caching": True,
            },
            "logging": {
                "level": "INFO",
                "file_path": "logs/application.log",
                "console_output": True,
            },
        }

    def _load_config_file(self) -> Dict[str, Any]:
        """Load configuration from file."""
        try:
            with open(self.config_file, "r", encoding="utf-8") as f:
                if self.config_file.suffix.lower() in [".yaml", ".yml"]:
                    return yaml.safe_load(f) or {}
                elif self.config_file.suffix.lower() == ".json":
                    return json.load(f)
                else:
                    logger.warning(
                        f"Unsupported config file format: {self.config_file.suffix}"
                    )
                    return {}
        except Exception as e:
            logger.error(f"Error loading config file {self.config_file}: {e}")
            return {}

    def _load_environment_variables(self) -> Dict[str, Any]:
        """Load configuration from environment variables."""
        env_config = {}

        # Database configuration
        if os.getenv("JJO_DATABASE_URL"):
            env_config.setdefault("database", {})["url"] = os.getenv("JJO_DATABASE_URL")

        # API configuration
        if os.getenv("JJO_SEC_API_KEY"):
            env_config.setdefault("api", {})["sec_api_key"] = os.getenv(
                "JJO_SEC_API_KEY"
            )

        # Logging configuration
        if os.getenv("JJO_LOG_LEVEL"):
            env_config.setdefault("logging", {})["level"] = os.getenv("JJO_LOG_LEVEL")

        # Processing configuration
        if os.getenv("JJO_BATCH_SIZE"):
            try:
                env_config.setdefault("processing", {})["batch_size"] = int(
                    os.getenv("JJO_BATCH_SIZE")
                )
            except ValueError:
                logger.warning(
                    f"Invalid JJO_BATCH_SIZE value: {os.getenv('JJO_BATCH_SIZE')}"
                )

        # Add more environment variable mappings as needed

        return env_config

    def _merge_config(self, base: Dict[str, Any], override: Dict[str, Any]) -> None:
        """Recursively merge configuration dictionaries."""
        for key, value in override.items():
            if key in base and isinstance(base[key], dict) and isinstance(value, dict):
                self._merge_config(base[key], value)
            else:
                base[key] = value

    def _apply_environment_overrides(self) -> None:
        """Apply environment-specific configuration overrides."""
        env = self._config_data.get("environment", Environment.DEVELOPMENT.value)

        if env == Environment.PRODUCTION.value:
            self._config_data["debug"] = False
            self._config_data.setdefault("database", {})["echo"] = False
            self._config_data.setdefault("logging", {})["level"] = "WARNING"
        elif env == Environment.TESTING.value:
            self._config_data["testing"] = True
            self._config_data["debug"] = True
            self._config_data.setdefault("database", {})["url"] = "sqlite:///:memory:"

    def get_config(self) -> ApplicationConfig:
        """Get the application configuration object."""
        return ApplicationConfig(
            environment=self._config_data.get(
                "environment", Environment.DEVELOPMENT.value
            ),
            debug=self._config_data.get("debug", False),
            testing=self._config_data.get("testing", False),
            database=DatabaseConfig(**self._config_data.get("database", {})),
            api=APIConfig(**self._config_data.get("api", {})),
            scraping=ScrapingConfig(**self._config_data.get("scraping", {})),
            processing=ProcessingConfig(**self._config_data.get("processing", {})),
            logging=LoggingConfig(**self._config_data.get("logging", {})),
            security=SecurityConfig(**self._config_data.get("security", {})),
        )

    def save_config(self, file_path: Union[str, Path], format: str = "yaml") -> None:
        """
        Save current configuration to file.

        Args:
            file_path: Path to save configuration file
            format: File format ('yaml' or 'json')
        """
        file_path = Path(file_path)
        file_path.parent.mkdir(parents=True, exist_ok=True)

        try:
            with open(file_path, "w", encoding="utf-8") as f:
                if format.lower() == "yaml":
                    yaml.dump(self._config_data, f, default_flow_style=False, indent=2)
                elif format.lower() == "json":
                    json.dump(self._config_data, f, indent=2)
                else:
                    raise ValueError(f"Unsupported format: {format}")

            logger.info(f"Configuration saved to {file_path}")
        except Exception as e:
            logger.error(f"Error saving configuration to {file_path}: {e}")
            raise


# Global configuration instance
_config_manager = None
config = None


def initialize_config(
    config_file: Optional[Union[str, Path]] = None, environment: Optional[str] = None
) -> ApplicationConfig:
    """
    Initialize global configuration.

    Args:
        config_file: Path to configuration file
        environment: Environment override

    Returns:
        ApplicationConfig: Initialized configuration object
    """
    global _config_manager, config

    # Look for default config files if none specified
    if config_file is None:
        project_root = Path(__file__).parent.parent.parent
        for filename in ["config.yaml", "config.yml", "config.json"]:
            potential_config = project_root / filename
            if potential_config.exists():
                config_file = potential_config
                break

    _config_manager = ConfigManager(config_file=config_file, environment=environment)
    config = _config_manager.get_config()

    logger.info(f"Configuration initialized for environment: {config.environment}")
    return config


def get_config() -> ApplicationConfig:
    """Get the current application configuration."""
    global config
    if config is None:
        config = initialize_config()
    return config


def reload_config() -> ApplicationConfig:
    """Reload configuration from sources."""
    global _config_manager, config
    if _config_manager:
        _config_manager._load_configuration()
        config = _config_manager.get_config()
        logger.info("Configuration reloaded")
    else:
        config = initialize_config()
    return config


# Initialize configuration on module import
try:
    config = initialize_config()
except Exception as e:
    logger.warning(f"Failed to initialize configuration: {e}")
    # Create minimal configuration to prevent import errors
    config = ApplicationConfig()
