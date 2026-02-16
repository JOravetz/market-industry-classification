"""
Configuration Schema Validation for Market Industry Classification

This module provides schema validation for configuration files using Pydantic
for robust type checking and validation.

Usage:
    from src.core.config_schema import ConfigSchema

    # Validate configuration dictionary
    config_dict = {...}
    validated_config = ConfigSchema(**config_dict)
"""

import logging
import os
import tempfile
from pathlib import Path
from typing import List, Optional

from pydantic import BaseModel, Field, HttpUrl, field_validator, model_validator
from pydantic_core.core_schema import ValidationInfo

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

    @field_validator("url")
    @classmethod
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
        default="Market-Industry-Classification/1.0", description="User agent string"
    )

    @field_validator("sec_api_key")
    @classmethod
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

    @field_validator("selenium_window_size")
    @classmethod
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
        default=os.path.join(tempfile.gettempdir(), "market_industry_classification"),
        description="Temporary directory path",
    )
    enable_caching: bool = Field(default=True, description="Enable data caching")
    cache_ttl_seconds: int = Field(
        default=3600, ge=0, description="Cache TTL in seconds"
    )

    @field_validator("temp_dir")
    @classmethod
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

    @field_validator("level")
    @classmethod
    def validate_log_level(cls, v):
        """Validate log level."""
        valid_levels = ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]
        if v.upper() not in valid_levels:
            raise ValueError(f"Invalid log level. Must be one of: {valid_levels}")
        return v.upper()

    @field_validator("file_path")
    @classmethod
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

    @field_validator("allowed_hosts")
    @classmethod
    def validate_allowed_hosts(cls, v):
        """Validate allowed hosts list."""
        if not v:
            raise ValueError("At least one allowed host must be specified")

        for host in v:
            if not host or not host.strip():
                raise ValueError("Host names cannot be empty")

        return v

    @field_validator("encryption_key")
    @classmethod
    def validate_encryption_key(cls, v, info: ValidationInfo):
        """Validate encryption key when encryption is enabled."""
        if info.data.get("api_key_encryption") and not v:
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
        default="Market Industry Classification", description="Project name"
    )
    version: str = Field(default="1.0.0", description="Application version")
    description: str = Field(
        default="Industry classification system using SIC codes",
        description="Project description",
    )

    @field_validator("environment")
    @classmethod
    def validate_environment(cls, v):
        """Validate environment value."""
        valid_environments = ["development", "testing", "staging", "production"]
        if v.lower() not in valid_environments:
            raise ValueError(
                f"Invalid environment. Must be one of: {valid_environments}"
            )
        return v.lower()

    @model_validator(mode="after")
    def validate_environment_settings(self):
        """Validate environment-specific settings."""
        env = self.environment

        # Production environment validations
        if env == "production":
            if self.debug:
                logger.warning("Debug mode should be disabled in production")

            if not self.api.sec_api_key:
                logger.warning("SEC API key not configured for production environment")

        # Testing environment adjustments
        if env == "testing":
            # Override database to use in-memory for testing
            self.database.url = "sqlite:///:memory:"

        return self
