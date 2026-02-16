#!/usr/bin/env bash
# Import SEC group-level SIC codes into the database.
#
# The main SIC database contains 1005 specific industry codes (e.g., 2834).
# SEC filings also use ~172 group/division-level codes (e.g., 1000, 4400)
# that are missing from the OSHA-sourced data. This script imports them
# from data/raw/sec_sic_codes.csv so every SIC code used by SEC EDGAR
# has a description in the database.
#
# Usage: bash scripts/import_sec_sic_codes.sh

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DB="${SCRIPT_DIR}/../data/cache/sic_database.db"
CSV="${SCRIPT_DIR}/../data/raw/sec_sic_codes.csv"

if [[ ! -f "$DB" ]]; then
    echo "Error: Database not found at $DB"
    echo "Run 'just init-db' first."
    exit 1
fi

if [[ ! -f "$CSV" ]]; then
    echo "Error: SEC SIC codes CSV not found at $CSV"
    exit 1
fi

before=$(sqlite3 "$DB" "SELECT COUNT(*) FROM sic_codes;")

# Import codes that don't already exist in the database
awk -F',' 'NR>1 {
    gsub(/"/, "", $1); gsub(/"/, "", $3)
    printf "%04d|%s\n", $1, $3
}' "$CSV" | while IFS='|' read -r code name; do
    count=$(sqlite3 "$DB" "SELECT COUNT(*) FROM sic_codes WHERE sic_code='$code';")
    if [[ "$count" == "0" ]]; then
        safe_name="${name//\'/\'\'}"
        sqlite3 "$DB" "INSERT INTO sic_codes (sic_code, sic_name) VALUES ('$code', '$safe_name');"
    fi
done

after=$(sqlite3 "$DB" "SELECT COUNT(*) FROM sic_codes;")
imported=$((after - before))
echo "SIC codes: $before -> $after ($imported new codes imported)"
