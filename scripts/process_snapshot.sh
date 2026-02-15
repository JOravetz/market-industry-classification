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
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
DEFAULT_OUTPUT_DIR="${PROJECT_ROOT}/data/processed"
DEFAULT_INPUT_DIR="${PROJECT_ROOT}/data/raw"
SNAPSHOT_SCRIPT="${PROJECT_ROOT}/src/processors/snapshot.py"
PROCESS_SNAPSHOT_SCRIPT="${PROJECT_ROOT}/src/processors/process_snapshot.py"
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
    -h, --help             Show this help message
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
    
    # Check requirements - simplified to just check Python
    if ! command -v python &> /dev/null; then
        log "Error: Python not found"
        exit 1
    fi
    
    # Check input files
    check_input_files "$INPUT_DIR"
    
    # Use the working process_snapshot.py script instead of the broken logic
    log "Running analysis using process_snapshot.py..."
    
    if python "$PROCESS_SNAPSHOT_SCRIPT" -s "$SIC" -i "$INPUT_DIR" -o "$OUTPUT_FILE"; then
        log "Analysis complete. Output saved to: ${OUTPUT_FILE}"
        
        # Show summary if output file exists and has content
        if [[ -f "$OUTPUT_FILE" && -s "$OUTPUT_FILE" ]]; then
            local symbol_count=$(wc -l < "$OUTPUT_FILE")
            log "Successfully processed ${symbol_count} symbols for SIC ${SIC}"
        else
            log "Warning: Output file is empty or missing"
        fi
    else
        log "Error: Analysis failed"
        exit 1
    fi
}

# Execute main function
main "$@"
