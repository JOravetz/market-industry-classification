"""Convert SEC company tickers JSON to CSV format."""

import csv
import json

# Assuming the JSON data is stored in a file called 'company_tickers.json'
with open("SEC_all_cik_company_tickers.json", "r") as file:
    data = json.load(file)

# Now, let's create a CSV file and write the data
with open("SEC_all_cik_company_tickers.csv", "w", newline="") as csvfile:
    fieldnames = ["CIK", "Ticker", "Company Name"]
    writer = csv.DictWriter(csvfile, fieldnames=fieldnames)

    writer.writeheader()
    for key, value in data.items():
        writer.writerow(
            {
                "CIK": value["cik_str"],
                "Ticker": value["ticker"],
                "Company Name": value["title"],
            }
        )

print("CSV file has been created successfully.")
