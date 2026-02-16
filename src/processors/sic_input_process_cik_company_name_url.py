"""Fetch company data from SEC EDGAR based on SIC code.

This module provides utilities for scraping SEC's EDGAR database to retrieve
CIK numbers and company names for a given Standard Industrial Classification (SIC) code.
"""

import argparse
import sys  # Import sys for exiting the script

import requests
from bs4 import BeautifulSoup


def parse_arguments():
    """Parse command line arguments for SIC code."""
    parser = argparse.ArgumentParser(
        description="Fetch company data from EDGAR based on SIC code."
    )
    parser.add_argument(
        "--sic",
        type=int,
        help="Standard Industrial Classification (SIC) code",
        required=True,
    )
    args = parser.parse_args()
    return args.sic


def fetch_html(url):
    """Fetch HTML content from a URL with proper headers."""
    headers = {
        "User-Agent": "Mozilla/5.0 (compatible; MyDataHarvester/1.0; +http://mywebsite.com/info)"
    }
    response = requests.get(url, headers=headers, timeout=30)
    response.raise_for_status()  # Raises an exception for HTTP errors
    return response.text


def extract_cik_and_name(html_content):
    """Parse HTML content and extract CIK numbers and company names."""
    # Parse the HTML content using BeautifulSoup
    soup = BeautifulSoup(html_content, "html.parser")

    # Attempt to find the table with class 'tableFile2'
    table = soup.find("table", {"class": "tableFile2"})
    results = []

    if table:
        # Extract rows, skipping the header row
        table_rows = table.find_all("tr")[1:]
        for tr in table_rows:
            # Extract CIK number and company name from the rows
            cik_number = tr.find_all("td")[0].text.strip()
            company_name = tr.find_all("td")[1].text.strip()
            results.append((int(cik_number), company_name))
    else:
        # If the table isn't found, print a message and return empty results
        print("No companies found for the provided SIC code.")
        return [], soup

    return results, soup


def process_all_pages(base_url):
    """Handle pagination and process all pages of results."""
    results = []
    next_url = base_url

    while next_url:
        html_content = fetch_html(next_url)
        new_results, soup = extract_cik_and_name(html_content)
        if not new_results and not results:  # Check if no results were ever added
            print("No company information found for the provided SIC code. Exiting...")
            sys.exit(0)

        results.extend(new_results)

        # Find the 'Next 40' button to continue to the next page
        next_button = soup.find("input", {"value": "Next 40"})
        if next_button:
            # Extract the URL for the next page from the onClick attribute
            next_page_js = next_button.get("onclick")
            next_url = "https://www.sec.gov" + next_page_js.split("'")[1].replace(
                "&amp;", "&"
            )
        else:
            break

    return results


def main():
    """Main entry point for fetching SEC data by SIC code."""
    sic_code = parse_arguments()
    base_url = f"https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&SIC={sic_code}&owner=include&match="
    extracted_data = process_all_pages(base_url)
    for cik, name in extracted_data:
        print(f"{cik},{name}")


if __name__ == "__main__":
    main()
