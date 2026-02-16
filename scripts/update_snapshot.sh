#!/bin/bash

# Script: update_snapshot.sh
# Description: Enriches a snapshot .lis file with SIC code descriptions from the database
# Usage: ./update_snapshot.sh [-i INPUT_FILE] [-o OUTPUT_FILE] [-h]

set -eu

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
SIC_DB="${PROJECT_ROOT}/data/cache/sic_database.db"

usage() {
    cat << EOF
Usage: $(basename "$0") [OPTIONS]
Options:
    -i, --input FILE    Input .lis file (required)
    -o, --output FILE   Output file (default: snapshot_updated.lis in same dir as input)
    -h, --help          Show this help message
EOF
    exit 1
}

# Parse arguments
INPUT_FILE=""
OUTPUT_FILE=""

while [[ $# -gt 0 ]]; do
    case "$1" in
        -i|--input)  INPUT_FILE="$2"; shift 2 ;;
        -o|--output) OUTPUT_FILE="$2"; shift 2 ;;
        -h|--help)   usage ;;
        *)           INPUT_FILE="$1"; shift ;;
    esac
done

if [[ -z "$INPUT_FILE" ]]; then
    echo "Error: Input file is required." >&2
    usage
fi

if [[ ! -f "$INPUT_FILE" ]]; then
    echo "Error: Input file '${INPUT_FILE}' not found." >&2
    exit 1
fi

if [[ ! -f "$SIC_DB" ]]; then
    echo "Error: SIC database not found at '${SIC_DB}'." >&2
    exit 1
fi

# Default output: snapshot_updated.lis in the same directory as input
if [[ -z "$OUTPUT_FILE" ]]; then
    OUTPUT_FILE="$(dirname "$INPUT_FILE")/snapshot_updated.lis"
fi

# Function to look up SIC code description from the database
lookup_sic_description() {
    local code="$1"
    local desc=""

    desc=$(sqlite3 "$SIC_DB" "SELECT sic_name FROM sic_codes WHERE sic_code='${code}';")

    echo "${desc:-Unknown}"
}

# Remove existing output to start fresh
rm -f "$OUTPUT_FILE"

# Read each line from the input file
while IFS= read -r line; do
    # Extract the second field (SIC code)
    secondField=$(echo "$line" | awk '{print $2}')

    # Look up description from database
    appendData=$(lookup_sic_description "$secondField")

    # Append the data to the original line
    newLine="$line $appendData"

    echo "$newLine"
    echo "$newLine" >> "$OUTPUT_FILE"
done < "$INPUT_FILE"

echo "Output written to: ${OUTPUT_FILE}"
