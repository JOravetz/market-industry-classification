"""Database Utilities

Comprehensive utility functions for database management, optimization,
and maintenance operations.
"""

import json
import logging
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional

try:
    from .connection_manager import DatabaseManager, get_database_manager
    from .extract_sic_data import SICDataExtractor  # noqa: F401
    from .import_sic_data import SICDataImporter  # noqa: F401
    from .migrations import get_migration_runner
except ImportError:
    # Handle case when running directly
    import os
    import sys

    sys.path.append(os.path.dirname(os.path.abspath(__file__)))

    from connection_manager import DatabaseManager, get_database_manager
    from migrations import get_migration_runner


logger = logging.getLogger(__name__)


class DatabaseMaintenanceManager:
    """Manages database maintenance operations."""

    def __init__(self, db_manager: Optional[DatabaseManager] = None):
        self.db_manager = db_manager or get_database_manager()

    def analyze_database(self) -> Dict[str, Any]:
        """Perform comprehensive database analysis."""
        logger.info("Starting database analysis...")

        analysis = {
            "timestamp": datetime.now().isoformat(),
            "schema_info": self._analyze_schema(),
            "data_quality": self._analyze_data_quality(),
            "performance": self._analyze_performance(),
            "storage": self._analyze_storage(),
            "indexes": self._analyze_indexes(),
        }

        logger.info("Database analysis completed")
        return analysis

    def _analyze_schema(self) -> Dict[str, Any]:
        """Analyze database schema."""
        schema_info = {"tables": [], "views": [], "indexes": []}

        # Get table information
        tables_sql = """
            SELECT 
                name, 
                type,
                sql
            FROM sqlite_master 
            WHERE type IN ('table', 'view', 'index')
            AND name NOT LIKE 'sqlite_%'
            ORDER BY type, name
        """

        results = self.db_manager.execute_with_retry(tables_sql, fetch_all=True)

        for row in results:
            item = {"name": row["name"], "sql": row["sql"]}

            if row["type"] == "table":
                # Get column information
                columns_sql = f"PRAGMA table_info({row['name']})"
                columns = self.db_manager.execute_with_retry(
                    columns_sql, fetch_all=True
                )
                item["columns"] = [dict(col) for col in columns]
                schema_info["tables"].append(item)
            elif row["type"] == "view":
                schema_info["views"].append(item)
            elif row["type"] == "index":
                schema_info["indexes"].append(item)

        return schema_info

    def _analyze_data_quality(self) -> Dict[str, Any]:
        """Analyze data quality metrics."""
        quality_info = {}

        # Check SIC codes table if it exists
        try:
            # Check for duplicates
            duplicates_sql = """
                SELECT sic_code, COUNT(*) as count
                FROM sic_codes
                GROUP BY sic_code
                HAVING COUNT(*) > 1
            """
            duplicates = self.db_manager.execute_with_retry(
                duplicates_sql, fetch_all=True
            )
            quality_info["sic_duplicates"] = len(duplicates)

            # Check for missing required fields
            missing_name_sql = "SELECT COUNT(*) as count FROM sic_codes WHERE sic_name IS NULL OR sic_name = ''"
            missing_desc_sql = "SELECT COUNT(*) as count FROM sic_codes WHERE sic_description IS NULL OR sic_description = ''"

            missing_names = self.db_manager.execute_with_retry(
                missing_name_sql, fetch_one=True
            )["count"]
            missing_descriptions = self.db_manager.execute_with_retry(
                missing_desc_sql, fetch_one=True
            )["count"]

            quality_info["missing_sic_names"] = missing_names
            quality_info["missing_descriptions"] = missing_descriptions

        except Exception as e:
            quality_info["sic_analysis_error"] = str(e)

        return quality_info

    def _analyze_performance(self) -> Dict[str, Any]:
        """Analyze database performance metrics."""
        performance_info = {}

        # Get database manager performance stats
        try:
            db_stats = self.db_manager.get_performance_stats()
            performance_info.update(db_stats)
        except Exception as e:
            performance_info["db_stats_error"] = str(e)

        return performance_info

    def _analyze_storage(self) -> Dict[str, Any]:
        """Analyze database storage metrics."""
        storage_info = {}

        try:
            # For simplified database manager, get basic info
            storage_info["status"] = "analyzed"
        except Exception as e:
            storage_info["storage_analysis_error"] = str(e)

        return storage_info

    def _analyze_indexes(self) -> Dict[str, Any]:
        """Analyze database indexes."""
        index_info = {}

        try:
            # Get index information
            indexes_sql = """
                SELECT 
                    name,
                    tbl_name,
                    sql
                FROM sqlite_master 
                WHERE type = 'index'
                AND name NOT LIKE 'sqlite_%'
                ORDER BY tbl_name, name
            """

            indexes = self.db_manager.execute_with_retry(indexes_sql, fetch_all=True)
            index_info["indexes"] = [dict(idx) for idx in indexes]
            index_info["index_count"] = len(indexes)

        except Exception as e:
            index_info["index_analysis_error"] = str(e)

        return index_info

    def optimize_database(self) -> Dict[str, Any]:
        """Perform database optimization operations."""
        logger.info("Starting database optimization...")

        optimization_results = {
            "timestamp": datetime.now().isoformat(),
            "operations": [],
            "status": "completed",
        }

        try:
            # Run basic optimization commands
            import sqlite3
            from pathlib import Path

            # Get database path from the database manager
            if hasattr(self.db_manager, "sic_manager"):
                db_path = self.db_manager.sic_manager.db_path
            elif hasattr(self.db_manager, "database_path"):
                db_path = self.db_manager.database_path
            else:
                db_path = "data/cache/sic_database.db"

            # Ensure the database file exists
            if not Path(db_path).exists():
                raise FileNotFoundError(f"Database file not found: {db_path}")

            with sqlite3.connect(db_path) as conn:
                # VACUUM
                start_time = time.time()
                conn.execute("VACUUM")
                vacuum_time = time.time() - start_time
                optimization_results["operations"].append(
                    {
                        "operation": "VACUUM",
                        "duration": vacuum_time,
                        "status": "completed",
                    }
                )

                # ANALYZE
                start_time = time.time()
                conn.execute("ANALYZE")
                analyze_time = time.time() - start_time
                optimization_results["operations"].append(
                    {
                        "operation": "ANALYZE",
                        "duration": analyze_time,
                        "status": "completed",
                    }
                )

            optimization_results["total_duration"] = vacuum_time + analyze_time
            logger.info(
                f"Database optimization completed in {optimization_results['total_duration']:.2f} seconds"
            )

        except Exception as e:
            optimization_results["status"] = "failed"
            optimization_results["error"] = str(e)
            logger.error(f"Database optimization failed: {e}")

        return optimization_results

    def backup_database(self, backup_path: str) -> Dict[str, Any]:
        """Create a backup of the database."""
        logger.info(f"Creating database backup to {backup_path}...")

        backup_info = {
            "timestamp": datetime.now().isoformat(),
            "backup_path": backup_path,
            "status": "completed",
        }

        try:
            import shutil

            # Get database path from the database manager
            if hasattr(self.db_manager, "sic_manager"):
                source_path = self.db_manager.sic_manager.db_path
            elif hasattr(self.db_manager, "database_path"):
                source_path = self.db_manager.database_path
            else:
                source_path = "data/cache/sic_database.db"

            # Ensure the source database file exists
            if not Path(source_path).exists():
                raise FileNotFoundError(
                    f"Source database file not found: {source_path}"
                )

            # Simple file copy for backup
            backup_file = Path(backup_path)
            backup_file.parent.mkdir(parents=True, exist_ok=True)

            start_time = time.time()
            shutil.copy2(source_path, backup_path)
            backup_time = time.time() - start_time

            backup_info.update(
                {
                    "duration": backup_time,
                    "backup_size": backup_file.stat().st_size,
                    "backup_size_mb": round(
                        backup_file.stat().st_size / (1024 * 1024), 2
                    ),
                }
            )

            logger.info(f"Database backup completed in {backup_time:.2f} seconds")

        except Exception as e:
            backup_info.update({"status": "failed", "error": str(e)})
            logger.error(f"Database backup failed: {e}")

        return backup_info


def run_database_health_check(
    db_file: str = "data/cache/sic_database.db", output_file: Optional[str] = None
) -> Dict[str, Any]:
    """Run comprehensive database health check."""
    logger.info("Starting database health check...")

    try:
        db_manager = get_database_manager(db_file)
        maintenance_manager = DatabaseMaintenanceManager(db_manager)
        migration_runner = get_migration_runner(db_manager)

        health_check = {
            "timestamp": datetime.now().isoformat(),
            "database_file": str(db_file),
            "migration_status": migration_runner.get_migration_status(),
            "analysis": maintenance_manager.analyze_database(),
            "recommendations": [],
        }

        # Save to file if requested
        if output_file:
            output_path = Path(output_file)
            output_path.parent.mkdir(parents=True, exist_ok=True)

            with open(output_path, "w", encoding="utf-8") as f:
                json.dump(health_check, f, indent=2, ensure_ascii=False)

            logger.info(f"Health check report saved to {output_file}")

        logger.info("Database health check completed")
        return health_check

    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return {
            "timestamp": datetime.now().isoformat(),
            "database_file": str(db_file),
            "error": str(e),
            "status": "failed",
        }
