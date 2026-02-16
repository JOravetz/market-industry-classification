#!/bin/bash

# Define input and output files
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SIC_DB="${SCRIPT_DIR}/../data/cache/sic_database.db"
inputFile="foo.lis"
outputFile="snapshot_updated.lis"

# Function to look up SIC code description from the database
lookup_sic_description() {
    local code="$1"
    local desc=""

    if [[ -f "$SIC_DB" ]]; then
        desc=$(sqlite3 "$SIC_DB" "SELECT sic_name FROM sic_codes WHERE sic_code='${code}';")
    fi

    echo "${desc:-Unknown}"
}

# Check if the output file already exists and remove it to start fresh
if [ -f "$outputFile" ]; then
    rm "$outputFile"
fi

# Read each line from the inputFile
while IFS= read -r line
do
    # Extract the second field from the line (SIC code)
    secondField=$(echo "$line" | awk '{print $2}')

    # Look up description from database
    appendData=$(lookup_sic_description "$secondField")

    # Append the data to the original line
    newLine="$line $appendData"

    # Print the new line
    echo "$newLine"

    # Append the new line to the outputFile
    echo "$newLine" >> "$outputFile"
done < "$inputFile"
