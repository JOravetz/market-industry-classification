"""Retrieve and display full SIC code details from the database."""

import sqlite3
from typing import Dict, Optional


def _format_field_value(field: str, value, max_field_length: int) -> None:
    """Print a single field with right-aligned name and formatted value."""
    field_display = f"{field:>{max_field_length}}"

    if isinstance(value, str) and ("\n" in value):
        print(f"{field_display}: ")
        for line in value.split("\n"):
            if line.strip():
                print(f"{' ' * (max_field_length + 2)}{line.strip()}")
    else:
        print(f"{field_display}: {value}")

    print("-" * 100)


def _print_sic_record(row_dict: Dict) -> None:
    """Print all fields of a SIC record with formatted alignment."""
    print("\nSIC Code Database Fields and Values:")
    print("=" * 100)

    max_field_length = max(len(field) for field in row_dict.keys())

    for field, value in row_dict.items():
        _format_field_value(field, value, max_field_length)


def get_full_sic_info(sic_code: str) -> Optional[Dict]:
    """Look up all fields for a SIC code and print them formatted."""
    conn = sqlite3.connect("sic_database.db")

    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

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
        row_dict = dict(result)
        _print_sic_record(row_dict)
        return row_dict

    print(f"No information found for SIC code {sic_code}")
    return None


if __name__ == "__main__":
    get_full_sic_info("7372")
