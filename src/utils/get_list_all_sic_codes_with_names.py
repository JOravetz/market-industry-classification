"""Utility to list all SIC codes and their names from the database."""

import sqlite3


def list_sic_codes_and_names():
    """
    Get and display all SIC codes and their names from the database.
    """
    conn = sqlite3.connect("sic_database.db")
    cursor = conn.cursor()

    # Query to get codes and names
    cursor.execute(
        """
        SELECT sic_code, sic_name 
        FROM sic_codes 
        ORDER BY sic_code
    """
    )

    # Get results
    results = cursor.fetchall()

    # Get total count
    total_count = len(results)

    # Print header
    print("\nSIC Codes and Their Names:")
    print("=" * 85)
    print(f"{'SIC Code':<10} {'Name':<75}")
    print("-" * 85)

    # Print each code and name
    for code, name in results:
        print(f"{code:<10} {name:<75}")

    # Print total count
    print("-" * 85)
    print(f"Total number of SIC codes: {total_count}")

    conn.close()


if __name__ == "__main__":
    list_sic_codes_and_names()
