"""Retrieve and display full SIC code details from the database."""

import sqlite3
from typing import Dict, Optional


def get_full_sic_info(sic_code: str) -> Optional[Dict]:
    """Look up all fields for a SIC code and print them formatted."""
    conn = sqlite3.connect("sic_database.db")

    # Set row_factory to get results as dictionaries
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    # Query all information
    cursor.execute(
        """
        SELECT 
            sic_code,
            sic_name,
            group_code,
            group_name,
            division_code,
            division_name,
            url,
            sic_description,
            sic_examples,
            created_at
        FROM sic_codes 
        WHERE sic_code = ?
    """,
        (sic_code,),
    )

    result = cursor.fetchone()
    conn.close()

    if result:
        # Convert row to dictionary
        row_dict = dict(result)

        # Print field names and values with formatting
        print("\nSIC Code Database Fields and Values:")
        print("=" * 100)

        # Get the maximum field name length for alignment
        max_field_length = max(len(field) for field in row_dict.keys())

        # Print each field and its value
        for field, value in row_dict.items():
            # Format field name with right-aligned padding
            field_display = f"{field:>{max_field_length}}"

            # Handle multiline values (like examples and descriptions)
            if isinstance(value, str) and ("\n" in value):
                print(f"{field_display}: ")
                # Indent multiline values for readability
                for line in value.split("\n"):
                    if line.strip():  # Only print non-empty lines
                        print(f"{' ' * (max_field_length + 2)}{line.strip()}")
            else:
                print(f"{field_display}: {value}")

            # Add separator line between fields
            print("-" * 100)

        return row_dict
    else:
        print(f"No information found for SIC code {sic_code}")
        return None


if __name__ == "__main__":
    get_full_sic_info("7372")
