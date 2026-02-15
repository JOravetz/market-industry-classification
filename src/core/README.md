# Core Module - Logging Configuration

This module provides a professional, production-ready logging configuration system for the JJO Industry Classification project.

## Features

- **Centralized Configuration**: Single point of configuration for all logging across the application
- **Multiple Output Formats**: Support for both structured text and JSON logging formats
- **File Rotation**: Automatic log file rotation with configurable size limits and backup counts
- **Component-Specific Loggers**: Pre-configured loggers for different application components
- **Environment-Based Config**: Configuration via environment variables
- **Error Handling**: Robust error handling with fallback configurations
- **Performance Optimized**: Efficient logging with minimal overhead

## Quick Start

### Basic Usage

```python
from src.core import init_logging, get_logger

# Initialize logging (do this once in your main application)
init_logging(log_level='INFO', log_dir='logs')

# Use in any module
logger = get_logger(__name__)
logger.info("Application started")
```

### Component-Specific Loggers

```python
from src.core import get_scraper_logger, get_processor_logger, get_database_logger

# Get component-specific loggers (automatically configured)
scraper_logger = get_scraper_logger('osha_scraper')
processor_logger = get_processor_logger('sec_processor')
db_logger = get_database_logger('sic_database')

scraper_logger.info("Starting data scraping...")
processor_logger.info("Processing company data...")
db_logger.info("Database operation completed")
```

### Full Application Setup

```python
from src.core import setup_application_logging

# One-time setup for entire application
loggers = setup_application_logging(
    log_level='INFO',
    log_dir='logs',
    format_type='text'  # or 'json'
)

# Access pre-configured loggers
app_logger = loggers['app']
scrapers_logger = loggers['scrapers']
processors_logger = loggers['processors']
```

## Configuration Options

### Environment Variables

The logging system automatically reads these environment variables:

- `LOG_LEVEL`: Set logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
- `LOG_DIR`: Directory for log files (default: 'logs')
- `LOG_FORMAT`: Output format 'text' or 'json' (default: 'text')

```bash
export LOG_LEVEL=DEBUG
export LOG_DIR=/var/log/jjo_classification
export LOG_FORMAT=json
```

### Programmatic Configuration

```python
from src.core import init_logging

init_logging(
    log_level='DEBUG',          # Logging level
    log_dir='logs',             # Log file directory
    format_type='json',         # 'text' or 'json'
    enable_console=True,        # Console output
    enable_file_logging=True,   # File output
    max_bytes=10*1024*1024,     # 10MB max per file
    backup_count=5              # Keep 5 backup files
)
```

## Log File Structure

The logging system creates organized log files:

```
logs/
├── errors.log                    # All ERROR and CRITICAL messages
├── app_name.log                  # Main application logs
├── scrapers.log                  # All scraper components
├── scrapers_osha_scraper.log     # Specific scraper logs
├── processors.log                # All processor components
├── processors_sec_processor.log  # Specific processor logs
├── database.log                  # Database operations
└── ...
```

## Log Formats

### Text Format (Default)
```
2025-07-26 10:30:15 | INFO     | scrapers.osha:45 | fetch_data() | Processing 1000 SIC codes
2025-07-26 10:30:16 | WARNING  | scrapers.osha:67 | fetch_data() | Rate limit approaching
2025-07-26 10:30:17 | ERROR    | scrapers.osha:89 | fetch_data() | Request failed: HTTP 429
```

### JSON Format
```json
{
  "timestamp": "2025-07-26T10:30:15.123456",
  "level": "INFO",
  "logger": "scrapers.osha",
  "module": "osha_scraper",
  "function": "fetch_data",
  "line": 45,
  "message": "Processing 1000 SIC codes",
  "thread": 140123456789,
  "thread_name": "MainThread",
  "process": 12345,
  "extra": {
    "batch_id": "BATCH_001",
    "record_count": 1000
  }
}
```

## Migration from Basic Logging

See `logging_migration_guide.py` for detailed migration instructions.

### Before (Old Way)
```python
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('app.log'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)
```

### After (New Way)
```python
from src.core import get_logger, init_logging

# Initialize once in main application
init_logging(log_level='INFO', log_dir='logs')

# Use in any module
logger = get_logger(__name__)
```

## Exception Logging

The new system provides enhanced exception logging:

```python
try:
    process_data()
except Exception:
    logger.exception("Failed to process data")  # Includes full traceback
```

## Structured Logging

Add structured data to your logs:

```python
logger.info("Processing batch", extra={
    'batch_id': 'BATCH_001',
    'record_count': 150,
    'source': 'SEC_API',
    'processing_time_ms': 1250
})
```

## Examples

Run the example script to see the logging system in action:

```bash
python src/core/logging_example.py
```

This will demonstrate:
- Basic logging functionality
- Component-specific loggers
- Exception logging with tracebacks
- JSON formatted output
- Full application setup

## Files in this Module

- `logging_config.py` - Main logging configuration module
- `logging_example.py` - Comprehensive usage examples
- `logging_migration_guide.py` - Migration helper and examples
- `README.md` - This documentation

## Best Practices

1. **Initialize Once**: Call `init_logging()` once in your main application entry point
2. **Use Component Loggers**: Use `get_scraper_logger()`, `get_processor_logger()`, etc. for better organization
3. **Structured Logging**: Use the `extra` parameter for structured data
4. **Exception Handling**: Use `logger.exception()` for proper exception logging
5. **Log Levels**: Use appropriate log levels (DEBUG for development, INFO for production)
6. **Environment Variables**: Use environment variables for configuration in different environments

## Troubleshooting

- **No log files created**: Check directory permissions and `enable_file_logging` setting
- **Duplicate log messages**: Ensure you're not calling `init_logging()` multiple times
- **Permission errors**: Ensure the log directory is writable by the application user
- **Performance issues**: Reduce log level or disable console logging in production

For more help, see the examples in `logging_example.py` or the migration guide in `logging_migration_guide.py`.