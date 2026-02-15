#!/bin/bash

# Get today's date in the format "Month Day Year"
current_date=$(date +"%b %d %Y")

# Add all changes
git add .

# Commit with a message including today's date
git commit -m "update changes to $current_date"

# Push to the main branch
git push -u origin main
