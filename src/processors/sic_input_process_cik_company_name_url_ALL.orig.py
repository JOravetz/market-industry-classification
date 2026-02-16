"""Batch process SEC EDGAR data for all SIC codes.

This module fetches company data from SEC EDGAR for multiple SIC codes and
updates company records with their SIC classifications.
"""

import csv
import json

import requests
from bs4 import BeautifulSoup


def read_json_data(filename):
    """Read and parse JSON data containing company information."""
    with open(filename, "r", encoding="utf-8") as file:
        data = json.load(file)
        return {
            str(item["cik_str"]).lstrip("0"): {
                "Ticker": item["ticker"],
                "Company Name": item["title"],
            }
            for item in data.values()
        }


def read_sic_codes(filename):
    """Read SIC codes from text file."""
    with open(filename, "r", newline="", encoding="utf-8") as file:
        next(file)  # Skip the header
        return [line.strip().split()[0] for line in file]


def fetch_html(url):
    """Fetch HTML content from URL."""
    headers = {"User-Agent": "Mozilla/5.0"}
    response = requests.get(url, headers=headers, timeout=30)
    response.raise_for_status()
    return response.text


def extract_cik_and_name(html_content):
    """Extract CIK numbers and company names from HTML."""
    soup = BeautifulSoup(html_content, "html.parser")
    table = soup.find("table", {"class": "tableFile2"})
    results = []
    if table:
        table_rows = table.find_all("tr")[1:]
        for tr in table_rows:
            # Remove leading zeros when extracting CIK numbers
            cik_number = tr.find_all("td")[0].text.strip().lstrip("0")
            company_name = tr.find_all("td")[1].text.strip()
            results.append((cik_number, company_name))
    else:
        print("No companies found for the provided SIC code.")
    return results, soup


def process_all_pages(base_url):
    """Process all pages of paginated results."""
    results = []
    next_url = base_url
    while next_url:
        html_content = fetch_html(next_url)
        new_results, soup = extract_cik_and_name(html_content)
        if not new_results:
            if not results:
                print("No data found for URL:", next_url)
                return []  # Return an empty list instead of raising an error
            break

        results.extend(new_results)
        next_button = soup.find("input", {"value": "Next 40"})
        if next_button:
            next_page_js = next_button.get("onclick")
            next_url = "https://www.sec.gov" + next_page_js.split("'")[1].replace(
                "&amp;", "&"
            )
        else:
            break
    return results


def main():
    """Process all SIC codes and update company data."""
    companies_data = read_json_data("SEC_all_cik_company_tickers.json")
    sic_codes = read_sic_codes("sic_code_list_from_sec.txt")

    print(f"Read {len(companies_data)} companies from JSON.")
    print(f"Read {len(sic_codes)} SIC codes.")

    for sic_code in sic_codes:
        base_url = f"https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&SIC={sic_code}&owner=exclude&match=&count=40"
        extracted_data = process_all_pages(base_url)
        if extracted_data:
            print(
                f"Data fetched for SIC {sic_code}: {len(extracted_data)} records found."
            )
            for cik, name in extracted_data:
                if cik in companies_data:
                    companies_data[cik]["SIC"] = sic_code
                    print(f"Updated {name} (CIK: {cik}) with SIC {sic_code}")
                else:
                    print(f"CIK {cik} not found in initial data.")
        else:
            print(f"No entries found for SIC {sic_code}. Skipping update.")

    write_companies_data(companies_data, "updated_SEC_all_cik_company_tickers.csv")


def write_companies_data(cik_to_company, filename):
    """Write company data with SIC codes to CSV file."""
    with open(filename, mode="w", newline="", encoding="utf-8") as file:
        fieldnames = ["CIK", "Ticker", "Company Name", "SIC"]
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        for cik, data in cik_to_company.items():
            if "SIC" in data:
                writer.writerow(
                    {
                        "CIK": cik,
                        "Ticker": data["Ticker"],
                        "Company Name": data["Company Name"],
                        "SIC": data["SIC"],
                    }
                )
                print(f"Writing {data['Company Name']} to CSV.")
            else:
                print(f"Skipping {data['Company Name']} as no SIC assigned.")


if __name__ == "__main__":
    main()
