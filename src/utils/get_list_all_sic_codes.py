"""SIC Code Listing Utilities

Provides functionality to list and display SIC codes from the database.
"""

import sqlite3
import logging
from pathlib import Path
from typing import List, Tuple, Union

logger = logging.getLogger(__name__)


class SICCodeLister:
    """Handles listing and displaying SIC codes from the database."""

    def __init__(self, db_path: str = "data/cache/sic_database.db"):
        """Initialize the SIC code lister.

        Args:
            db_path: Path to the SQLite database file
        """
        self.db_path = Path(db_path)
        if not self.db_path.exists():
            raise FileNotFoundError(f"Database not found: {db_path}")

    def get_all_sic_codes(self, include_names: bool = True) -> List[Union[Tuple, int]]:
        """Retrieve all SIC codes from the database.

        Args:
            include_names: If True, returns (code, name) tuples, else just codes

        Returns:
            List of tuples containing SIC code data
        """
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()

                if include_names:
                    cursor.execute(
                        """
                        SELECT sic_code, sic_name 
                        FROM sic_codes 
                        ORDER BY sic_code
                    """
                    )
                    return cursor.fetchall()
                else:
                    cursor.execute("SELECT sic_code FROM sic_codes ORDER BY sic_code")
                    return [row[0] for row in cursor.fetchall()]

        except sqlite3.Error as e:
            logger.error(f"Error retrieving SIC codes: {e}")
            return []

    def get_sic_count(self) -> int:
        """Get the total number of SIC codes in the database.

        Returns:
            Total count of SIC codes
        """
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT COUNT(*) FROM sic_codes")
                return cursor.fetchone()[0]
        except sqlite3.Error as e:
            logger.error(f"Error getting SIC count: {e}")
            return 0

    def list_sic_codes(
        self, include_names: bool = True, output_format: str = "table"
    ) -> None:
        """Display all SIC codes in specified format.

        Args:
            include_names: Whether to include SIC names
            output_format: Display format ('table', 'columns', 'list')
        """
        codes = self.get_all_sic_codes(include_names)
        total_count = self.get_sic_count()

        if not codes:
            print("No SIC codes found in database.")
            return

        if include_names and output_format == "table":
            self._display_table_format(codes)
        elif not include_names and output_format == "columns":
            self._display_column_format(codes)
        else:
            self._display_list_format(codes, include_names)

        print(f"\nTotal number of SIC codes: {total_count}")

    def _display_table_format(self, codes: List[Tuple]) -> None:
        """Display codes in table format with names."""
        print("\nList of all SIC Codes and Names:")
        print("=" * 80)
        print(f"{'SIC Code':<10} {'Description':<70}")
        print("-" * 80)

        for code, name in codes:
            print(f"{code:<10} {name:<70}")

    def _display_column_format(self, codes: List[int]) -> None:
        """Display codes in compact column format."""
        print("\nList of all SIC Codes:")
        print("=" * 15)

        column_width = 8
        num_columns = 8

        for i in range(0, len(codes), num_columns):
            row_codes = codes[i : i + num_columns]
            print("  ".join(f"{code:<{column_width}}" for code in row_codes))

    def _display_list_format(self, codes: List, include_names: bool) -> None:
        """Display codes in simple list format."""
        if include_names:
            for code, name in codes:
                print(f"{code}: {name}")
        else:
            for code in codes:
                print(code)

    def search_sic_codes(self, search_term: str) -> List[Tuple]:
        """Search for SIC codes by name or description.

        Args:
            search_term: Term to search for in SIC names/descriptions

        Returns:
            List of matching (code, name) tuples
        """
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute(
                    """
                    SELECT sic_code, sic_name 
                    FROM sic_codes 
                    WHERE sic_name LIKE ? OR sic_description LIKE ?
                    ORDER BY sic_code
                """,
                    (f"%{search_term}%", f"%{search_term}%"),
                )
                return cursor.fetchall()
        except sqlite3.Error as e:
            logger.error(f"Error searching SIC codes: {e}")
            return []


def list_sic_codes(
    include_names: bool = True, db_path: str = "data/cache/sic_database.db"
) -> None:
    """Legacy function for backward compatibility.

    Args:
        include_names: Whether to include SIC names
        db_path: Path to the database file
    """
    try:
        lister = SICCodeLister(db_path)
        lister.list_sic_codes(include_names)
    except Exception as e:
        logger.error(f"Error listing SIC codes: {e}")
        print(f"Error: {e}")


def print_sql_examples() -> None:
    """Print example SQL queries for working with SIC codes."""
    print("\nSQL Query Examples:")
    print("-" * 40)
    print(
        """
    -- List all SIC codes
    SELECT sic_code FROM sic_codes ORDER BY sic_code;

    -- List codes with names
    SELECT sic_code, sic_name FROM sic_codes ORDER BY sic_code;
    
    -- Get total count
    SELECT COUNT(*) FROM sic_codes;
    
    -- Search by industry name
    SELECT sic_code, sic_name 
    FROM sic_codes 
    WHERE sic_name LIKE '%technology%' 
    ORDER BY sic_code;
    
    -- Get codes by division
    SELECT sic_code, sic_name, division_name 
    FROM sic_codes 
    WHERE division_code = 'D' 
    ORDER BY sic_code;
    """
    )


if __name__ == "__main__":
    import argparse

    # Configure logging
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    )

    parser = argparse.ArgumentParser(description="List SIC codes from database")
    parser.add_argument(
        "--db-path",
        default="data/cache/sic_database.db",
        help="Path to the SIC database",
    )
    parser.add_argument(
        "--format",
        choices=["table", "columns", "list"],
        default="table",
        help="Output format",
    )
    parser.add_argument(
        "--codes-only", action="store_true", help="Show only codes without names"
    )
    parser.add_argument("--search", help="Search for SIC codes by name/description")
    parser.add_argument(
        "--sql-examples", action="store_true", help="Show SQL query examples"
    )

    args = parser.parse_args()

    try:
        if args.sql_examples:
            print_sql_examples()
        elif args.search:
            lister = SICCodeLister(args.db_path)
            results = lister.search_sic_codes(args.search)
            if results:
                print(f"\nSIC codes matching '{args.search}':")
                print("-" * 50)
                for code, name in results:
                    print(f"{code}: {name}")
            else:
                print(f"No SIC codes found matching '{args.search}'")
        else:
            lister = SICCodeLister(args.db_path)
            lister.list_sic_codes(
                include_names=not args.codes_only, output_format=args.format
            )

    except Exception as e:
        logger.error(f"Error: {e}")
        print(f"Error: {e}")
