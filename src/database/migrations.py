"""Database Migration Framework

This module provides a robust migration system for managing database schema changes
and data transformations over time.
"""

import logging
import os
import re
import sys
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Callable, Dict, List, Optional

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from connection_manager import DatabaseManager, get_database_manager

logger = logging.getLogger(__name__)


@dataclass
class MigrationInfo:
    """Information about a database migration."""

    version: str
    name: str
    description: str
    applied_at: Optional[datetime] = None
    checksum: Optional[str] = None


class Migration(ABC):
    """Abstract base class for database migrations."""

    def __init__(self, version: str, name: str, description: str):
        self.version = version
        self.name = name
        self.description = description

    @abstractmethod
    def up(self, db_manager: DatabaseManager) -> None:
        """Apply the migration."""
        pass

    @abstractmethod
    def down(self, db_manager: DatabaseManager) -> None:
        """Rollback the migration."""
        pass

    def get_checksum(self) -> str:
        """Generate checksum for migration validation."""
        import hashlib

        content = f"{self.version}{self.name}{self.description}"
        return hashlib.md5(content.encode(), usedforsecurity=False).hexdigest()


class SQLMigration(Migration):
    """Migration that executes SQL statements."""

    def __init__(
        self, version: str, name: str, description: str, up_sql: str, down_sql: str
    ):
        super().__init__(version, name, description)
        self.up_sql = up_sql
        self.down_sql = down_sql

    def up(self, db_manager: DatabaseManager) -> None:
        """Execute the up SQL statements."""
        statements = self._split_sql(self.up_sql)
        with db_manager.transaction() as conn:
            for statement in statements:
                if statement.strip():
                    conn.execute(statement)

    def down(self, db_manager: DatabaseManager) -> None:
        """Execute the down SQL statements."""
        statements = self._split_sql(self.down_sql)
        with db_manager.transaction() as conn:
            for statement in statements:
                if statement.strip():
                    conn.execute(statement)

    def _split_sql(self, sql: str) -> List[str]:
        """Split SQL into individual statements."""
        # Simple split on semicolon (can be enhanced for more complex cases)
        statements = [s.strip() for s in sql.split(";") if s.strip()]
        return statements


class PythonMigration(Migration):
    """Migration that executes Python functions."""

    def __init__(
        self,
        version: str,
        name: str,
        description: str,
        up_func: Callable[[DatabaseManager], None],
        down_func: Callable[[DatabaseManager], None],
    ):
        super().__init__(version, name, description)
        self.up_func = up_func
        self.down_func = down_func

    def up(self, db_manager: DatabaseManager) -> None:
        """Execute the up function."""
        self.up_func(db_manager)

    def down(self, db_manager: DatabaseManager) -> None:
        """Execute the down function."""
        self.down_func(db_manager)


class MigrationRunner:
    """Manages and executes database migrations."""

    def __init__(self, db_manager: Optional[DatabaseManager] = None):
        self.db_manager = db_manager or get_database_manager()
        self.migrations: List[Migration] = []
        self._ensure_migration_table()

    def _ensure_migration_table(self):
        """Create the migration tracking table if it doesn't exist."""
        create_table_sql = """
            CREATE TABLE IF NOT EXISTS migrations (
                version TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                description TEXT NOT NULL,
                applied_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                checksum TEXT NOT NULL
            )
        """

        create_index_sql = """
            CREATE INDEX IF NOT EXISTS idx_migrations_applied_at ON migrations(applied_at)
        """

        with self.db_manager.transaction() as conn:
            conn.execute(create_table_sql)
            conn.execute(create_index_sql)

    def add_migration(self, migration: Migration):
        """Add a migration to the runner."""
        self.migrations.append(migration)
        # Sort migrations by version
        self.migrations.sort(key=lambda m: self._parse_version(m.version))

    def _parse_version(self, version: str) -> tuple:
        """Parse version string into comparable tuple."""
        # Handle versions like "1.0.0", "001", "20240101_001", etc.
        parts = re.findall(r"\d+", version)
        return tuple(int(part) for part in parts)

    def get_applied_migrations(self) -> List[MigrationInfo]:
        """Get list of applied migrations."""
        sql = """
            SELECT version, name, description, applied_at, checksum
            FROM migrations
            ORDER BY applied_at
        """

        result = self.db_manager.execute_with_retry(sql, fetch_all=True)
        applied = []

        for row in result:
            applied.append(
                MigrationInfo(
                    version=row["version"],
                    name=row["name"],
                    description=row["description"],
                    applied_at=(
                        datetime.fromisoformat(row["applied_at"])
                        if row["applied_at"]
                        else None
                    ),
                    checksum=row["checksum"],
                )
            )

        return applied

    def get_pending_migrations(self) -> List[Migration]:
        """Get list of pending migrations."""
        applied_versions = {m.version for m in self.get_applied_migrations()}
        return [m for m in self.migrations if m.version not in applied_versions]

    def migrate(self, target_version: Optional[str] = None) -> List[str]:
        """Run migrations up to target version (or all if None)."""
        pending = self.get_pending_migrations()
        applied_versions = []

        for migration in pending:
            if target_version and self._parse_version(
                migration.version
            ) > self._parse_version(target_version):
                break

            logger.info(f"Applying migration {migration.version}: {migration.name}")

            try:
                # Apply the migration
                migration.up(self.db_manager)

                # Record the migration
                self._record_migration(migration)
                applied_versions.append(migration.version)

                logger.info(f"Successfully applied migration {migration.version}")

            except Exception as e:
                logger.error(f"Failed to apply migration {migration.version}: {e}")
                raise

        return applied_versions

    def rollback(self, target_version: str) -> List[str]:
        """Rollback migrations to target version."""
        applied = self.get_applied_migrations()
        target_parsed = self._parse_version(target_version)

        # Find migrations to rollback (in reverse order)
        to_rollback = []
        for migration_info in reversed(applied):
            if self._parse_version(migration_info.version) > target_parsed:
                # Find the corresponding migration object
                migration_obj = next(
                    (m for m in self.migrations if m.version == migration_info.version),
                    None,
                )
                if migration_obj:
                    to_rollback.append((migration_info, migration_obj))

        rolled_back = []
        for migration_info, migration_obj in to_rollback:
            logger.info(
                f"Rolling back migration {migration_info.version}: {migration_info.name}"
            )

            try:
                # Rollback the migration
                migration_obj.down(self.db_manager)

                # Remove from migration table
                self._unrecord_migration(migration_info.version)
                rolled_back.append(migration_info.version)

                logger.info(
                    f"Successfully rolled back migration {migration_info.version}"
                )

            except Exception as e:
                logger.error(
                    f"Failed to rollback migration {migration_info.version}: {e}"
                )
                raise

        return rolled_back

    def _record_migration(self, migration: Migration):
        """Record a migration as applied."""
        sql = """
            INSERT INTO migrations (version, name, description, checksum)
            VALUES (?, ?, ?, ?)
        """

        self.db_manager.execute_with_retry(
            sql,
            (
                migration.version,
                migration.name,
                migration.description,
                migration.get_checksum(),
            ),
        )

    def _unrecord_migration(self, version: str):
        """Remove a migration record."""
        sql = "DELETE FROM migrations WHERE version = ?"
        self.db_manager.execute_with_retry(sql, (version,))

    def validate_migrations(self) -> List[str]:
        """Validate applied migrations against current migration definitions."""
        issues = []
        applied = {m.version: m for m in self.get_applied_migrations()}

        for migration in self.migrations:
            if migration.version in applied:
                applied_migration = applied[migration.version]
                current_checksum = migration.get_checksum()

                if applied_migration.checksum != current_checksum:
                    issues.append(
                        f"Migration {migration.version} checksum mismatch: "
                        f"applied={applied_migration.checksum}, current={current_checksum}"
                    )

        return issues

    def get_migration_status(self) -> Dict[str, Any]:
        """Get comprehensive migration status."""
        applied = self.get_applied_migrations()
        pending = self.get_pending_migrations()
        issues = self.validate_migrations()

        return {
            "total_migrations": len(self.migrations),
            "applied_count": len(applied),
            "pending_count": len(pending),
            "last_applied": applied[-1].version if applied else None,
            "next_pending": pending[0].version if pending else None,
            "validation_issues": issues,
            "applied_migrations": [
                {
                    "version": m.version,
                    "name": m.name,
                    "applied_at": m.applied_at.isoformat() if m.applied_at else None,
                }
                for m in applied
            ],
            "pending_migrations": [
                {"version": m.version, "name": m.name, "description": m.description}
                for m in pending
            ],
        }


# Pre-defined migrations for the SIC database
def create_initial_migrations() -> List[Migration]:
    """Create the initial set of migrations for the SIC database."""
    migrations = []

    # Migration 001: Initial schema
    initial_schema_up = """
        CREATE TABLE IF NOT EXISTS sic_codes (
            sic_code TEXT PRIMARY KEY CHECK (LENGTH(sic_code) = 4 AND sic_code GLOB '[0-9][0-9][0-9][0-9]'),
            sic_name TEXT NOT NULL,
            group_code TEXT NOT NULL CHECK (LENGTH(group_code) = 2 AND group_code GLOB '[0-9][0-9]'),
            group_name TEXT NOT NULL,
            division_code CHAR(1) NOT NULL,
            division_name TEXT NOT NULL,
            url TEXT CHECK (url LIKE 'https://%'),
            sic_description TEXT NOT NULL,
            sic_examples TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        
        CREATE INDEX IF NOT EXISTS idx_group_code ON sic_codes(group_code);
        CREATE INDEX IF NOT EXISTS idx_division_code ON sic_codes(division_code);
        CREATE INDEX IF NOT EXISTS idx_sic_name ON sic_codes(sic_name COLLATE NOCASE);
    """

    initial_schema_down = """
        DROP INDEX IF EXISTS idx_sic_name;
        DROP INDEX IF EXISTS idx_division_code;
        DROP INDEX IF EXISTS idx_group_code;
        DROP TABLE IF EXISTS sic_codes;
    """

    migrations.append(
        SQLMigration(
            version="001",
            name="initial_schema",
            description="Create initial SIC codes table and indexes",
            up_sql=initial_schema_up,
            down_sql=initial_schema_down,
        )
    )

    # Migration 002: Add companies table
    companies_table_up = """
        CREATE TABLE IF NOT EXISTS companies (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            cik TEXT UNIQUE,
            company_name TEXT NOT NULL,
            ticker TEXT,
            sic_code TEXT,
            exchange TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (sic_code) REFERENCES sic_codes (sic_code)
        );
        
        CREATE INDEX IF NOT EXISTS idx_companies_cik ON companies(cik);
        CREATE INDEX IF NOT EXISTS idx_companies_ticker ON companies(ticker);
        CREATE INDEX IF NOT EXISTS idx_companies_sic ON companies(sic_code);
        CREATE INDEX IF NOT EXISTS idx_companies_name ON companies(company_name COLLATE NOCASE);
    """

    companies_table_down = """
        DROP INDEX IF EXISTS idx_companies_name;
        DROP INDEX IF EXISTS idx_companies_sic;
        DROP INDEX IF EXISTS idx_companies_ticker;
        DROP INDEX IF EXISTS idx_companies_cik;
        DROP TABLE IF EXISTS companies;
    """

    migrations.append(
        SQLMigration(
            version="002",
            name="companies_table",
            description="Add companies table with SIC code relationships",
            up_sql=companies_table_up,
            down_sql=companies_table_down,
        )
    )

    # Migration 003: Add views
    views_up = """
        CREATE VIEW IF NOT EXISTS sic_hierarchy AS
        SELECT 
            sic_code,
            sic_name,
            group_code,
            group_name,
            division_code,
            division_name
        FROM sic_codes
        ORDER BY division_code, group_code, sic_code;
        
        CREATE VIEW IF NOT EXISTS company_sic_view AS
        SELECT 
            c.id,
            c.cik,
            c.company_name,
            c.ticker,
            c.exchange,
            s.sic_code,
            s.sic_name,
            s.group_code,
            s.group_name,
            s.division_code,
            s.division_name
        FROM companies c
        LEFT JOIN sic_codes s ON c.sic_code = s.sic_code;
    """

    views_down = """
        DROP VIEW IF EXISTS company_sic_view;
        DROP VIEW IF EXISTS sic_hierarchy;
    """

    migrations.append(
        SQLMigration(
            version="003",
            name="database_views",
            description="Add helpful database views for reporting",
            up_sql=views_up,
            down_sql=views_down,
        )
    )

    return migrations


def get_migration_runner(
    db_manager: Optional[DatabaseManager] = None,
) -> MigrationRunner:
    """Get a configured migration runner with all migrations."""
    runner = MigrationRunner(db_manager)

    # Add all initial migrations
    for migration in create_initial_migrations():
        runner.add_migration(migration)

    return runner
