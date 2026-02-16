import csv
import logging
import sqlite3
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Iterator, List, Optional

from create_sic_table_db import SICDatabaseManager

logger = logging.getLogger(__name__)


class DatabaseManager:
    """Simple database manager wrapper for compatibility."""

    def __init__(self, db_path):
        """Initialize database manager with path."""
        self.sic_manager = SICDatabaseManager(db_path)

    def execute_with_retry(self, sql, params=None, fetch_one=False, fetch_all=False):
        """Execute SQL with optional fetch modes."""
        with sqlite3.connect(self.sic_manager.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            if params:
                cursor.execute(sql, params)
            else:
                cursor.execute(sql)

            if fetch_one:
                return cursor.fetchone()
            elif fetch_all:
                return cursor.fetchall()
            return cursor

    def execute_many_with_retry(self, sql, params_list):
        """Execute many SQL statements in batch."""
        with sqlite3.connect(self.sic_manager.db_path) as conn:
            cursor = conn.cursor()
            cursor.executemany(sql, params_list)
            conn.commit()

    def transaction(self):
        """Create a transaction context manager."""
        from contextlib import contextmanager

        @contextmanager
        def transaction_context():
            conn = sqlite3.connect(self.sic_manager.db_path)
            try:
                yield conn
                conn.commit()
            except Exception:
                conn.rollback()
                raise
            finally:
                conn.close()

        return transaction_context()

    def get_performance_stats(self):
        """Get performance statistics for database operations."""
        return {"operations": 0, "avg_duration": 0}


def get_database_manager(db_path="data/cache/sic_database.db"):
    """Get database manager instance."""
    return DatabaseManager(db_path)


def get_migration_runner(db_manager):
    """Get migration runner for database schema updates."""

    # Simple migration runner that does nothing since schema is already created
    class SimpleMigrationRunner:
        """Simple migration runner that does nothing since schema is already created."""

        def get_migration_status(self):
            """Get migration status."""
            return {"pending_count": 0}

        def migrate(self):
            """Run pending migrations."""
            return []

        def validate_migrations(self):
            """Validate migrations."""
            return []

    return SimpleMigrationRunner()


def setup_logging(log_file: str = "logs/sic_import.log"):
    """Setup logging with file and console handlers."""
    log_path = Path(log_file)
    log_path.parent.mkdir(parents=True, exist_ok=True)

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        handlers=[logging.FileHandler(log_path), logging.StreamHandler()],
    )
    return logging.getLogger(__name__)


@dataclass
class SICRecord:
    """Data class for SIC record validation and processing."""

    sic_code: str
    sic_name: str
    group_code: str
    group_name: str
    division_code: str
    division_name: str
    url: Optional[str]
    sic_description: str
    sic_examples: Optional[str]

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "SICRecord":
        """Create SICRecord from dictionary data."""
        return cls(
            sic_code=clean_data(data.get("sic_code", "")),
            sic_name=clean_data(data.get("sic_name", "")),
            group_code=clean_data(data.get("group_code", "")),
            group_name=clean_data(data.get("group_name", "")),
            division_code=clean_data(data.get("division_code", "")),
            division_name=clean_data(data.get("division_name", "")),
            url=clean_data(data.get("url")),
            sic_description=clean_data(data.get("sic_description", "")),
            sic_examples=clean_data(data.get("sic_examples")),
        )

    def to_tuple(self) -> tuple:
        """Convert to tuple for database insertion."""
        return (
            self.sic_code,
            self.sic_name,
            self.group_code,
            self.group_name,
            self.division_code,
            self.division_name,
            self.url,
            self.sic_description,
            self.sic_examples,
        )

    def validate(self) -> List[str]:
        """Validate the record and return list of validation errors."""
        errors = []

        if not validate_sic_code(self.sic_code):
            errors.append(f"Invalid SIC code format: {self.sic_code}")

        if not validate_group_code(self.group_code):
            errors.append(f"Invalid group code format: {self.group_code}")

        if not self.sic_name:
            errors.append("SIC name is required")

        if not self.sic_description:
            errors.append("SIC description is required")

        if not self.division_code or len(self.division_code) != 1:
            errors.append(f"Invalid division code: {self.division_code}")

        return errors


def clean_data(value: Any) -> Optional[str]:
    """Clean and standardize input data."""
    if value is None or value == "":
        return None
    return str(value).strip()


def validate_sic_code(code):
    """Validate SIC code format."""
    if not code or not isinstance(code, str) or not code.isdigit() or len(code) != 4:
        return False
    return True


def validate_group_code(code):
    """Validate group code format."""
    if not code or not isinstance(code, str) or not code.isdigit() or len(code) != 2:
        return False
    return True


def ensure_schema(db_manager: DatabaseManager) -> None:
    """Ensure database schema is up to date using migrations."""
    logger = logging.getLogger(__name__)
    migration_runner = get_migration_runner(db_manager)

    # Check current status
    status = migration_runner.get_migration_status()

    if status["pending_count"] > 0:
        logger.info(f"Applying {status['pending_count']} pending migrations")
        applied = migration_runner.migrate()
        logger.info(f"Applied migrations: {applied}")
    else:
        logger.info("Database schema is up to date")

    # Validate migrations
    issues = migration_runner.validate_migrations()
    if issues:
        logger.warning(f"Migration validation issues: {issues}")


def batch_process_csv(
    csv_file: str, batch_size: int = 1000
) -> Iterator[List[SICRecord]]:
    """Process CSV file in batches for efficient memory usage."""
    with open(csv_file, "r", encoding="utf-8") as file:
        csv_reader = csv.DictReader(file)
        batch = []

        for row in csv_reader:
            try:
                record = SICRecord.from_dict(row)
                batch.append(record)

                if len(batch) >= batch_size:
                    yield batch
                    batch = []
            except Exception as e:
                logger.warning(f"Error processing row: {e}")

        # Yield remaining records
        if batch:
            yield batch


class SICDataImporter:
    """High-performance SIC data importer with batching and validation."""

    def __init__(
        self,
        db_manager: Optional[DatabaseManager] = None,
        batch_size: int = 1000,
        validate_data: bool = True,
    ):
        self.db_manager = db_manager or get_database_manager()
        self.batch_size = batch_size
        self.validate_data = validate_data
        self.logger = logging.getLogger(__name__)

        # Statistics
        self.total_processed = 0
        self.successful_imports = 0
        self.validation_errors = 0
        self.database_errors = 0
        self.start_time = None

    def import_from_csv(
        self, csv_file: str, clear_existing: bool = False
    ) -> Dict[str, Any]:
        """Import SIC data from CSV file with optimized batch processing."""
        csv_path = Path(csv_file)
        if not csv_path.exists():
            raise FileNotFoundError(f"CSV file not found: {csv_file}")

        self.start_time = time.time()
        self.logger.info(f"Starting SIC data import from {csv_file}")

        try:
            # Ensure schema is up to date
            ensure_schema(self.db_manager)

            # Clear existing data if requested
            if clear_existing:
                self._clear_existing_data()

            # Process CSV in batches
            insert_sql = """
                INSERT OR REPLACE INTO sic_codes (
                    sic_code, sic_name, group_code, group_name, 
                    division_code, division_name, url, 
                    sic_description, sic_examples
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """

            for batch in batch_process_csv(str(csv_path), self.batch_size):
                self._process_batch(batch, insert_sql)

            # Log final statistics
            duration = time.time() - self.start_time
            stats = self._get_import_stats(duration)
            self._log_completion_stats(stats)

            # Verify import
            verification_stats = self._verify_import()
            stats.update(verification_stats)

            return stats

        except Exception as e:
            self.logger.error(f"Fatal error during import: {e}")
            raise

    def _clear_existing_data(self):
        """Clear existing SIC data."""
        self.logger.info("Clearing existing SIC data")
        with self.db_manager.transaction() as conn:
            conn.execute("DELETE FROM sic_codes")
            # Reset auto-increment if using INTEGER PRIMARY KEY
            conn.execute("DELETE FROM sqlite_sequence WHERE name='sic_codes'")

    def _process_batch(self, batch: List[SICRecord], insert_sql: str):
        """Process a batch of SIC records."""
        valid_records = []

        # Validate batch if validation is enabled
        if self.validate_data:
            for record in batch:
                self.total_processed += 1
                errors = record.validate()

                if errors:
                    self.validation_errors += 1
                    self.logger.warning(
                        f"Validation errors for SIC {record.sic_code}: {'; '.join(errors)}"
                    )
                else:
                    valid_records.append(record)
        else:
            valid_records = batch
            self.total_processed += len(batch)

        # Insert valid records in bulk
        if valid_records:
            try:
                record_tuples = [record.to_tuple() for record in valid_records]
                self.db_manager.execute_many_with_retry(insert_sql, record_tuples)
                self.successful_imports += len(valid_records)

                if len(valid_records) == self.batch_size:
                    self.logger.info(
                        f"Processed batch: {self.successful_imports}/{self.total_processed} "
                        f"({self.successful_imports/self.total_processed*100:.1f}% success rate)"
                    )

            except Exception as e:
                self.database_errors += len(valid_records)
                self.logger.error(f"Database error processing batch: {e}")

                # Try individual inserts for better error reporting
                self._process_individual_records(valid_records, insert_sql)

    def _process_individual_records(self, records: List[SICRecord], insert_sql: str):
        """Process records individually when batch insert fails."""
        for record in records:
            try:
                self.db_manager.execute_with_retry(insert_sql, record.to_tuple())
                self.successful_imports += 1
            except Exception as e:
                self.database_errors += 1
                self.logger.error(f"Error inserting SIC {record.sic_code}: {e}")

    def _get_import_stats(self, duration: float) -> Dict[str, Any]:
        """Get import statistics."""
        return {
            "total_processed": self.total_processed,
            "successful_imports": self.successful_imports,
            "validation_errors": self.validation_errors,
            "database_errors": self.database_errors,
            "duration_seconds": duration,
            "records_per_second": (
                self.total_processed / duration if duration > 0 else 0
            ),
            "success_rate": (
                self.successful_imports / self.total_processed * 100
                if self.total_processed > 0
                else 0
            ),
        }

    def _log_completion_stats(self, stats: Dict[str, Any]):
        """Log completion statistics."""
        self.logger.info("Import completed:")
        self.logger.info(f"  Total processed: {stats['total_processed']}")
        self.logger.info(f"  Successful imports: {stats['successful_imports']}")
        self.logger.info(f"  Validation errors: {stats['validation_errors']}")
        self.logger.info(f"  Database errors: {stats['database_errors']}")
        self.logger.info(f"  Duration: {stats['duration_seconds']:.2f} seconds")
        self.logger.info(f"  Rate: {stats['records_per_second']:.1f} records/second")
        self.logger.info(f"  Success rate: {stats['success_rate']:.1f}%")

    def _verify_import(self) -> Dict[str, Any]:
        """Verify the import by checking database contents."""
        verification_sql = """
            SELECT 
                COUNT(*) as total_records,
                COUNT(DISTINCT division_code) as divisions,
                COUNT(DISTINCT group_code) as groups,
                MIN(sic_code) as min_sic,
                MAX(sic_code) as max_sic
            FROM sic_codes
        """

        result = self.db_manager.execute_with_retry(verification_sql, fetch_one=True)

        # Get sample records
        sample_sql = """
            SELECT sic_code, sic_name, group_code, division_code 
            FROM sic_codes 
            ORDER BY RANDOM()
            LIMIT 5
        """
        sample_records = self.db_manager.execute_with_retry(sample_sql, fetch_all=True)

        verification_stats = {
            "verification": {
                "total_records_in_db": result["total_records"],
                "unique_divisions": result["divisions"],
                "unique_groups": result["groups"],
                "sic_code_range": f"{result['min_sic']}-{result['max_sic']}",
                "sample_records": [dict(row) for row in sample_records],
            }
        }

        self.logger.info(f"Verification: {result['total_records']} records in database")
        self.logger.info(
            f"Sample records: {[row['sic_code'] for row in sample_records]}"
        )

        return verification_stats


def import_sic_data(
    csv_file: str = "data/raw/compiled_sic_manual.csv",
    db_file: str = "data/cache/sic_database.db",
    batch_size: int = 1000,
    clear_existing: bool = False,
    validate_data: bool = True,
) -> Dict[str, Any]:
    """Import SIC data with optimized performance and comprehensive logging."""
    logger = setup_logging()

    try:
        # Create database manager
        db_manager = get_database_manager(db_file)

        # Create and run importer
        importer = SICDataImporter(
            db_manager=db_manager, batch_size=batch_size, validate_data=validate_data
        )

        stats = importer.import_from_csv(csv_file, clear_existing=clear_existing)

        # Log performance statistics from database manager
        perf_stats = db_manager.get_performance_stats()
        logger.info(f"Database performance: {perf_stats}")

        return stats

    except Exception as e:
        logger.error(f"Import failed: {e}")
        raise


if __name__ == "__main__":
    import argparse
    import sys

    parser = argparse.ArgumentParser(description="Import SIC data from CSV file")
    parser.add_argument(
        "--csv-file",
        default="data/raw/compiled_sic_manual.csv",
        help="Path to CSV file containing SIC data",
    )
    parser.add_argument(
        "--db-file",
        default="data/cache/sic_database.db",
        help="Path to SQLite database file",
    )
    parser.add_argument(
        "--batch-size", type=int, default=1000, help="Batch size for bulk operations"
    )
    parser.add_argument(
        "--clear-existing",
        action="store_true",
        help="Clear existing data before import",
    )
    parser.add_argument(
        "--no-validation",
        action="store_true",
        help="Skip data validation for faster import",
    )
    parser.add_argument(
        "--verbose", "-v", action="store_true", help="Enable verbose logging"
    )

    args = parser.parse_args()

    # Setup logging level
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)

    try:
        stats = import_sic_data(
            csv_file=args.csv_file,
            db_file=args.db_file,
            batch_size=args.batch_size,
            clear_existing=args.clear_existing,
            validate_data=not args.no_validation,
        )

        print("\nImport completed successfully!")
        print(f"Records processed: {stats['total_processed']}")
        print(f"Records imported: {stats['successful_imports']}")
        print(f"Success rate: {stats['success_rate']:.1f}%")
        print(f"Duration: {stats['duration_seconds']:.2f} seconds")

        if "verification" in stats:
            print(
                f"Database contains: {stats['verification']['total_records_in_db']} records"
            )

    except Exception as e:
        print(f"Import failed: {e}", file=sys.stderr)
        sys.exit(1)
