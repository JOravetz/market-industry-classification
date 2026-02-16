"""
Centralized configuration management for Market Industry Classification System.

This module provides a unified configuration system using Pydantic for validation
and environment variable support.
"""

from functools import lru_cache
from pathlib import Path
from typing import Optional

try:
    from pydantic_settings import BaseSettings
except ImportError:
    from pydantic import BaseSettings

from pydantic import AliasChoices, ConfigDict, Field, field_validator
from pydantic.types import SecretStr


class APISettings(BaseSettings):
    """API configuration settings."""

    model_config = ConfigDict(extra="ignore")

    # Alpaca API settings
    alpaca_api_key_id: Optional[str] = Field(
        default=None,
        validation_alias=AliasChoices("APCA_API_KEY_ID", "ALPACA_API_KEY_ID"),
    )
    alpaca_api_secret_key: Optional[SecretStr] = Field(
        default=None,
        validation_alias=AliasChoices("APCA_API_SECRET_KEY", "ALPACA_API_SECRET_KEY"),
    )
    alpaca_base_url: str = Field(default="https://data.alpaca.markets")

    # SEC API settings
    sec_base_url: str = Field(default="https://data.sec.gov/submissions/")
    sec_user_agent: str = Field(
        default="Market Industry Classification (jjoravet@gmail.com)"
    )
    sec_rate_limit: int = Field(default=10)  # requests per second

    # OSHA scraping settings
    osha_base_url: str = Field(default="https://www.osha.gov/pls/imis/sic_manual")
    osha_scrape_delay: float = Field(default=1.0)


class DatabaseSettings(BaseSettings):
    """Database configuration settings."""

    model_config = ConfigDict(extra="ignore")

    database_path: Path = Field(
        default=Path("data/cache/sic_database.db"),
        validation_alias=AliasChoices("SIC_DATABASE_PATH", "DATABASE_PATH"),
    )
    connection_timeout: int = Field(
        default=30,
        validation_alias=AliasChoices("DB_CONNECTION_TIMEOUT", "CONNECTION_TIMEOUT"),
    )
    enable_connection_pooling: bool = Field(
        default=True,
        validation_alias=AliasChoices("DB_ENABLE_POOLING", "ENABLE_CONNECTION_POOLING"),
    )
    pool_size: int = Field(
        default=5,
        validation_alias=AliasChoices("DB_POOL_SIZE", "POOL_SIZE"),
    )

    @field_validator("database_path")
    @classmethod
    def ensure_database_dir_exists(cls, v: Path) -> Path:
        """Ensure the database directory exists."""
        v.parent.mkdir(parents=True, exist_ok=True)
        return v


class ProcessingSettings(BaseSettings):
    """Data processing configuration settings."""

    model_config = ConfigDict(extra="ignore")

    default_input_dir: Path = Field(default=Path("data/raw"))
    default_output_dir: Path = Field(default=Path("data/processed"))
    batch_size: int = Field(
        default=100,
        validation_alias=AliasChoices("PROCESSING_BATCH_SIZE", "BATCH_SIZE"),
    )
    max_retries: int = Field(default=3)
    retry_delay: float = Field(default=1.0)

    @field_validator("default_input_dir", "default_output_dir")
    @classmethod
    def ensure_dirs_exist(cls, v: Path) -> Path:
        """Ensure directories exist."""
        v.mkdir(parents=True, exist_ok=True)
        return v


class LoggingSettings(BaseSettings):
    """Logging configuration settings."""

    model_config = ConfigDict(extra="ignore")

    log_level: str = Field(default="INFO")
    log_format: str = Field(
        default="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    )
    log_dir: Path = Field(default=Path("logs"))
    enable_file_logging: bool = Field(default=True)
    log_rotation: str = Field(default="midnight")
    log_retention_days: int = Field(default=30)

    @field_validator("log_level")
    @classmethod
    def validate_log_level(cls, v: str) -> str:
        """Validate log level."""
        valid_levels = ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]
        if v.upper() not in valid_levels:
            raise ValueError(f"Invalid log level: {v}. Must be one of {valid_levels}")
        return v.upper()

    @field_validator("log_dir")
    @classmethod
    def ensure_log_dir_exists(cls, v: Path) -> Path:
        """Ensure log directory exists."""
        v.mkdir(parents=True, exist_ok=True)
        return v


class Settings(BaseSettings):
    """Main settings class combining all configuration sections."""

    # Project metadata
    project_name: str = Field(default="Market Industry Classification")
    version: str = Field(default="1.0.0")
    environment: str = Field(default="production")

    # Sub-configurations
    api: APISettings = Field(default_factory=APISettings)
    database: DatabaseSettings = Field(default_factory=DatabaseSettings)
    processing: ProcessingSettings = Field(default_factory=ProcessingSettings)
    logging: LoggingSettings = Field(default_factory=LoggingSettings)

    # Feature flags
    enable_async_processing: bool = Field(default=True)
    enable_caching: bool = Field(default=True)
    cache_ttl: int = Field(default=3600)  # seconds

    model_config = ConfigDict(case_sensitive=False, extra="ignore")


@lru_cache()
def get_settings() -> Settings:
    """
    Get cached settings instance.

    Returns:
        Settings: The application settings
    """
    return Settings()


def get_db_config() -> DatabaseSettings:
    """Get database configuration settings."""
    return get_settings().database


def get_processing_config() -> ProcessingSettings:
    """Get processing configuration settings."""
    return get_settings().processing


def get_logging_config() -> LoggingSettings:
    """Get logging configuration settings."""
    return get_settings().logging
