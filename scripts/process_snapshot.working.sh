#!/bin/bash

# Script: process_snapshot.sh
# Description: Analyzes stock data based on SIC (Standard Industrial Classification) numbers
# Usage: ./process_snapshot.sh -s <sic_number> [-o <output_file>] [-i <input_directory>]
# Author: JJ Oravetz (jjoravet@gmail.com)
# Date: October 28, 2024

set -e  # Exit on error
set -u  # Exit on undefined variable

# Default values
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DEFAULT_OUTPUT_DIR="${SCRIPT_DIR}/output"
DEFAULT_INPUT_DIR="${SCRIPT_DIR}/../input"
SNAPSHOT_SCRIPT="${HOME}/autotrade/snapshot.py"
DEFAULT_SIC="2834"
DEFAULT_OUTPUT_SUFFIX="lis"

# Function to display usage information
usage() {
    cat << EOF
Usage: $(basename "$0") [OPTIONS]
Options:
    -s, --sic NUMBER       SIC number to filter (default: ${DEFAULT_SIC})
    -o, --output FILE      Output file name (default: sic_NUMBER.${DEFAULT_OUTPUT_SUFFIX})
    -i, --input-dir DIR    Input directory (default: ${DEFAULT_INPUT_DIR})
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
    local required_commands=("python" "sort" "tail" "awk" "grep" "uniq")
    
    for cmd in "${required_commands[@]}"; do
        if ! command -v "$cmd" &> /dev/null; then
            log "Error: Required command '$cmd' not found"
            exit 1
        fi
    done
}

# Function to check if input files exist
check_input_files() {
    local input_dir="$1"
    local required_files=("updated_SEC_all_cik_company_tickers.csv" "sic_code_list_from_sec.txt")
    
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

# Main execution
main() {
    log "Starting analysis for SIC number: ${SIC}"
    
    # Check requirements
    check_requirements
    check_input_files "$INPUT_DIR"
    
    # Generate initial snapshot
    log "Generating initial snapshot..."
    python "$SNAPSHOT_SCRIPT" | \
        sort -k3n | \
        tail -500 | \
        awk '{print $1}' | \
        grep -v -e '-' > "$SNAPSHOT_LIST"
    
    # Process snapshot data
    log "Processing snapshot data..."
    awk -F, "NR==FNR {patterns[\$0]; next} \$2 in patterns" \
        "$SNAPSHOT_LIST" "${INPUT_DIR}/updated_SEC_all_cik_company_tickers.csv" | \
        python "${SCRIPT_DIR}/csvcut_replacement.py" -c 4 | \
        sort | \
        uniq -c | \
        sort -n > "$FOO_LIST"
    
    # Filter by SIC number
    log "Filtering by SIC number: ${SIC}"
    grep -wf "$SNAPSHOT_LIST" "${INPUT_DIR}/updated_SEC_all_cik_company_tickers.csv" | \
        grep -w -e "$SIC" | \
        grep -v -e "-" | \
        python "${SCRIPT_DIR}/csvcut_replacement.py" -c 2 > "$OUTPUT_FILE"
    
    # Process final output
    if [[ -f "$FOO_LIST" ]]; then
        while IFS= read -r line; do
            second_field=$(echo "$line" | awk '{print $2}')
            matched_line=$(grep -w "$second_field" "${INPUT_DIR}/sic_code_list_from_sec.txt" || true)
            
            if [[ -n "$matched_line" ]]; then
                append_data=$(echo "$matched_line" | awk '{$1=""; print $0}' | sed 's/^[ \t]*//')
                new_line="$line $append_data"
                echo "$new_line" | tee -a "$TEMP_OUTPUT"
            else
                echo "$line" | tee -a "$TEMP_OUTPUT"
            fi
        done < "$FOO_LIST"
    fi
    
    log "Analysis complete. Output saved to: ${OUTPUT_FILE}"
    [[ -f "$TEMP_OUTPUT" ]] && cp "$TEMP_OUTPUT" "${OUTPUT_FILE%.*}_detailed.${DEFAULT_OUTPUT_SUFFIX}"
}

# Execute main function
main "$@"
