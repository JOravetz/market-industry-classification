# Configuration Management Guide

This guide explains how to use the comprehensive configuration management system in the Market Industry Classification project.

## Overview

The configuration system provides:
- Environment variable handling
- Configuration file support (YAML/JSON)
- Default values and validation
- Type checking with Pydantic
- Environment-specific configurations
- API key management
- Database configuration
- Logging configuration

## Quick Start

### 1. Basic Usage

```python
from src.core.config import config

# Access configuration values
database_url = config.database.url
api_key = config.api.sec_api_key
log_level = config.logging.level
```

### 2. Load Custom Configuration

```python
from src.core.config import ConfigManager

# Load from file
config_manager = ConfigManager(config_file="my_config.yaml")
config = config_manager.get_config()

# Load for specific environment
config_manager = ConfigManager(environment="production")
config = config_manager.get_config()
```

## Configuration Structure

### Main Configuration Sections

1. **Environment Settings**
   - `environment`: Current environment (development/testing/staging/production)
   - `debug`: Enable debug mode
   - `testing`: Enable testing mode

2. **Database Configuration**
   - Connection URL, pool settings, logging options

3. **API Configuration**
   - SEC API settings, OSHA settings, request configurations

4. **Scraping Configuration**
   - Selenium settings, request settings, behavior controls

5. **Processing Configuration**
   - Performance settings, storage settings, caching options

6. **Logging Configuration**
   - Log levels, formats, file handling

7. **Security Configuration**
   - Encryption settings, access control, rate limiting

## Configuration Files

### 1. Environment-Specific Configurations

The system looks for environment-specific configuration files in the `config/` directory:

- `config/development.yaml` - Development environment
- `config/testing.yaml` - Testing environment
- `config/staging.yaml` - Staging environment
- `config/production.yaml` - Production environment

### 2. Example Configuration File

```yaml
# config.yaml
environment: development
debug: true

database:
  url: "sqlite:///data/cache/sic_database.db"
  pool_size: 10
  echo: false

api:
  sec_api_key: "your-api-key-here"
  sec_base_url: "https://data.sec.gov"
  request_timeout: 30

logging:
  level: "INFO"
  file_path: "logs/application.log"
  console_output: true
```

### 3. JSON Configuration

```json
{
  "environment": "production",
  "debug": false,
  "database": {
    "url": "postgresql://user:pass@localhost:5432/jjo_db",
    "pool_size": 20
  },
  "api": {
    "sec_api_key": null,
    "request_timeout": 30
  }
}
```

## Environment Variables

Environment variables take precedence over configuration files. Supported variables:

### Database
- `JJO_DATABASE_URL`: Database connection URL

### API
- `JJO_SEC_API_KEY`: SEC API key for authenticated requests

### Logging
- `JJO_LOG_LEVEL`: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)

### Processing
- `JJO_BATCH_SIZE`: Processing batch size

### Environment
- `JJO_ENVIRONMENT`: Override environment setting

### Example

```bash
export JJO_ENVIRONMENT=production
export JJO_DATABASE_URL=postgresql://user:pass@localhost:5432/jjo_db
export JJO_SEC_API_KEY=your-secret-api-key
export JJO_LOG_LEVEL=WARNING
```

## Configuration Validation

The system uses Pydantic for robust validation:

```python
from src.core.config_schema import validate_config, ConfigSchema

# Validate configuration dictionary
config_dict = {...}
validated_config = validate_config(config_dict)

# Validate from file
config = ConfigSchema.from_file("config.yaml")
```

### Validation Features

- **Type checking**: Ensures correct data types
- **Range validation**: Validates numeric ranges
- **URL validation**: Validates API URLs
- **Path validation**: Ensures directories exist
- **Environment-specific rules**: Different rules per environment

## Environment-Specific Behavior

### Development Environment
- Debug mode enabled
- Verbose logging (DEBUG level)
- SQL query logging enabled
- Non-headless browser for debugging
- Smaller batch sizes for testing

### Testing Environment
- In-memory database
- Minimal logging (ERROR level)
- Fast timeouts
- Sequential processing for predictability
- Caching disabled

### Production Environment
- Debug mode disabled
- Minimal logging (WARNING level)
- Optimized batch sizes
- Strict security settings
- Headless browser only

### Staging Environment
- Similar to production but with more debugging
- Moderate logging (INFO level)
- Conservative resource usage

## Security Best Practices

### 1. API Key Management

**Development:**
```yaml
api:
  sec_api_key: "dev-api-key"
```

**Production:**
```bash
export JJO_SEC_API_KEY=prod-secret-key
```

### 2. Database Credentials

**Development:**
```yaml
database:
  url: "sqlite:///data/cache/dev_database.db"
```

**Production:**
```bash
export JJO_DATABASE_URL=postgresql://user:secure_pass@prod-host:5432/jjo_db
```

### 3. Encryption

For production environments with sensitive data:

```yaml
security:
  api_key_encryption: true
  encryption_key: "your-32-character-encryption-key"
```

## Advanced Usage

### 1. Custom Configuration Loading

```python
from src.core.config_utils import load_config_for_environment

# Load specific environment configuration
config = load_config_for_environment("production")

# Load from custom directory
config = load_config_for_environment("development", config_dir="/custom/path")
```

### 2. Configuration Utilities

```python
from src.core.config_utils import (
    validate_api_keys,
    setup_logging_from_config,
    create_database_url,
    get_config_summary
)

# Validate API keys
api_status = validate_api_keys(config)

# Setup logging
setup_logging_from_config(config)

# Create database URL
db_url = create_database_url("postgresql", "localhost", 5432, "mydb", "user", "pass")

# Get configuration summary
summary = get_config_summary(config)
```

### 3. Configuration Merging

```python
from src.core.config_utils import merge_configs

base_config = {...}
override_config = {...}
merged = merge_configs(base_config, override_config)
```

### 4. Temporary Configuration for Testing

```python
from src.core.config_utils import create_temp_config

# Create temporary config file
temp_config = {
    "database": {"url": "sqlite:///:memory:"},
    "logging": {"level": "DEBUG"}
}
temp_file = create_temp_config(temp_config, format="yaml")
```

## Configuration Precedence

Configuration values are loaded in the following order (highest to lowest precedence):

1. **Environment Variables** (highest priority)
2. **Configuration File** (specified file)
3. **Environment-Specific File** (config/{environment}.yaml)
4. **Default Values** (lowest priority)

## Logging Setup

The configuration system automatically sets up logging based on configuration:

```python
from src.core.config import config
from src.core.config_utils import setup_logging_from_config

# Setup logging from config
setup_logging_from_config(config)

# Now use logging normally
import logging
logger = logging.getLogger(__name__)
logger.info("Application started")
```

## Troubleshooting

### Common Issues

1. **Configuration File Not Found**
   ```
   WARNING: No configuration file found for environment 'production', using defaults
   ```
   **Solution**: Create the appropriate config file in the `config/` directory

2. **Invalid Configuration**
   ```
   ERROR: Configuration validation failed: Invalid log level
   ```
   **Solution**: Check the configuration schema and fix invalid values

3. **Missing API Keys**
   ```
   WARNING: SEC API key not configured
   ```
   **Solution**: Set the `JJO_SEC_API_KEY` environment variable or add to config file

4. **Database Connection Issues**
   ```
   ERROR: Cannot create temp directory /invalid/path: Permission denied
   ```
   **Solution**: Check directory permissions or use a different path

### Debug Configuration

To debug configuration loading:

```python
import logging
logging.basicConfig(level=logging.DEBUG)

from src.core.config import initialize_config
config = initialize_config()
```

### Validate Configuration File

```python
from src.core.config_utils import validate_config_file

is_valid = validate_config_file("config/production.yaml")
if not is_valid:
    print("Configuration file has errors")
```

## Examples

### Complete Application Setup

```python
import logging
from src.core.config import initialize_config
from src.core.config_utils import setup_logging_from_config, validate_api_keys

# Initialize configuration
config = initialize_config(
    config_file="config/production.yaml",
    environment="production"
)

# Setup logging
setup_logging_from_config(config)

# Validate API keys
api_status = validate_api_keys(config)
if not api_status.get('sec_api_key'):
    logging.warning("SEC API key not configured - some features may not work")

# Use configuration
database_url = config.database.url
api_timeout = config.api.request_timeout

logging.info(f"Application started in {config.environment} environment")
```

### Testing Configuration

```python
from src.core.config_utils import create_temp_config, load_config_for_environment

# Create test configuration
test_config = {
    "environment": "testing",
    "database": {"url": "sqlite:///:memory:"},
    "logging": {"level": "ERROR", "console_output": False}
}

# Create temporary config file
temp_file = create_temp_config(test_config)

# Load configuration
config = load_config_for_environment("testing")
```

## Migration from Old Configuration

If you have existing configuration code, here's how to migrate:

### Before (Old Style)
```python
import os
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///database.db")
API_KEY = os.getenv("API_KEY")
DEBUG = os.getenv("DEBUG", "false").lower() == "true"
```

### After (New Style)
```python
from src.core.config import config

database_url = config.database.url
api_key = config.api.sec_api_key
debug = config.debug
```

The new system provides better validation, type safety, and organization while maintaining environment variable support.

## Best Practices

1. **Use environment variables for secrets** in production
2. **Keep configuration files in version control** (except production secrets)
3. **Validate configuration** before application startup
4. **Use environment-specific files** for different deployment targets
5. **Document configuration changes** when modifying the schema
6. **Test configuration loading** in your test suite
7. **Use the configuration utilities** for common tasks
8. **Follow the precedence order** when debugging configuration issues
