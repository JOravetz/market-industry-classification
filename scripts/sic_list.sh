#!/bin/bash

# Get script directory
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
INPUT_DIR="${SCRIPT_DIR}/../input"
OUTPUT_DIR="${SCRIPT_DIR}/output"

# Initialize a variable for the SIC number
SIC=""

# Parse options
while getopts "s:a" opt; do
  case $opt in
    s)
      SIC=$OPTARG
      ;;
    a)
      GET_ALL=true
      ;;
    \?)
      echo "Invalid option: -$OPTARG" >&2
      exit 1
      ;;
  esac
done

# Initialize GET_ALL if not set
GET_ALL=${GET_ALL:-false}

# Check if SIC number is provided
if [ -z "$SIC" ]; then
  echo "Usage: $0 -s <SIC number> [-a]"
  echo "Options:"
  echo "  -s SIC  SIC number to filter"
  echo "  -a      Get ALL companies for this SIC (default: top 500 from snapshot)"
  exit 1
fi

# GET_ALL is already set by getopts above

# Create output directory if it doesn't exist
mkdir -p "$OUTPUT_DIR"

if [ "$GET_ALL" = true ]; then
  # Get ALL companies for this SIC code, not just from snapshot
  echo "Getting all companies for SIC $SIC..."
  grep -w "$SIC" "${INPUT_DIR}/updated_SEC_all_cik_company_tickers.csv" | \
    grep -v -e "-" | \
    python "${SCRIPT_DIR}/csvcut_replacement.py" -c 2 > "${OUTPUT_DIR}/${SIC}.lis"
else
  # Check if snapshot.lis exists, use from data/processed or generate it
  SNAPSHOT_LIST="${SCRIPT_DIR}/../data/processed/snapshot.lis"
  if [[ ! -f "$SNAPSHOT_LIST" ]]; then
    echo "Error: snapshot.lis not found at $SNAPSHOT_LIST"
    echo "Please run process_snapshot.sh first to generate the snapshot list"
    exit 1
  fi

  # Run the grep and csvcut commands with the provided SIC number
  grep -wf "$SNAPSHOT_LIST" "${INPUT_DIR}/updated_SEC_all_cik_company_tickers.csv" | \
    grep -w -e $SIC | \
    grep -v -e "-" | \
    python "${SCRIPT_DIR}/csvcut_replacement.py" -c 2 > "${OUTPUT_DIR}/${SIC}.lis"
fi

RESULT_COUNT=$(wc -l < "${OUTPUT_DIR}/${SIC}.lis")
echo "Output saved to: ${OUTPUT_DIR}/${SIC}.lis (${RESULT_COUNT} companies)"
