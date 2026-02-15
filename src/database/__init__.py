"""
Database Module

Contains modules for database operations, SIC code storage,
and data import/export functionality with optimized connection pooling,
transaction management, and performance monitoring.
"""

from .connection_manager import (
    DatabaseManager,
    ConnectionPool,
    get_database_manager,
    close_database_manager,
)

from .migrations import (
    Migration,
    SQLMigration,
    PythonMigration,
    MigrationRunner,
    get_migration_runner,
    create_initial_migrations,
)

from .import_sic_data import (
    SICRecord,
    SICDataImporter,
    import_sic_data,
    clean_data,
    validate_sic_code,
    validate_group_code,
)

from .extract_sic_data import SICCode, Company, SICDataExtractor, extract_sic_summary

from .create_sic_table_db import SICDatabaseManager, create_sic_database

from .database_utils import DatabaseMaintenanceManager

__all__ = [
    # Connection management
    "DatabaseManager",
    "ConnectionPool",
    "get_database_manager",
    "close_database_manager",
    # Migrations
    "Migration",
    "SQLMigration",
    "PythonMigration",
    "MigrationRunner",
    "get_migration_runner",
    "create_initial_migrations",
    # Data import
    "SICRecord",
    "SICDataImporter",
    "import_sic_data",
    "clean_data",
    "validate_sic_code",
    "validate_group_code",
    # Data extraction
    "SICCode",
    "Company",
    "SICDataExtractor",
    "extract_sic_summary",
    # Database creation
    "SICDatabaseManager",
    "create_sic_database",
    # Database utilities
    "DatabaseMaintenanceManager",
]
