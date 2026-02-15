"""SIC Database Creation Module

This module handles the creation and initialization of the SIC (Standard Industrial Classification)
database schema using SQLite.
"""

import sqlite3
import csv
import logging
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)


class SICDatabaseManager:
    """Manages SIC database creation and schema initialization."""

    def __init__(self, db_path: str = "data/cache/sic_database.db"):
        """Initialize the SIC database manager.

        Args:
            db_path: Path to the SQLite database file
        """
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)

    def create_database_schema(self) -> None:
        """Create the SIC database schema with proper tables and indexes."""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()

                # Create the main SIC codes table
                cursor.execute(
                    """
                    CREATE TABLE IF NOT EXISTS sic_codes (
                        sic_code TEXT PRIMARY KEY CHECK(LENGTH(sic_code) = 4 AND sic_code GLOB '[0-9][0-9][0-9][0-9]'),
                        sic_name TEXT NOT NULL,
                        group_code INTEGER,
                        group_name TEXT,
                        division_code TEXT,
                        division_name TEXT,
                        url TEXT,
                        sic_description TEXT,
                        sic_examples TEXT,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                """
                )

                # Create performance indexes
                cursor.execute(
                    "CREATE INDEX IF NOT EXISTS idx_group_code ON sic_codes(group_code)"
                )
                cursor.execute(
                    "CREATE INDEX IF NOT EXISTS idx_division_code ON sic_codes(division_code)"
                )
                cursor.execute(
                    "CREATE INDEX IF NOT EXISTS idx_sic_name ON sic_codes(sic_name)"
                )

                # Create companies table for tracking company-SIC relationships
                cursor.execute(
                    """
                    CREATE TABLE IF NOT EXISTS companies (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        cik TEXT UNIQUE,
                        company_name TEXT NOT NULL,
                        ticker TEXT,
                        sic_code INTEGER,
                        exchange TEXT,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        FOREIGN KEY (sic_code) REFERENCES sic_codes (sic_code)
                    )
                """
                )

                # Create indexes for companies table
                cursor.execute(
                    "CREATE INDEX IF NOT EXISTS idx_companies_cik ON companies(cik)"
                )
                cursor.execute(
                    "CREATE INDEX IF NOT EXISTS idx_companies_ticker ON companies(ticker)"
                )
                cursor.execute(
                    "CREATE INDEX IF NOT EXISTS idx_companies_sic ON companies(sic_code)"
                )

                conn.commit()
                logger.info(f"Database schema created successfully at {self.db_path}")

        except sqlite3.Error as e:
            logger.error(f"Error creating database schema: {e}")
            raise

    def import_sic_data(self, csv_file: str) -> int:
        """Import SIC data from CSV file into the database.

        Args:
            csv_file: Path to the CSV file containing SIC data

        Returns:
            Number of records imported
        """
        csv_path = Path(csv_file)
        if not csv_path.exists():
            raise FileNotFoundError(f"CSV file not found: {csv_file}")

        imported_count = 0
        error_count = 0

        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()

                with open(csv_path, "r", encoding="utf-8") as file:
                    csv_reader = csv.DictReader(file)

                    insert_sql = """
                        INSERT OR REPLACE INTO sic_codes (
                            sic_code, sic_name, group_code, group_name, 
                            division_code, division_name, url, 
                            sic_description, sic_examples
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """

                    for row in csv_reader:
                        try:
                            # Ensure SIC code is 4 digits with leading zeros
                            sic_code = str(row["sic_code"]).zfill(4)

                            values = (
                                sic_code,
                                row["sic_name"],
                                int(row["group_code"]) if row["group_code"] else None,
                                row["group_name"],
                                row["division_code"],
                                row["division_name"],
                                row["url"],
                                row["sic_description"],
                                row["sic_examples"],
                            )

                            cursor.execute(insert_sql, values)
                            imported_count += 1

                        except (ValueError, KeyError, sqlite3.Error) as e:
                            error_count += 1
                            logger.warning(
                                f"Error importing SIC code {row.get('sic_code', 'unknown')}: {e}"
                            )

                conn.commit()
                logger.info(
                    f"Imported {imported_count} SIC codes, {error_count} errors"
                )

        except Exception as e:
            logger.error(f"Error importing SIC data: {e}")
            raise

        return imported_count

    def get_database_stats(self) -> dict:
        """Get statistics about the database contents.

        Returns:
            Dictionary containing database statistics
        """
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()

                cursor.execute("SELECT COUNT(*) FROM sic_codes")
                sic_count = cursor.fetchone()[0]

                cursor.execute("SELECT COUNT(*) FROM companies")
                company_count = cursor.fetchone()[0]

                return {
                    "sic_codes": sic_count,
                    "companies": company_count,
                    "database_path": str(self.db_path),
                }

        except sqlite3.Error as e:
            logger.error(f"Error getting database stats: {e}")
            return {}


def create_sic_database(
    csv_file: Optional[str] = None, db_path: str = "data/cache/sic_database.db"
) -> SICDatabaseManager:
    """Create and initialize the SIC database.

    Args:
        csv_file: Optional path to CSV file to import
        db_path: Path for the database file

    Returns:
        SICDatabaseManager instance
    """
    manager = SICDatabaseManager(db_path)
    manager.create_database_schema()

    if csv_file:
        manager.import_sic_data(csv_file)

    return manager


if __name__ == "__main__":
    import sys
    import argparse

    # Configure logging
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    )

    parser = argparse.ArgumentParser(description="Create and initialize SIC database")
    parser.add_argument(
        "--csv-file",
        default="data/raw/compiled_sic_manual.csv",
        help="Path to CSV file containing SIC data",
    )
    parser.add_argument(
        "--db-path",
        default="data/cache/sic_database.db",
        help="Path for the database file",
    )
    parser.add_argument(
        "--schema-only",
        action="store_true",
        help="Create schema only, do not import data",
    )

    args = parser.parse_args()

    try:
        if args.schema_only:
            manager = SICDatabaseManager(args.db_path)
            manager.create_database_schema()
            print(f"Database schema created at {args.db_path}")
        else:
            manager = create_sic_database(args.csv_file, args.db_path)
            stats = manager.get_database_stats()
            print("Database created successfully:")
            print(f"  - SIC codes: {stats['sic_codes']}")
            print(f"  - Companies: {stats['companies']}")
            print(f"  - Location: {stats['database_path']}")

    except Exception as e:
        logger.error(f"Failed to create database: {e}")
        sys.exit(1)
