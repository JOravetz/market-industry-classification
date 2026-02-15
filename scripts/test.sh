#!/bin/bash
PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

python "${PROJECT_ROOT}/src/processors/snapshot.py" | sort -k3n | tail -500 | awk '{print $1}' | grep -v '-' > "${PROJECT_ROOT}/data/processed/snapshot.lis"
awk -F"|" 'NR==FNR {symbols[$0]; next} {gsub(/"/, "", $3); if ($3 in symbols) {gsub(/"/, "", $5); print $5}}' "${PROJECT_ROOT}/data/processed/snapshot.lis" "${PROJECT_ROOT}/data/raw/sec_data_complete_20241116_101944.csv" | sort -n | uniq -c | sort -n > "${PROJECT_ROOT}/data/processed/test.lis"
awk 'NR==FNR {desc[$1] = substr($0, index($0, $2)); next} {print $1, $2, desc[$2]}' "${PROJECT_ROOT}/data/raw/sic_code_list_from_sec.txt.ORIG" "${PROJECT_ROOT}/data/processed/test.lis"