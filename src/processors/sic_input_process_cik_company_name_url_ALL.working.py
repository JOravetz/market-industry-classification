"""Batch process SEC EDGAR data for all SIC codes with retry logic.

This module fetches company data from SEC EDGAR for multiple SIC codes with
exponential backoff retry strategy and writes results to CSV.
"""

import csv
import json
import time

import requests
from bs4 import BeautifulSoup


def read_json_data(filename):
    """Read and parse JSON data containing company information with filtering."""
    with open(filename, "r", encoding="utf-8") as file:
        json_data = json.load(file)
        fields = json_data[
            "fields"
        ]  # List of fields such as ["cik", "name", "ticker", "exchange"]
        entries = json_data[
            "data"
        ]  # List of data entries, each corresponding to the fields

        # Create a dictionary that maps CIK (with leading zeros removed) to a dictionary of 'Ticker' and 'Company Name'
        data = {}
        for entry in entries:
            entry_dict = dict(zip(fields, entry))
            # Check if the exchange is not 'OTC'
            if entry_dict["exchange"] != "OTC":
                # Remove leading zeros from the CIK number
                cik_key = str(entry_dict["cik"]).lstrip("0")
                # Replace spaces with underscores in the company name
                company_name_with_underscores = entry_dict["name"].replace(" ", "_")
                # Filter out tickers with dashes
                if "-" not in entry_dict["ticker"]:
                    # Append ticker to existing data if multiple tickers exist for the same CIK
                    if cik_key in data:
                        data[cik_key]["Ticker"].append(entry_dict["ticker"])
                    else:
                        data[cik_key] = {
                            "Ticker": [entry_dict["ticker"]],
                            "Company Name": company_name_with_underscores,
                        }
        return data


def read_sic_codes(filename):
    """Read SIC codes from text file."""
    with open(filename, "r", newline="", encoding="utf-8") as file:
        next(file)  # Skip the header
        return [line.strip().split()[0] for line in file]


def fetch_html(url, retries=5, backoff_factor=0.5):
    """Fetch HTML content with exponential backoff retry strategy."""
    headers = {"User-Agent": "YourCompanyName Script (email@example.com)"}
    for attempt in range(retries):
        try:
            response = requests.get(url, headers=headers, timeout=30)
            response.raise_for_status()
            return response.text
        except requests.exceptions.HTTPError as e:
            print(f"HTTPError: {e}")
            print(
                f"Response Content: {response.text[:500]}"
            )  # Print the first 500 characters of the response content
            if 500 <= e.response.status_code < 600:
                sleep_time = backoff_factor * (2**attempt)
                print(
                    f"Server error: {e.response.status_code}, retrying in {sleep_time:.2f} seconds..."
                )
                time.sleep(sleep_time)
            else:
                raise
        except requests.exceptions.RequestException as e:
            print(f"RequestException: {e}")
            raise
    raise Exception(f"Failed to fetch the page after {retries} attempts.")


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
                for ticker in data["Ticker"]:
                    # Check if the ticker is 4 characters or fewer
                    if len(ticker) <= 4:
                        writer.writerow(
                            {
                                "CIK": cik,
                                "Ticker": ticker,
                                "Company Name": data["Company Name"],
                                "SIC": data["SIC"],
                            }
                        )
                        print(
                            f"Writing {data['Company Name']} with ticker {ticker} to CSV."
                        )
                    else:
                        print(
                            f"Skipping ticker {ticker} for {data['Company Name']} as it is more than 4 characters."
                        )
            else:
                print(f"Skipping {data['Company Name']} as no SIC assigned.")


if __name__ == "__main__":
    main()
