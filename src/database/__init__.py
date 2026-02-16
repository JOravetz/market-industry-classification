"""
Database Module

Contains modules for database operations, SIC code storage,
and data import/export functionality with optimized connection pooling,
transaction management, and performance monitoring.
"""

from .connection_manager import (
    ConnectionPool,
    DatabaseManager,
    close_database_manager,
    get_database_manager,
)
from .create_sic_table_db import SICDatabaseManager, create_sic_database
from .database_utils import DatabaseMaintenanceManager
from .extract_sic_data import Company, SICCode, SICDataExtractor, extract_sic_summary
from .import_sic_data import (
    SICDataImporter,
    SICRecord,
    clean_data,
    import_sic_data,
    validate_group_code,
    validate_sic_code,
)
from .migrations import (
    Migration,
    MigrationRunner,
    PythonMigration,
    SQLMigration,
    create_initial_migrations,
    get_migration_runner,
)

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
