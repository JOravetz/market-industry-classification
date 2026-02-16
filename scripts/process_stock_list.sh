#!/bin/bash

# Script: process_snapshot.sh
# Description: Analyzes stock data based on SIC (Standard Industrial Classification) numbers
# Usage: ./process_snapshot.sh -s <sic_number> [-o <output_file>] [-i <input_directory>] [--file <symbols_file>]
# Author: JJ Oravetz (jjoravet@gmail.com)
# Date: October 28, 2024

set -e  # Exit on error
set -u  # Exit on undefined variable

# Default values
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DEFAULT_OUTPUT_DIR="${SCRIPT_DIR}/output"
DEFAULT_INPUT_DIR="${SCRIPT_DIR}/../input"
SNAPSHOT_SCRIPT="${SCRIPT_DIR}/../src/processors/snapshot.py"
DEFAULT_SIC="2834"
DEFAULT_OUTPUT_SUFFIX="lis"
SIC_DB="${SCRIPT_DIR}/../data/cache/sic_database.db"

# Function to display usage information
usage() {
    cat << EOF
Usage: $(basename "$0") [OPTIONS]
Options:
    -s, --sic NUMBER       SIC number to filter (default: ${DEFAULT_SIC})
    -o, --output FILE      Output file name (default: sic_NUMBER.${DEFAULT_OUTPUT_SUFFIX})
    -i, --input-dir DIR    Input directory (default: ${DEFAULT_INPUT_DIR})
    -f, --file FILE        Input file containing stock symbols (one per line)
    -t, --top NUMBER       Use top NUMBER performing stocks from snapshot instead of UP stocks filter
    -h, --help            Show this help message
EOF
    exit 1
}

# Function to log messages
log() {
    echo "[$(date +'%Y-%m-%d %H:%M:%S')] $1"
}

# Function to check if required commands exist
check_requirements() {
    local required_commands=("sort" "tail" "awk" "grep" "uniq" "sqlite3")

    for cmd in "${required_commands[@]}"; do
        if ! command -v "$cmd" &> /dev/null; then
            log "Error: Required command '$cmd' not found"
            exit 1
        fi
    done
}

# Function to look up SIC code description from the database
lookup_sic_description() {
    local code="$1"
    local desc=""

    if [[ -f "$SIC_DB" ]]; then
        desc=$(sqlite3 "$SIC_DB" "SELECT sic_name FROM sic_codes WHERE sic_code='${code}';")
    fi

    echo "${desc:-Unknown}"
}

# Function to check if input files exist
check_input_files() {
    local input_dir="$1"
    local required_files=("sec_data_complete_20241116_101944.csv" "sic_code_list_from_sec.txt")

    for file in "${required_files[@]}"; do
        if [[ ! -f "${input_dir}/${file}" ]]; then
            log "Error: Required input file '${file}' not found in ${input_dir}"
            exit 1
        fi
    done
}

# Parse command line arguments
POSITIONAL=()
while [[ $# -gt 0 ]]; do
    key="$1"
    case $key in
        -s|--sic)
            SIC="$2"
            shift 2
            ;;
        -o|--output)
            OUTPUT_FILE="$2"
            shift 2
            ;;
        -i|--input-dir)
            INPUT_DIR="$2"
            shift 2
            ;;
        -f|--file)
            SYMBOLS_FILE="$2"
            shift 2
            ;;
        -t|--top)
            TOP_COUNT="$2"
            shift 2
            ;;
        -h|--help)
            usage
            ;;
        *)
            POSITIONAL+=("$1")
            shift
            ;;
    esac
done

# Set default values if not provided
SIC="${SIC:-$DEFAULT_SIC}"
INPUT_DIR="${INPUT_DIR:-$DEFAULT_INPUT_DIR}"
OUTPUT_FILE="${OUTPUT_FILE:-${DEFAULT_OUTPUT_DIR}/sic_${SIC}.${DEFAULT_OUTPUT_SUFFIX}}"
TOP_COUNT="${TOP_COUNT:-}"

# Create output directory if it doesn't exist
mkdir -p "$(dirname "$OUTPUT_FILE")"
mkdir -p "$DEFAULT_OUTPUT_DIR"

# Temporary files
TEMP_DIR=$(mktemp -d)
SNAPSHOT_LIST="${TEMP_DIR}/snapshot.${DEFAULT_OUTPUT_SUFFIX}"
FOO_LIST="${TEMP_DIR}/foo.${DEFAULT_OUTPUT_SUFFIX}"
TEMP_OUTPUT="${TEMP_DIR}/snapshot_updated.${DEFAULT_OUTPUT_SUFFIX}"

# Cleanup function
cleanup() {
    log "Cleaning up temporary files..."
    rm -rf "$TEMP_DIR"
}

# Register cleanup function
trap cleanup EXIT

# Function to generate snapshot list
generate_snapshot_list() {
    if [[ -n "${SYMBOLS_FILE:-}" ]]; then
        if [[ ! -f "$SYMBOLS_FILE" ]]; then
            log "Error: Symbols file '$SYMBOLS_FILE' not found"
            exit 1
        fi
        log "Reading symbols from file: $SYMBOLS_FILE"
        grep -v '^[[:space:]]*$' "$SYMBOLS_FILE" | grep -wv -e '-' > "$SNAPSHOT_LIST"
    else
        if [[ -n "$TOP_COUNT" ]]; then
            # Use top N stocks from snapshot (snapshot.py outputs in ascending order, so tail gets top gainers)
            log "Generating snapshot of top ${TOP_COUNT} stocks from snapshot.py..."
            python "$SNAPSHOT_SCRIPT" | \
                awk 'NR > 10 && $1 !~ /^Symbol/ && $1 !~ /^-/ { print $1 }' | \
                tail -"$TOP_COUNT" | \
                grep -v '^[[:space:]]*$' | \
                grep -wv -e '-' > "$SNAPSHOT_LIST"

            SNAPSHOT_COUNT=$(wc -l < "$SNAPSHOT_LIST")
            log "Found ${SNAPSHOT_COUNT} top performing stocks from snapshot"
        else
            # Default behavior: filter for stocks that are UP (positive % change)
            log "Generating snapshot of stocks that are UP (positive % change)..."
            python "$SNAPSHOT_SCRIPT" | \
                awk 'NR > 10 && $3 > 0 && $1 !~ /^Symbol/ && $1 !~ /^-/ { print $1 }' | \
                grep -v '^[[:space:]]*$' | \
                grep -wv -e '-' > "$SNAPSHOT_LIST"

            UP_COUNT=$(wc -l < "$SNAPSHOT_LIST")
            log "Found ${UP_COUNT} stocks that are UP (positive % change)"
        fi
    fi
}

# Main execution
main() {
    log "Starting analysis for SIC number: ${SIC}"

    # Check requirements
    check_requirements
    check_input_files "$INPUT_DIR"

    # Look up SIC description early for logging
    SIC_DESC=$(lookup_sic_description "$SIC")
    log "SIC ${SIC}: ${SIC_DESC}"

    # Generate or read snapshot list
    generate_snapshot_list

    # Process snapshot data
    log "Processing snapshot data..."
    # Use pipe delimiter and handle quoted fields for sec_data_complete file
    awk -F'|' "NR==FNR {patterns[\$0]; next} {
        # Remove quotes and match ticker (column 3)
        ticker = \$3; gsub(/\"/, \"\", ticker);
        sic = \$5; gsub(/\"/, \"\", sic);
        if (ticker in patterns && ticker !~ /-/ && sic ~ /^[0-9]+$/) print sic
    }" "$SNAPSHOT_LIST" "${INPUT_DIR}/sec_data_complete_20241116_101944.csv" | \
        sort | \
        uniq -c | \
        sort -n > "$FOO_LIST"

    # Filter by SIC number while preserving snapshot order
    log "Filtering by SIC number: ${SIC}"
    # Create SIC mapping and filter in one step, preserving snapshot order
    awk -v sic="${SIC}" '
    BEGIN {
        # Load SIC data
        while ((getline line < "'${INPUT_DIR}'/sec_data_complete_20241116_101944.csv") > 0) {
            split(line, fields, "|")
            ticker = fields[3]; gsub(/"/, "", ticker)
            code = fields[5]; gsub(/"/, "", code)
            if (ticker !~ /-/ && code == sic) sic_symbols[ticker] = 1
        }
    }
    {
        if ($1 in sic_symbols) print $1
    }' "$SNAPSHOT_LIST" > "$OUTPUT_FILE"

    # Generate summary report of UP stocks by SIC code
    log "Generating summary report of UP stocks by SIC code..."
    echo "Count    SIC  Description" > "$TEMP_OUTPUT"
    echo "-------------------------------------------" >> "$TEMP_OUTPUT"

    if [[ -f "$FOO_LIST" ]]; then
        while IFS= read -r line; do
            second_field=$(echo "$line" | awk '{print $2}')
            append_data=$(lookup_sic_description "$second_field")
            echo "$line $append_data" | tee -a "$TEMP_OUTPUT"
        done < "$FOO_LIST"

        # Count stocks for the specified SIC that are UP
        SIC_UP_COUNT=$(awk -F'|' "NR==FNR {patterns[\$0]; next} {
            ticker = \$3; gsub(/\"/, \"\", ticker);
            sic = \$5; gsub(/\"/, \"\", sic);
            if (ticker in patterns && sic == \"${SIC}\" && ticker !~ /-/) count++
        } END {print count+0}" "$SNAPSHOT_LIST" "${INPUT_DIR}/sec_data_complete_20241116_101944.csv")

        echo ""
        echo "=== SUMMARY ==="
        echo "SIC ${SIC}: ${SIC_DESC}"
        if [[ -n "$TOP_COUNT" ]]; then
            echo "SIC ${SIC} has ${SIC_UP_COUNT} stocks from top ${TOP_COUNT} performers"
        else
            echo "SIC ${SIC} has ${SIC_UP_COUNT} stocks that are UP (positive % change)"
        fi

        # Show total breakdown if FOO_LIST has data
        if [[ -s "$FOO_LIST" ]]; then
            TOTAL_SIC_CODES=$(wc -l < "$FOO_LIST")
            echo "Total SIC codes with UP stocks: ${TOTAL_SIC_CODES}"
        fi
    else
        echo "No data processed for summary report"
    fi

    log "Analysis complete. Output saved to: ${OUTPUT_FILE}"
    [[ -f "$TEMP_OUTPUT" ]] && cp "$TEMP_OUTPUT" "${OUTPUT_FILE%.*}_detailed.${DEFAULT_OUTPUT_SUFFIX}"
}

# Execute main function
main "$@"
