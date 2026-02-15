#!/usr/bin/env python3
"""
Simple Database Demo

This script demonstrates the working database features:
- Database creation and SIC data import
- Basic database analysis using the simplified utilities
"""

import logging
import sys
from pathlib import Path

# Add the src directory to Python path
sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

from database.create_sic_table_db import create_sic_database, SICDatabaseManager
from database.import_sic_data import import_sic_data
from database.database_utils import DatabaseMaintenanceManager, run_database_health_check

def setup_logging():
    """Setup logging for the demo."""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    return logging.getLogger(__name__)

def main():
    """Run the database demo."""
    logger = setup_logging()
    logger.info("Starting Simple Database Demonstration")
    logger.info("=" * 60)
    
    try:
        # Demo 1: Database Creation
        logger.info("=== Database Creation Demo ===")
        db_path = 'data/cache/demo_sic_database.db'
        csv_path = 'data/raw/compiled_sic_manual.csv'
        
        if Path(csv_path).exists():
            logger.info(f"Creating database with SIC data from {csv_path}")
            manager = create_sic_database(csv_path, db_path)
            stats = manager.get_database_stats()
            logger.info(f"Database created successfully:")
            logger.info(f"  - SIC codes: {stats['sic_codes']}")
            logger.info(f"  - Companies: {stats['companies']}")
            logger.info(f"  - Location: {stats['database_path']}")
        else:
            logger.warning(f"CSV file not found at {csv_path}, creating empty database")
            manager = SICDatabaseManager(db_path)
            manager.create_database_schema()
        
        # Demo 2: Import Performance Test
        logger.info("\n=== Import Performance Demo ===")
        if Path(csv_path).exists():
            logger.info("Testing optimized import system...")
            import_stats = import_sic_data(
                csv_file=csv_path,
                db_file=db_path,
                batch_size=500,
                clear_existing=True
            )
            
            logger.info("Import Performance Results:")
            logger.info(f"  - Records processed: {import_stats['total_processed']}")
            logger.info(f"  - Success rate: {import_stats['success_rate']:.1f}%")
            logger.info(f"  - Duration: {import_stats['duration_seconds']:.2f} seconds")
            logger.info(f"  - Rate: {import_stats['records_per_second']:.0f} records/second")
        
        # Demo 3: Database Analysis
        logger.info("\n=== Database Analysis Demo ===")
        logger.info("Running database health check...")
        health_check = run_database_health_check(db_path)
        
        if 'error' not in health_check:
            logger.info("Health Check Results:")
            logger.info(f"  - Database: {health_check['database_file']}")
            logger.info(f"  - Migration status: {health_check['migration_status']}")
            
            analysis = health_check.get('analysis', {})
            if 'schema_info' in analysis:
                schema = analysis['schema_info']
                logger.info(f"  - Tables: {len(schema.get('tables', []))}")
                logger.info(f"  - Indexes: {len(schema.get('indexes', []))}")
            
            if 'data_quality' in analysis:
                quality = analysis['data_quality']
                logger.info(f"  - Data quality issues: {len([k for k, v in quality.items() if isinstance(v, int) and v > 0])}")
        else:
            logger.error(f"Health check failed: {health_check['error']}")
        
        # Demo 4: Basic Database Operations
        logger.info("\n=== Database Operations Demo ===")
        logger.info("Testing basic database operations...")
        
        # Create a simple database manager for testing
        import sqlite3
        with sqlite3.connect(db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            # Test basic queries
            cursor.execute("SELECT COUNT(*) as count FROM sic_codes")
            total_sics = cursor.fetchone()['count']
            logger.info(f"  - Total SIC codes: {total_sics}")
            
            cursor.execute("SELECT COUNT(DISTINCT division_code) as count FROM sic_codes")
            divisions = cursor.fetchone()['count']
            logger.info(f"  - Unique divisions: {divisions}")
            
            # Sample some data
            cursor.execute("SELECT sic_code, sic_name FROM sic_codes ORDER BY RANDOM() LIMIT 3")
            samples = cursor.fetchall()
            logger.info("  - Sample SIC codes:")
            for sample in samples:
                logger.info(f"    - {sample['sic_code']}: {sample['sic_name']}")
        
        logger.info("\n" + "=" * 60)
        logger.info("Simple Database Demo completed successfully!")
        logger.info("All core database features are working properly.")
        
    except Exception as e:
        logger.error(f"Demo failed with error: {e}")
        raise

if __name__ == '__main__':
    main()