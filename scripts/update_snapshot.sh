#!/bin/bash

# Define input and output files
inputFile="foo.lis"
codeListFile="sic_code_list_from_sec.txt"
outputFile="snapshot_updated.lis"

# Check if the output file already exists and remove it to start fresh
if [ -f "$outputFile" ]; then
    rm "$outputFile"
fi

# Read each line from the inputFile
while IFS= read -r line
do
    # Extract the second field from the line
    secondField=$(echo "$line" | awk '{print $2}')
    
    # Grep for the secondField as a whole word in the codeListFile
    matchedLine=$(grep -w "$secondField" "$codeListFile")
    
    if [ -n "$matchedLine" ]; then
        # Extract all fields from the matched line except the first one
        appendData=$(echo "$matchedLine" | awk '{$1=""; print $0}' | sed 's/^[ \t]*//')
        
        # Append the data to the original line
        newLine="$line $appendData"
        
        # Print the new line
        echo "$newLine"
        
        # Append the new line to the outputFile
        echo "$newLine" >> "$outputFile"
    else
        # If no match is found, just append the original line to the outputFile
        echo "$line" >> "$outputFile"
    fi
done < "$inputFile"

