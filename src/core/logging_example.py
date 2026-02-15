#!/usr/bin/env python3
"""
Example script demonstrating the usage of the logging configuration module.

This script shows how to:
1. Initialize logging for the application
2. Use component-specific loggers
3. Configure different log levels and formats
4. Handle exceptions with proper logging

Run this script to see the logging configuration in action.
"""

import sys
from pathlib import Path

# Add the project root to Python path for imports
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from core.logging_config import (
    init_logging,
    get_logger,
    get_scraper_logger,
    get_processor_logger,
    get_database_logger,
    setup_application_logging,
)


def demonstrate_basic_logging():
    """Demonstrate basic logging functionality."""
    print("=== Basic Logging Demo ===")

    # Initialize logging with default settings
    config = init_logging(log_level="DEBUG", format_type="text", log_dir="demo_logs")

    # Get a basic logger
    logger = get_logger(__name__)

    # Test different log levels
    logger.debug("This is a debug message")
    logger.info("This is an info message")
    logger.warning("This is a warning message")
    logger.error("This is an error message")
    logger.critical("This is a critical message")

    print("Basic logging messages sent. Check demo_logs/ directory for log files.")


def demonstrate_component_loggers():
    """Demonstrate component-specific loggers."""
    print("\n=== Component Loggers Demo ===")

    # Get component-specific loggers
    scraper_logger = get_scraper_logger("osha_scraper")
    processor_logger = get_processor_logger("sec_processor")
    db_logger = get_database_logger("sic_database")

    # Log messages from different components
    scraper_logger.info("Starting OSHA SIC data scraping...")
    scraper_logger.info("Found 1000 SIC codes to process")

    processor_logger.info("Processing SEC company data...")
    processor_logger.warning("Some companies missing SIC codes")

    db_logger.info("Connecting to SIC database...")
    db_logger.info("Successfully stored 950 records")

    print("Component logging messages sent. Each component has its own log file.")


def demonstrate_exception_logging():
    """Demonstrate exception logging with traceback."""
    print("\n=== Exception Logging Demo ===")

    logger = get_logger("exception_demo")

    try:
        # Simulate a nested exception scenario
        def process_data():
            data = {"sic_code": "2834", "companies": []}
            return data["invalid_key"]  # This will raise KeyError

        def fetch_companies():
            companies = process_data()
            return companies

        fetch_companies()

    except Exception as e:
        logger.exception("Failed to process company data")
        logger.error(f"Error details: {str(e)}")

    print("Exception logged with full traceback.")


def demonstrate_json_logging():
    """Demonstrate JSON-formatted logging."""
    print("\n=== JSON Logging Demo ===")

    # Initialize with JSON format
    config = init_logging(log_level="INFO", format_type="json", log_dir="demo_logs")

    logger = get_logger("json_demo")

    # Log structured data
    logger.info(
        "Processing batch",
        extra={
            "batch_id": "BATCH_001",
            "record_count": 150,
            "source": "SEC_API",
            "timestamp": "2024-01-15T10:30:00Z",
        },
    )

    logger.warning(
        "Rate limit approaching",
        extra={
            "requests_made": 95,
            "requests_limit": 100,
            "reset_time": "2024-01-15T11:00:00Z",
        },
    )

    print("JSON-formatted logs created. Check log files for structured output.")


def demonstrate_full_application_setup():
    """Demonstrate full application logging setup."""
    print("\n=== Full Application Setup Demo ===")

    # Set up logging for the entire application
    loggers = setup_application_logging(
        log_level="INFO", format_type="text", log_dir="demo_logs"
    )

    # Use different application loggers
    app_logger = loggers["app"]
    scrapers_logger = loggers["scrapers"]
    processors_logger = loggers["processors"]
    database_logger = loggers["database"]

    app_logger.info("JJO Industry Classification application started")

    scrapers_logger.info("Initializing web scrapers...")
    scrapers_logger.info("Scrapers ready: OSHA, SEC, EDGAR")

    processors_logger.info("Starting data processing pipeline...")
    processors_logger.info("Processing 5000 company records")

    database_logger.info("Database connection established")
    database_logger.info("All data successfully stored")

    app_logger.info("Application processing completed successfully")

    print("Full application logging demonstrated.")

    # Show logging statistics
    from core.logging_config import _global_config

    if _global_config:
        stats = _global_config.get_log_stats()
        print("\nLogging Statistics:")
        for key, value in stats.items():
            print(f"  {key}: {value}")


def main():
    """Run all logging demonstrations."""
    print("JJO Industry Classification - Logging Configuration Demo")
    print("=" * 60)

    try:
        demonstrate_basic_logging()
        demonstrate_component_loggers()
        demonstrate_exception_logging()
        demonstrate_json_logging()
        demonstrate_full_application_setup()

        print("\n" + "=" * 60)
        print("Demo completed successfully!")
        print("Check the 'demo_logs/' directory for generated log files.")

    except Exception as e:
        print(f"Demo failed with error: {e}")
        import traceback

        traceback.print_exc()


if __name__ == "__main__":
    main()
