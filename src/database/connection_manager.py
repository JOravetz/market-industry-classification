"""Database Connection Manager with Connection Pooling

This module provides a robust database connection manager with connection pooling,
retry logic, transaction management, and performance monitoring for SQLite operations.
"""

import logging
import queue
import sqlite3
import threading
import time
import weakref
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

logger = logging.getLogger(__name__)


@dataclass
class ConnectionStats:
    """Statistics for database connections."""

    created: int = 0
    active: int = 0
    idle: int = 0
    total_queries: int = 0
    total_time: float = 0.0
    avg_query_time: float = 0.0
    errors: int = 0
    last_error: Optional[str] = None
    total_connections: int = 0
    idle_connections: int = 0
    failed_connections: int = 0
    total_transactions: int = 0


class DatabaseConnection:
    """Wrapper for SQLite connection with additional metadata."""

    def __init__(self, connection: sqlite3.Connection, created_at: datetime):
        self.connection = connection
        self.created_at = created_at
        self.last_used = created_at
        self.query_count = 0
        self.is_busy = False

    def execute(self, sql: str, parameters: Optional[tuple] = None) -> sqlite3.Cursor:
        """Execute a query and update statistics."""
        self.last_used = datetime.now()
        self.query_count += 1
        self.is_busy = True
        try:
            if parameters:
                return self.connection.execute(sql, parameters)
            return self.connection.execute(sql)
        finally:
            self.is_busy = False

    def executemany(self, sql: str, parameters: List[tuple]) -> sqlite3.Cursor:
        """Execute many queries and update statistics."""
        self.last_used = datetime.now()
        self.query_count += len(parameters)
        self.is_busy = True
        try:
            return self.connection.executemany(sql, parameters)
        finally:
            self.is_busy = False

    def cursor(self) -> sqlite3.Cursor:
        """Get a cursor from the underlying connection."""
        self.last_used = datetime.now()
        return self.connection.cursor()

    def commit(self):
        """Commit the current transaction."""
        self.connection.commit()

    def rollback(self):
        """Rollback the current transaction."""
        self.connection.rollback()

    def begin_transaction(self):
        """Begin a new transaction."""
        self.connection.execute("BEGIN")

    def __enter__(self):
        """Context manager entry."""
        return self

    def __exit__(self, exc_type, exc_val, _exc_tb):
        """Context manager exit."""
        if exc_type:
            self.rollback()
        else:
            self.commit()

    def is_expired(self, max_age: timedelta) -> bool:
        """Check if connection has expired."""
        return datetime.now() - self.created_at > max_age

    def close(self):
        """Close the underlying connection."""
        if self.connection:
            self.connection.close()


class ConnectionPool:
    """Thread-safe connection pool for SQLite database."""

    def __init__(
        self,
        db_path: str,
        max_connections: int = 10,
        max_connection_age: timedelta = timedelta(hours=1),
    ):
        self.db_path = Path(db_path)
        self.max_connections = max_connections
        self.max_connection_age = max_connection_age
        self._pool: queue.Queue = queue.Queue(maxsize=max_connections)
        self._all_connections: weakref.WeakSet = weakref.WeakSet()
        self._lock = threading.RLock()
        self._stats = ConnectionStats()

        # Ensure database directory exists
        self.db_path.parent.mkdir(parents=True, exist_ok=True)

    def _create_connection(self) -> DatabaseConnection:
        """Create a new database connection with optimizations."""
        try:
            conn = sqlite3.connect(
                str(self.db_path),
                check_same_thread=False,  # Allow multi-threading
                timeout=30.0,  # 30 second timeout
                isolation_level=None,  # Autocommit mode
            )

            # Enable WAL mode for better concurrency
            conn.execute("PRAGMA journal_mode=WAL")

            # Optimize for performance
            conn.execute("PRAGMA synchronous=NORMAL")
            conn.execute("PRAGMA cache_size=10000")
            conn.execute("PRAGMA temp_store=MEMORY")
            conn.execute("PRAGMA mmap_size=268435456")  # 256MB

            # Enable foreign keys
            conn.execute("PRAGMA foreign_keys=ON")

            # Set row factory for better data access
            conn.row_factory = sqlite3.Row

            db_conn = DatabaseConnection(conn, datetime.now())
            self._all_connections.add(db_conn)

            with self._lock:
                self._stats.created += 1

            logger.debug(f"Created new database connection #{self._stats.created}")
            return db_conn

        except sqlite3.Error as e:
            with self._lock:
                self._stats.errors += 1
                self._stats.last_error = str(e)
            logger.error(f"Failed to create database connection: {e}")
            raise

    def get_connection(self) -> DatabaseConnection:
        """Get a connection from the pool."""
        try:
            # Try to get an existing connection
            db_conn = self._pool.get_nowait()

            # Check if connection is still valid and not expired
            if db_conn.is_expired(self.max_connection_age):
                logger.debug("Connection expired, creating new one")
                db_conn.close()
                db_conn = self._create_connection()

        except queue.Empty:
            # No connections available, create a new one
            db_conn = self._create_connection()

        with self._lock:
            self._stats.active += 1

        return db_conn

    def return_connection(self, db_conn: DatabaseConnection):
        """Return a connection to the pool."""
        if db_conn and not db_conn.is_busy:
            try:
                self._pool.put_nowait(db_conn)
                with self._lock:
                    self._stats.active -= 1
                    self._stats.idle += 1
            except queue.Full:
                # Pool is full, close the connection
                db_conn.close()
                with self._lock:
                    self._stats.active -= 1

    def close_all(self):
        """Close all connections in the pool."""
        with self._lock:
            # Close all connections in the pool
            while not self._pool.empty():
                try:
                    conn = self._pool.get_nowait()
                    conn.close()
                except queue.Empty:
                    break

            # Close any remaining connections
            for conn in list(self._all_connections):
                conn.close()

            self._stats = ConnectionStats()  # Reset stats

    def get_stats(self) -> ConnectionStats:
        """Get current pool statistics."""
        with self._lock:
            stats = ConnectionStats(
                created=self._stats.created,
                active=self._stats.active,
                idle=self._pool.qsize(),
                total_queries=self._stats.total_queries,
                total_time=self._stats.total_time,
                avg_query_time=self._stats.avg_query_time,
                errors=self._stats.errors,
                last_error=self._stats.last_error,
            )
            return stats


class DatabaseManager:
    """
    Enhanced database manager with connection pooling and thread safety.

    This class provides a robust database connection management system with:
    - Connection pooling for improved performance
    - Thread-safe operations
    - Automatic retry on connection failures
    - Context manager support for transactions
    """

    def __init__(
        self,
        database_path: Optional[Path] = None,
        pool_size: int = 5,
        connection_timeout: int = 30,
        enable_pooling: bool = True,
    ):
        """
        Initialize the database manager.

        Args:
            database_path: Path to SQLite database file
            pool_size: Number of connections to maintain in pool
            connection_timeout: Connection timeout in seconds
            enable_pooling: Whether to enable connection pooling
        """

        # from ..core.settings import get_db_config
        def get_db_config():
            return {}

        config = get_db_config()
        self.database_path = database_path or config.database_path
        self.pool_size = pool_size
        self.connection_timeout = connection_timeout
        self.enable_pooling = enable_pooling

        # Ensure database directory exists
        Path(self.database_path).parent.mkdir(parents=True, exist_ok=True)

        # Initialize connection pool if enabled
        if self.enable_pooling:
            self._pool = ConnectionPool(
                str(self.database_path), max_connections=self.pool_size
            )
        else:
            self._pool = None

        # Connection statistics
        self._stats = ConnectionStats()
        self._stats_lock = threading.Lock()

        logger.info(f"Database manager initialized for {self.database_path}")

        # Apply SQLite optimizations
        self._configure_sqlite()

    def _configure_sqlite(self):
        """Apply SQLite-specific optimizations."""
        with self.get_connection() as conn:
            cursor = conn.cursor()

            # Performance optimizations
            cursor.execute("PRAGMA journal_mode=WAL")  # Write-Ahead Logging
            cursor.execute("PRAGMA synchronous=NORMAL")  # Faster writes
            cursor.execute("PRAGMA cache_size=10000")  # Larger cache
            cursor.execute("PRAGMA temp_store=MEMORY")  # Use memory for temp tables

            # Data integrity
            cursor.execute("PRAGMA foreign_keys=ON")

            conn.commit()
            logger.debug("SQLite optimizations applied")

    @contextmanager
    def get_connection(self):
        """
        Get a database connection from the pool or create a new one.

        Yields:
            DatabaseConnection object

        Example:
            with manager.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT * FROM companies")
                results = cursor.fetchall()
        """
        if self._pool:
            connection = self._pool.get_connection()
        else:
            connection = DatabaseConnection(
                str(self.database_path), timeout=self.connection_timeout
            )

        try:
            with self._stats_lock:
                self._stats.total_connections += 1
                self._stats.active += 1

            yield connection

        except Exception as e:
            with self._stats_lock:
                self._stats.failed_connections += 1
            logger.error(f"Database connection error: {str(e)}")
            raise
        finally:
            if self._pool:
                self._pool.return_connection(connection)
            else:
                connection.close()

            with self._stats_lock:
                self._stats.active -= 1

    @contextmanager
    def transaction(self):
        """
        Execute operations within a transaction.

        Yields:
            DatabaseConnection object with active transaction

        Example:
            with manager.transaction() as conn:
                cursor = conn.cursor()
                cursor.execute("INSERT INTO companies ...")
                cursor.execute("UPDATE sic_codes ...")
                # Automatically commits on success, rolls back on error
        """
        with self.get_connection() as conn:
            try:
                conn.begin_transaction()
                with self._stats_lock:
                    self._stats.total_transactions += 1
                yield conn
                conn.commit()
                logger.debug("Transaction committed successfully")
            except Exception as e:
                conn.rollback()
                logger.error(f"Transaction rolled back due to error: {str(e)}")
                raise

    def execute_query(
        self,
        query: str,
        params: Optional[Union[Dict, Tuple, List]] = None,
        fetch: bool = True,
    ) -> Optional[List[Tuple]]:
        """
        Execute a query with automatic retry logic.

        Args:
            query: SQL query to execute
            params: Query parameters
            fetch: Whether to fetch results

        Returns:
            Query results if fetch=True, None otherwise
        """

        # from ..core.retry import retry
        def retry(attempts=3, delay=1):
            def decorator(func):
                def wrapper(*args, **kwargs):
                    for attempt in range(attempts):
                        try:
                            return func(*args, **kwargs)
                        except Exception as e:
                            if attempt == attempts - 1:
                                raise e
                            time.sleep(delay)
                    return None

                return wrapper

            return decorator

        @retry(attempts=3, delay=0.5)
        def _execute():
            with self.get_connection() as conn:
                cursor = conn.cursor()

                if params:
                    cursor.execute(query, params)
                else:
                    cursor.execute(query)

                if fetch:
                    return cursor.fetchall()
                else:
                    conn.commit()
                    return None

        return _execute()

    def execute_many(self, query: str, params_list: List[Union[Dict, Tuple]]) -> int:
        """
        Execute a query multiple times with different parameters.

        Args:
            query: SQL query to execute
            params_list: List of parameter sets

        Returns:
            Number of affected rows
        """
        affected_rows = 0

        with self.transaction() as conn:
            cursor = conn.cursor()
            for params in params_list:
                cursor.execute(query, params)
                affected_rows += cursor.rowcount

        logger.debug(f"Executed batch query affecting {affected_rows} rows")
        return affected_rows

    def execute_with_retry(
        self, query: str, params=None, fetch_one=False, fetch_all=False, max_attempts=3
    ):
        """Execute query with retry logic for compatibility."""
        if fetch_one or fetch_all:
            # Fetch results directly
            results = self.execute_query(query, params, fetch=True)
            if fetch_one:
                result = results[0] if results else None
                return dict(result) if result else None
            return [dict(row) for row in results] if results else []
        else:
            # Don't fetch results
            return self.execute_query(query, params, fetch=False)

    def execute_many_with_retry(self, query: str, params_list, max_attempts=3):
        """Execute many queries with retry logic for compatibility."""
        for attempt in range(max_attempts):
            try:
                return self.execute_many(query, params_list)
            except Exception as e:
                if attempt == max_attempts - 1:
                    raise e
                time.sleep(0.5)
        return None

    def get_performance_stats(self):
        """Get performance statistics for compatibility."""
        stats = self.get_stats()
        return {
            "operations": stats.total_queries,
            "avg_duration": stats.avg_query_time,
            "total_connections": stats.total_connections,
            "active_connections": stats.active,
            "failed_connections": stats.failed_connections,
        }

    @property
    def pool(self):
        """Get access to the connection pool for compatibility."""
        return self._pool

    def get_table_info(self, table_name: str) -> List[Dict[str, Any]]:
        """
        Get information about a table's structure.

        Args:
            table_name: Name of the table

        Returns:
            List of column information dictionaries
        """
        query = f"PRAGMA table_info({table_name})"
        results = self.execute_query(query)

        columns = []
        for row in results:
            columns.append(
                {
                    "name": row[1],
                    "type": row[2],
                    "nullable": not row[3],
                    "default": row[4],
                    "primary_key": bool(row[5]),
                }
            )

        return columns

    def table_exists(self, table_name: str) -> bool:
        """Check if a table exists in the database."""
        query = """
            SELECT name FROM sqlite_master 
            WHERE type='table' AND name=?
        """
        results = self.execute_query(query, (table_name,))
        return len(results) > 0

    def get_stats(self) -> ConnectionStats:
        """Get connection pool statistics."""
        with self._stats_lock:
            if self._pool:
                self._stats.idle_connections = (
                    self._pool._pool.qsize() if self._pool else 0
                )
            return ConnectionStats(
                total_connections=self._stats.total_connections,
                active=self._stats.active,
                idle_connections=self._stats.idle_connections,
                failed_connections=self._stats.failed_connections,
                total_queries=self._stats.total_queries,
                total_transactions=self._stats.total_transactions,
            )

    def close(self):
        """Close all connections and cleanup resources."""
        logger.info("Closing database manager")
        if self._pool:
            self._pool.close_all()

    def __enter__(self):
        """Context manager entry."""
        return self

    def __exit__(self, exc_type, exc_val, _exc_tb):
        """Context manager exit."""
        self.close()


# Global database manager instance
_db_manager: Optional[DatabaseManager] = None


def get_database_manager(
    db_path: str = "data/cache/sic_database.db",
) -> DatabaseManager:
    """Get or create the global database manager instance."""
    global _db_manager
    if _db_manager is None:
        _db_manager = DatabaseManager(db_path)
    return _db_manager


def close_database_manager():
    """Close the global database manager."""
    global _db_manager
    if _db_manager:
        _db_manager.close()
        _db_manager = None
