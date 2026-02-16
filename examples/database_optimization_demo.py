#!/usr/bin/env python3
"""
Database Optimization Demo

This script demonstrates the optimized database features including:
- Connection pooling and management
- Batch operations and transactions
- Migration management
- Performance monitoring
- Data extraction with caching
- Database maintenance utilities

Run this script to see the improvements in action.
"""

import logging
import sys
import time
from pathlib import Path

# Add the src directory to Python path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from database import (
    DatabaseMaintenanceManager,
    SICDataExtractor,
    SICDataImporter,
    get_database_manager,
    get_migration_runner,
)


def setup_logging():
    """Setup logging for the demo."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    )
    return logging.getLogger(__name__)


def demo_connection_pooling(logger):
    """Demonstrate connection pooling features."""
    logger.info("=== Connection Pooling Demo ===")

    # Get database manager with connection pooling
    db_manager = get_database_manager("demo_database.db")

    # Simulate multiple concurrent operations
    start_time = time.time()

    for i in range(10):
        with db_manager.get_connection() as conn:
            # Simulate some work
            conn.execute("SELECT 1")
            time.sleep(0.1)

    duration = time.time() - start_time
    logger.info(f"10 operations completed in {duration:.2f} seconds")

    # Show connection pool statistics
    pool_stats = db_manager.pool.get_stats()
    logger.info(f"Connection pool stats: {pool_stats.__dict__}")

    # Show performance statistics
    perf_stats = db_manager.get_performance_stats()
    logger.info(f"Performance stats: {perf_stats}")


def demo_migrations(logger):
    """Demonstrate database migration system."""
    logger.info("=== Migration System Demo ===")

    db_manager = get_database_manager("demo_database.db")
    migration_runner = get_migration_runner(db_manager)

    # Check migration status
    status = migration_runner.get_migration_status()
    logger.info(f"Migration status: {status}")

    # Apply pending migrations
    if status["pending_count"] > 0:
        logger.info(f"Applying {status['pending_count']} pending migrations...")
        applied = migration_runner.migrate()
        logger.info(f"Applied migrations: {applied}")
    else:
        logger.info("All migrations are up to date")

    # Validate migrations
    issues = migration_runner.validate_migrations()
    if issues:
        logger.warning(f"Migration validation issues: {issues}")
    else:
        logger.info("All migrations validated successfully")


def demo_optimized_import(logger):
    """Demonstrate optimized data import with batching."""
    logger.info("=== Optimized Import Demo ===")

    # Create sample data file if it doesn't exist
    sample_data_file = "demo_sic_data.csv"
    if not Path(sample_data_file).exists():
        create_sample_data(sample_data_file)

    db_manager = get_database_manager("demo_database.db")

    # Create optimized importer
    importer = SICDataImporter(
        db_manager=db_manager,
        batch_size=100,  # Smaller batch for demo
        validate_data=True,
    )

    # Import with timing
    start_time = time.time()
    stats = importer.import_from_csv(sample_data_file, clear_existing=True)
    duration = time.time() - start_time

    logger.info(f"Import completed in {duration:.2f} seconds")
    logger.info(f"Import stats: {stats}")

    # Show database performance after import
    perf_stats = db_manager.get_performance_stats()
    logger.info(f"Database performance: {perf_stats}")


def demo_query_optimization(logger):
    """Demonstrate query optimization and caching."""
    logger.info("=== Query Optimization Demo ===")

    db_manager = get_database_manager("demo_database.db")
    extractor = SICDataExtractor(db_manager, enable_cache=True)

    # Test various query patterns
    queries = [
        ("get_sic_by_code", lambda: extractor.get_sic_by_code("2834")),
        ("search_by_name", lambda: extractor.search_sic_by_name("software", limit=5)),
        ("division_summary", lambda: extractor.get_division_summary()),
        ("group_summary", lambda: extractor.get_group_summary("A")),
    ]

    # Run each query twice to demonstrate caching
    for query_name, query_func in queries:
        # First run (cache miss)
        start_time = time.time()
        query_func()
        duration1 = time.time() - start_time

        # Second run (cache hit)
        start_time = time.time()
        query_func()
        duration2 = time.time() - start_time

        logger.info(
            f"{query_name}: {duration1:.4f}s (miss), {duration2:.4f}s (hit), "
            f"speedup: {duration1/duration2:.1f}x"
        )

    # Show cache statistics
    cache_info = extractor.get_cache_info()
    logger.info(f"Cache info: {cache_info}")


def demo_transaction_management(logger):
    """Demonstrate transaction management with rollback."""
    logger.info("=== Transaction Management Demo ===")

    db_manager = get_database_manager("demo_database.db")

    # Successful transaction
    try:
        with db_manager.transaction() as conn:
            conn.execute(
                "INSERT INTO sic_codes (sic_code, sic_name, group_code, group_name, division_code, division_name, sic_description) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (
                    "9999",
                    "Demo SIC Code",
                    "99",
                    "Demo Group",
                    "Z",
                    "Demo Division",
                    "Demonstration purpose",
                ),
            )
            logger.info("Transaction committed successfully")
    except Exception as e:
        logger.error(f"Transaction failed: {e}")

    # Transaction with rollback
    try:
        with db_manager.transaction() as conn:
            conn.execute(
                "INSERT INTO sic_codes (sic_code, sic_name, group_code, group_name, division_code, division_name, sic_description) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (
                    "9998",
                    "Another Demo",
                    "99",
                    "Demo Group",
                    "Z",
                    "Demo Division",
                    "Another demo",
                ),
            )
            # Simulate an error
            raise Exception("Simulated error for rollback demo")
    except Exception as e:
        logger.info(f"Transaction rolled back due to: {e}")

    # Verify that only the first record was inserted
    result = db_manager.execute_with_retry(
        "SELECT COUNT(*) as count FROM sic_codes WHERE sic_code IN ('9999', '9998')",
        fetch_one=True,
    )
    logger.info(f"Records with demo SIC codes: {result['count']} (should be 1)")


def demo_performance_monitoring(logger):
    """Demonstrate performance monitoring features."""
    logger.info("=== Performance Monitoring Demo ===")

    db_manager = get_database_manager("demo_database.db")

    # Execute various queries to generate performance data
    test_queries = [
        "SELECT COUNT(*) FROM sic_codes",
        "SELECT * FROM sic_codes WHERE division_code = 'A' LIMIT 10",
        "SELECT division_code, COUNT(*) FROM sic_codes GROUP BY division_code",
        "SELECT * FROM sic_codes WHERE sic_name LIKE '%manufacturing%' LIMIT 5",
    ]

    for sql in test_queries:
        db_manager.execute_with_retry(sql, fetch_all=True)

    # Get and display performance statistics
    perf_stats = db_manager.get_performance_stats()
    logger.info("Performance Statistics:")
    for key, value in perf_stats.items():
        if isinstance(value, dict):
            logger.info(f"  {key}:")
            for sub_key, sub_value in value.items():
                logger.info(f"    {sub_key}: {sub_value}")
        else:
            logger.info(f"  {key}: {value}")


def demo_database_maintenance(logger):
    """Demonstrate database maintenance operations."""
    logger.info("=== Database Maintenance Demo ===")

    db_manager = get_database_manager("demo_database.db")
    maintenance_manager = DatabaseMaintenanceManager(db_manager)

    # Run database analysis
    logger.info("Running database analysis...")
    analysis = maintenance_manager.analyze_database()

    # Show key metrics
    if "storage" in analysis:
        storage = analysis["storage"]
        logger.info(f"Database size: {storage.get('database_file_size_mb', 0)} MB")

    if "data_quality" in analysis:
        quality = analysis["data_quality"]
        logger.info(
            f"Data quality issues: {sum(v for v in quality.values() if isinstance(v, int))}"
        )

    # Run optimization
    logger.info("Running database optimization...")
    opt_result = maintenance_manager.optimize_database()
    if opt_result["status"] == "completed":
        logger.info(
            f"Optimization completed in {opt_result['total_duration']:.2f} seconds"
        )

    # Create backup
    backup_path = "demo_database_backup.db"
    logger.info(f"Creating backup to {backup_path}...")
    backup_result = maintenance_manager.backup_database(backup_path)
    if backup_result["status"] == "completed":
        logger.info(f"Backup created: {backup_result['backup_size_mb']} MB")


def create_sample_data(filename):
    """Create sample SIC data for demonstration."""
    import csv

    sample_data = [
        [
            "sic_code",
            "sic_name",
            "group_code",
            "group_name",
            "division_code",
            "division_name",
            "url",
            "sic_description",
            "sic_examples",
        ],
        [
            "2834",
            "Pharmaceutical Preparations",
            "28",
            "Chemicals and Allied Products",
            "D",
            "Manufacturing",
            "https://example.com/2834",
            "Establishments primarily engaged in manufacturing pharmaceutical preparations",
            "Antibiotics, vitamins, medicinal chemicals",
        ],
        [
            "7372",
            "Prepackaged Software",
            "73",
            "Business Services",
            "I",
            "Services",
            "https://example.com/7372",
            "Establishments primarily engaged in the design, development, and production of prepackaged computer software",
            "Operating systems, application software, programming tools",
        ],
        [
            "6199",
            "Finance Services",
            "61",
            "Nondepository Credit Institutions",
            "H",
            "Finance, Insurance, and Real Estate",
            "https://example.com/6199",
            "Establishments primarily engaged in providing financial services",
            "Financial planning, investment advice, credit services",
        ],
        [
            "3572",
            "Computer Storage Devices",
            "35",
            "Industrial and Commercial Machinery and Computer Equipment",
            "D",
            "Manufacturing",
            "https://example.com/3572",
            "Establishments primarily engaged in manufacturing computer storage devices",
            "Hard drives, optical storage, magnetic tape",
        ],
        [
            "4841",
            "Cable and Other Pay Television Services",
            "48",
            "Communications",
            "E",
            "Transportation, Communications, Electric, Gas, and Sanitary Services",
            "https://example.com/4841",
            "Establishments primarily engaged in operating cable and other pay television services",
            "Cable TV, satellite TV, streaming services",
        ],
    ]

    with open(filename, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerows(sample_data)


def cleanup_demo_files():
    """Clean up demo files."""
    demo_files = [
        "demo_database.db",
        "demo_database_backup.db",
        "demo_sic_data.csv",
        "demo_database.db-wal",
        "demo_database.db-shm",
    ]

    for filename in demo_files:
        path = Path(filename)
        if path.exists():
            path.unlink()


def main():
    """Run the complete database optimization demonstration."""
    logger = setup_logging()

    logger.info("Starting Database Optimization Demonstration")
    logger.info("=" * 60)

    try:
        # Clean up any existing demo files
        cleanup_demo_files()

        # Run all demonstrations
        demo_migrations(logger)
        demo_optimized_import(logger)
        demo_connection_pooling(logger)
        demo_transaction_management(logger)
        demo_query_optimization(logger)
        demo_performance_monitoring(logger)
        demo_database_maintenance(logger)

        logger.info("=" * 60)
        logger.info("Database Optimization Demonstration Completed Successfully!")

        # Show final statistics
        db_manager = get_database_manager("demo_database.db")
        final_stats = db_manager.get_performance_stats()
        logger.info(f"Final Performance Stats: {final_stats}")

    except Exception as e:
        logger.error(f"Demo failed with error: {e}")
        return 1

    finally:
        # Clean up demo files
        logger.info("Cleaning up demo files...")
        cleanup_demo_files()

    return 0


if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)
