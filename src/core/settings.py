"""
Centralized configuration management for JJO Industry Classification System.

This module provides a unified configuration system using Pydantic for validation
and environment variable support with .env files.
"""

from pathlib import Path
from typing import Optional, Dict, Any
from functools import lru_cache

try:
    from pydantic_settings import BaseSettings
except ImportError:
    from pydantic import BaseSettings
from pydantic import Field, validator
from pydantic.types import SecretStr


class APISettings(BaseSettings):
    """API configuration settings."""

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        extra = "ignore"

    # Alpaca API settings
    alpaca_api_key_id: Optional[str] = Field(default=None, env="APCA_API_KEY_ID")
    alpaca_api_secret_key: Optional[SecretStr] = Field(
        default=None, env="APCA_API_SECRET_KEY"
    )
    alpaca_base_url: str = Field(
        default="https://data.alpaca.markets", env="ALPACA_BASE_URL"
    )

    # SEC API settings
    sec_base_url: str = Field(
        default="https://data.sec.gov/submissions/", env="SEC_BASE_URL"
    )
    sec_user_agent: str = Field(
        default="JJO Industry Classification (jjoravet@gmail.com)", env="SEC_USER_AGENT"
    )
    sec_rate_limit: int = Field(default=10, env="SEC_RATE_LIMIT")  # requests per second

    # OSHA scraping settings
    osha_base_url: str = Field(
        default="https://www.osha.gov/pls/imis/sic_manual", env="OSHA_BASE_URL"
    )
    osha_scrape_delay: float = Field(default=1.0, env="OSHA_SCRAPE_DELAY")


class DatabaseSettings(BaseSettings):
    """Database configuration settings."""

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        extra = "ignore"

    database_path: Path = Field(
        default=Path("data/cache/sic_database.db"), env="SIC_DATABASE_PATH"
    )
    connection_timeout: int = Field(default=30, env="DB_CONNECTION_TIMEOUT")
    enable_connection_pooling: bool = Field(default=True, env="DB_ENABLE_POOLING")
    pool_size: int = Field(default=5, env="DB_POOL_SIZE")

    @validator("database_path")
    def ensure_database_dir_exists(cls, v: Path) -> Path:
        """Ensure the database directory exists."""
        v.parent.mkdir(parents=True, exist_ok=True)
        return v


class ProcessingSettings(BaseSettings):
    """Data processing configuration settings."""

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        extra = "ignore"

    default_input_dir: Path = Field(default=Path("data/raw"), env="DEFAULT_INPUT_DIR")
    default_output_dir: Path = Field(
        default=Path("data/processed"), env="DEFAULT_OUTPUT_DIR"
    )
    batch_size: int = Field(default=100, env="PROCESSING_BATCH_SIZE")
    max_retries: int = Field(default=3, env="MAX_RETRIES")
    retry_delay: float = Field(default=1.0, env="RETRY_DELAY")

    @validator("default_input_dir", "default_output_dir")
    def ensure_dirs_exist(cls, v: Path) -> Path:
        """Ensure directories exist."""
        v.mkdir(parents=True, exist_ok=True)
        return v


class LoggingSettings(BaseSettings):
    """Logging configuration settings."""

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        extra = "ignore"

    log_level: str = Field(default="INFO", env="LOG_LEVEL")
    log_format: str = Field(
        default="%(asctime)s - %(name)s - %(levelname)s - %(message)s", env="LOG_FORMAT"
    )
    log_dir: Path = Field(default=Path("logs"), env="LOG_DIR")
    enable_file_logging: bool = Field(default=True, env="ENABLE_FILE_LOGGING")
    log_rotation: str = Field(default="midnight", env="LOG_ROTATION")
    log_retention_days: int = Field(default=30, env="LOG_RETENTION_DAYS")

    @validator("log_level")
    def validate_log_level(cls, v: str) -> str:
        """Validate log level."""
        valid_levels = ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]
        if v.upper() not in valid_levels:
            raise ValueError(f"Invalid log level: {v}. Must be one of {valid_levels}")
        return v.upper()

    @validator("log_dir")
    def ensure_log_dir_exists(cls, v: Path) -> Path:
        """Ensure log directory exists."""
        v.mkdir(parents=True, exist_ok=True)
        return v


class Settings(BaseSettings):
    """Main settings class combining all configuration sections."""

    # Project metadata
    project_name: str = Field(default="JJO Industry Classification", env="PROJECT_NAME")
    version: str = Field(default="1.0.0", env="PROJECT_VERSION")
    environment: str = Field(default="production", env="ENVIRONMENT")

    # Sub-configurations
    api: APISettings = Field(default_factory=APISettings)
    database: DatabaseSettings = Field(default_factory=DatabaseSettings)
    processing: ProcessingSettings = Field(default_factory=ProcessingSettings)
    logging: LoggingSettings = Field(default_factory=LoggingSettings)

    # Feature flags
    enable_async_processing: bool = Field(default=True, env="ENABLE_ASYNC_PROCESSING")
    enable_caching: bool = Field(default=True, env="ENABLE_CACHING")
    cache_ttl: int = Field(default=3600, env="CACHE_TTL")  # seconds

    class Config:
        """Pydantic configuration."""

        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False
        extra = "ignore"

        @classmethod
        def customise_sources(
            cls,
            init_settings,
            env_settings,
            file_secret_settings,
        ):
            return (
                init_settings,
                env_settings,
                file_secret_settings,
            )


@lru_cache()
def get_settings() -> Settings:
    """
    Get cached settings instance.

    Returns:
        Settings: The application settings
    """
    return Settings()


def get_config_dict() -> Dict[str, Any]:
    """
    Get configuration as a dictionary (for compatibility).

    Returns:
        Dict[str, Any]: Configuration dictionary
    """
    settings = get_settings()
    return settings.dict()


# Convenience function for backward compatibility
def get_api_config() -> APISettings:
    """Get API configuration settings."""
    return get_settings().api


def get_db_config() -> DatabaseSettings:
    """Get database configuration settings."""
    return get_settings().database


def get_processing_config() -> ProcessingSettings:
    """Get processing configuration settings."""
    return get_settings().processing


def get_logging_config() -> LoggingSettings:
    """Get logging configuration settings."""
    return get_settings().logging
