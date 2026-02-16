"""
Configuration Schema Validation for JJO Industry Classification

This module provides schema validation for configuration files using Pydantic
for robust type checking and validation.

Usage:
    from src.core.config_schema import validate_config, ConfigSchema

    # Validate configuration dictionary
    config_dict = {...}
    validated_config = validate_config(config_dict)

    # Or validate from file
    validated_config = ConfigSchema.from_file("config.yaml")
"""

import json
import logging
import os
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

import yaml
from pydantic import BaseModel, Field, root_validator, validator
from pydantic.networks import HttpUrl

logger = logging.getLogger(__name__)


class DatabaseSchema(BaseModel):
    """Database configuration schema."""

    url: str = Field(
        default="sqlite:///data/cache/sic_database.db",
        description="Database connection URL",
    )
    pool_size: int = Field(default=10, ge=1, le=100, description="Connection pool size")
    max_overflow: int = Field(
        default=20, ge=0, le=100, description="Maximum pool overflow"
    )
    pool_timeout: int = Field(default=30, ge=1, description="Pool timeout in seconds")
    pool_recycle: int = Field(
        default=3600, ge=0, description="Pool recycle time in seconds"
    )
    echo: bool = Field(default=False, description="Enable SQL query logging")
    echo_pool: bool = Field(default=False, description="Enable connection pool logging")

    @validator("url")
    def validate_database_url(cls, v):
        """Validate database URL format."""
        if not v:
            raise ValueError("Database URL cannot be empty")

        supported_schemes = ["sqlite", "postgresql", "mysql", "oracle"]
        if not any(v.startswith(f"{scheme}://") for scheme in supported_schemes):
            raise ValueError(
                f"Unsupported database scheme. Supported: {supported_schemes}"
            )

        return v


class APISchema(BaseModel):
    """API configuration schema."""

    sec_api_key: Optional[str] = Field(
        default=None, description="SEC API key for authenticated requests"
    )
    sec_base_url: HttpUrl = Field(
        default="https://data.sec.gov", description="SEC API base URL"
    )
    sec_rate_limit: int = Field(
        default=10, ge=1, le=100, description="SEC API rate limit (requests per second)"
    )
    osha_base_url: HttpUrl = Field(
        default="https://www.osha.gov", description="OSHA website base URL"
    )
    request_timeout: int = Field(
        default=30, ge=1, le=300, description="Request timeout in seconds"
    )
    max_retries: int = Field(
        default=3, ge=0, le=10, description="Maximum number of retries"
    )
    retry_backoff_factor: float = Field(
        default=0.3, ge=0.0, le=2.0, description="Retry backoff factor"
    )
    user_agent: str = Field(
        default="JJO-Industry-Classification/1.0", description="User agent string"
    )

    @validator("sec_api_key")
    def validate_api_key(cls, v):
        """Validate API key format if provided."""
        if v is not None and len(v.strip()) == 0:
            raise ValueError("API key cannot be empty string")
        return v


class ScrapingSchema(BaseModel):
    """Web scraping configuration schema."""

    selenium_timeout: int = Field(
        default=30, ge=1, le=300, description="Selenium timeout in seconds"
    )
    selenium_implicit_wait: int = Field(
        default=10, ge=1, le=60, description="Selenium implicit wait in seconds"
    )
    selenium_page_load_timeout: int = Field(
        default=30, ge=1, le=300, description="Page load timeout in seconds"
    )
    selenium_headless: bool = Field(
        default=True, description="Run Selenium in headless mode"
    )
    selenium_window_size: tuple = Field(
        default=(1920, 1080), description="Browser window size"
    )
    requests_timeout: int = Field(
        default=30, ge=1, le=300, description="Requests timeout in seconds"
    )
    requests_max_retries: int = Field(
        default=3, ge=0, le=10, description="Maximum request retries"
    )
    requests_backoff_factor: float = Field(
        default=0.3, ge=0.0, le=2.0, description="Request backoff factor"
    )
    respect_robots_txt: bool = Field(
        default=True, description="Respect robots.txt files"
    )
    concurrent_requests: int = Field(
        default=5, ge=1, le=50, description="Maximum concurrent requests"
    )
    delay_between_requests: float = Field(
        default=1.0, ge=0.0, le=10.0, description="Delay between requests in seconds"
    )

    @validator("selenium_window_size")
    def validate_window_size(cls, v):
        """Validate window size tuple."""
        if not isinstance(v, (tuple, list)) or len(v) != 2:
            raise ValueError("Window size must be a tuple/list of two integers")

        width, height = v
        if not (isinstance(width, int) and isinstance(height, int)):
            raise ValueError("Window size values must be integers")

        if width < 100 or height < 100:
            raise ValueError("Window size must be at least 100x100")

        return tuple(v)


class ProcessingSchema(BaseModel):
    """Data processing configuration schema."""

    batch_size: int = Field(
        default=1000, ge=1, le=100000, description="Processing batch size"
    )
    chunk_size: int = Field(
        default=10000, ge=1, le=1000000, description="Data chunk size"
    )
    max_workers: int = Field(
        default=4, ge=1, le=32, description="Maximum number of worker processes"
    )
    memory_limit_mb: int = Field(
        default=1024, ge=128, le=32768, description="Memory limit in MB"
    )
    temp_dir: str = Field(
        default=os.path.join(tempfile.gettempdir(), "jjo_industry_classification"),
        description="Temporary directory path",
    )
    enable_caching: bool = Field(default=True, description="Enable data caching")
    cache_ttl_seconds: int = Field(
        default=3600, ge=0, description="Cache TTL in seconds"
    )

    @validator("temp_dir")
    def validate_temp_dir(cls, v):
        """Validate temporary directory path."""
        if not v or not v.strip():
            raise ValueError("Temp directory cannot be empty")

        # Create directory if it doesn't exist (validation step)
        temp_path = Path(v)
        try:
            temp_path.mkdir(parents=True, exist_ok=True)
        except Exception as e:
            raise ValueError(f"Cannot create temp directory {v}: {e}")

        return v


class LoggingSchema(BaseModel):
    """Logging configuration schema."""

    level: str = Field(default="INFO", description="Logging level")
    format: str = Field(
        default="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        description="Log format",
    )
    date_format: str = Field(default="%Y-%m-%d %H:%M:%S", description="Date format")
    file_path: Optional[str] = Field(
        default="logs/application.log", description="Log file path"
    )
    max_file_size_mb: int = Field(
        default=10, ge=1, le=1000, description="Maximum log file size in MB"
    )
    backup_count: int = Field(
        default=5, ge=0, le=100, description="Number of backup log files"
    )
    console_output: bool = Field(default=True, description="Enable console output")

    @validator("level")
    def validate_log_level(cls, v):
        """Validate log level."""
        valid_levels = ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]
        if v.upper() not in valid_levels:
            raise ValueError(f"Invalid log level. Must be one of: {valid_levels}")
        return v.upper()

    @validator("file_path")
    def validate_log_file_path(cls, v):
        """Validate log file path."""
        if v:
            log_path = Path(v)
            try:
                log_path.parent.mkdir(parents=True, exist_ok=True)
            except Exception as e:
                raise ValueError(f"Cannot create log directory for {v}: {e}")
        return v


class SecuritySchema(BaseModel):
    """Security configuration schema."""

    api_key_encryption: bool = Field(
        default=False, description="Enable API key encryption"
    )
    encryption_key: Optional[str] = Field(
        default=None, description="Encryption key for sensitive data"
    )
    allowed_hosts: List[str] = Field(
        default=["localhost", "127.0.0.1"], description="Allowed host names"
    )
    max_request_size_mb: int = Field(
        default=100, ge=1, le=1000, description="Maximum request size in MB"
    )
    rate_limit_per_minute: int = Field(
        default=60, ge=1, le=10000, description="Rate limit per minute"
    )

    @validator("allowed_hosts")
    def validate_allowed_hosts(cls, v):
        """Validate allowed hosts list."""
        if not v:
            raise ValueError("At least one allowed host must be specified")

        for host in v:
            if not host or not host.strip():
                raise ValueError("Host names cannot be empty")

        return v

    @validator("encryption_key")
    def validate_encryption_key(cls, v, values):
        """Validate encryption key when encryption is enabled."""
        if values.get("api_key_encryption") and not v:
            raise ValueError(
                "Encryption key required when api_key_encryption is enabled"
            )

        if v and len(v) < 16:
            raise ValueError("Encryption key must be at least 16 characters long")

        return v


class ConfigSchema(BaseModel):
    """Main configuration schema."""

    environment: str = Field(
        default="development", description="Application environment"
    )
    debug: bool = Field(default=False, description="Enable debug mode")
    testing: bool = Field(default=False, description="Enable testing mode")

    # Component configurations
    database: DatabaseSchema = Field(default_factory=DatabaseSchema)
    api: APISchema = Field(default_factory=APISchema)
    scraping: ScrapingSchema = Field(default_factory=ScrapingSchema)
    processing: ProcessingSchema = Field(default_factory=ProcessingSchema)
    logging: LoggingSchema = Field(default_factory=LoggingSchema)
    security: SecuritySchema = Field(default_factory=SecuritySchema)

    # Application metadata
    project_name: str = Field(
        default="JJO Industry Classification", description="Project name"
    )
    version: str = Field(default="1.0.0", description="Application version")
    description: str = Field(
        default="Industry classification system using SIC codes",
        description="Project description",
    )

    @validator("environment")
    def validate_environment(cls, v):
        """Validate environment value."""
        valid_environments = ["development", "testing", "staging", "production"]
        if v.lower() not in valid_environments:
            raise ValueError(
                f"Invalid environment. Must be one of: {valid_environments}"
            )
        return v.lower()

    @root_validator
    def validate_environment_settings(cls, values):
        """Validate environment-specific settings."""
        env = values.get("environment", "development")

        # Production environment validations
        if env == "production":
            if values.get("debug", False):
                logger.warning("Debug mode should be disabled in production")

            if not values.get("api", {}).get("sec_api_key"):
                logger.warning("SEC API key not configured for production environment")

        # Testing environment adjustments
        if env == "testing":
            # Override database to use in-memory for testing
            if "database" in values:
                values["database"]["url"] = "sqlite:///:memory:"

        return values

    @classmethod
    def from_file(cls, file_path: Union[str, Path]) -> "ConfigSchema":
        """Load and validate configuration from file."""
        file_path = Path(file_path)

        if not file_path.exists():
            raise FileNotFoundError(f"Configuration file not found: {file_path}")

        try:
            with open(file_path, "r", encoding="utf-8") as f:
                if file_path.suffix.lower() in [".yaml", ".yml"]:
                    data = yaml.safe_load(f) or {}
                elif file_path.suffix.lower() == ".json":
                    data = json.load(f)
                else:
                    raise ValueError(f"Unsupported file format: {file_path.suffix}")

            return cls(**data)

        except Exception as e:
            logger.error(f"Error loading configuration from {file_path}: {e}")
            raise

    def to_file(self, file_path: Union[str, Path], format: str = "yaml") -> None:
        """Save configuration to file."""
        file_path = Path(file_path)
        file_path.parent.mkdir(parents=True, exist_ok=True)

        try:
            with open(file_path, "w", encoding="utf-8") as f:
                if format.lower() == "yaml":
                    yaml.dump(self.dict(), f, default_flow_style=False, indent=2)
                elif format.lower() == "json":
                    json.dump(self.dict(), f, indent=2)
                else:
                    raise ValueError(f"Unsupported format: {format}")

            logger.info(f"Configuration saved to {file_path}")
        except Exception as e:
            logger.error(f"Error saving configuration to {file_path}: {e}")
            raise


def validate_config(config_dict: Dict[str, Any]) -> ConfigSchema:
    """
    Validate configuration dictionary against schema.

    Args:
        config_dict: Configuration dictionary to validate

    Returns:
        ConfigSchema: Validated configuration object

    Raises:
        ValidationError: If configuration is invalid
    """
    try:
        return ConfigSchema(**config_dict)
    except Exception as e:
        logger.error(f"Configuration validation failed: {e}")
        raise


def create_default_config_file(
    file_path: Union[str, Path], format: str = "yaml"
) -> None:
    """
    Create a default configuration file with all options documented.

    Args:
        file_path: Path to create configuration file
        format: File format ('yaml' or 'json')
    """
    default_config = ConfigSchema()
    default_config.to_file(file_path, format)
    logger.info(f"Default configuration file created: {file_path}")


if __name__ == "__main__":
    # Example usage and testing
    print("Creating example configuration files...")

    # Create example YAML config
    create_default_config_file("config.example.yaml", "yaml")

    # Create example JSON config
    create_default_config_file("config.example.json", "json")

    print("Example configuration files created successfully!")
