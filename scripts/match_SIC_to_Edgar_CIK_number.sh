#!/usr/bin/env bash
# Match SIC codes to SEC EDGAR CIK numbers
#
# Usage:
#   bash scripts/match_SIC_to_Edgar_CIK_number.sh <SIC_CODE>
#   bash scripts/match_SIC_to_Edgar_CIK_number.sh 3571   # Electronic Computers
#   bash scripts/match_SIC_to_Edgar_CIK_number.sh 2834   # Pharmaceuticals
#
# Output: CSV lines of CIK,CompanyName (paginates through all results)

set -euo pipefail

SIC_CODE="${1:?Usage: $0 <SIC_CODE>}"

uv run python src/processors/sic_input_process_cik_company_name_url.py --sic "$SIC_CODE"
