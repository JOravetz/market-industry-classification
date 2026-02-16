#!/usr/bin/env python3
"""
Simple replacement for csvcut command
Usage: python csvcut_replacement.py -c <column_number> [input_file]
"""

import argparse
import csv
import sys


def main():
    parser = argparse.ArgumentParser(description="Extract specific columns from CSV")
    parser.add_argument(
        "-c", "--columns", required=True, help="Column number(s) to extract"
    )
    parser.add_argument("input_file", nargs="?", help="Input CSV file (default: stdin)")

    args = parser.parse_args()

    # Parse column numbers (csvcut uses 1-based indexing)
    columns = []
    for col in args.columns.split(","):
        columns.append(int(col.strip()) - 1)  # Convert to 0-based

    # Read from file or stdin
    if args.input_file:
        input_file = open(args.input_file, "r")
    else:
        input_file = sys.stdin

    try:
        reader = csv.reader(input_file)
        writer = csv.writer(sys.stdout)

        for row in reader:
            # Extract specified columns
            extracted = []
            for col_idx in columns:
                if col_idx < len(row):
                    extracted.append(row[col_idx])
                else:
                    extracted.append("")  # Empty if column doesn't exist
            writer.writerow(extracted)

    finally:
        if args.input_file:
            input_file.close()


if __name__ == "__main__":
    main()
