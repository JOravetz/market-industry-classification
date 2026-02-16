import csv
import json
import logging
import time

import requests
from bs4 import BeautifulSoup

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[logging.FileHandler("sic_input_process.log"), logging.StreamHandler()],
)


def read_json_data(filename):
    """
    Reads company data from a JSON file.

    Args:
        filename (str): The path to the JSON file.

    Returns:
        dict: A dictionary mapping CIK to ticker and company name, excluding OTC exchanges.
    """
    with open(filename, "r", encoding="utf-8") as file:
        json_data = json.load(file)
        fields = json_data[
            "fields"
        ]  # List of fields like ["cik", "name", "ticker", "exchange"]
        entries = json_data[
            "data"
        ]  # List of data entries, each corresponding to the fields

        # Create a dictionary mapping CIK to a dictionary of 'Ticker' and 'Company Name'
        data = {}
        for entry in entries:
            entry_dict = dict(zip(fields, entry))
            if entry_dict["exchange"] != "OTC":  # Exclude OTC exchanges
                cik_key = str(entry_dict["cik"]).lstrip(
                    "0"
                )  # Remove leading zeros from CIK
                company_name_with_underscores = entry_dict["name"].replace(
                    " ", "_"
                )  # Replace spaces with underscores
                if "-" not in entry_dict["ticker"]:  # Filter out tickers with dashes
                    if cik_key in data:
                        data[cik_key]["Ticker"].append(entry_dict["ticker"])
                    else:
                        data[cik_key] = {
                            "Ticker": [entry_dict["ticker"]],
                            "Company Name": company_name_with_underscores,
                        }
        logging.info(f"Loaded {len(data)} companies from {filename}")
        return data


def read_sic_codes(filename):
    """
    Reads SIC codes from a text file.

    Args:
        filename (str): The path to the SIC code file.

    Returns:
        list: A list of SIC codes.
    """
    with open(filename, "r", newline="", encoding="utf-8") as file:
        next(file)  # Skip the header
        sic_codes = [line.strip().split()[0] for line in file]
    logging.info(f"Loaded {len(sic_codes)} SIC codes from {filename}")
    return sic_codes


def fetch_html(url, retries=5, backoff_factor=0.5):
    """
    Fetches HTML content from a given URL with retries and exponential backoff.

    Args:
        url (str): The URL to fetch the HTML content from.
        retries (int): The number of retry attempts. Default is 5.
        backoff_factor (float): The factor by which to back off between retries. Default is 0.5.

    Returns:
        str: The HTML content.

    Raises:
        Exception: If the page cannot be fetched after the given retries.
    """
    headers = {"User-Agent": "YourCompanyName Script (email@example.com)"}
    for attempt in range(retries):
        try:
            response = requests.get(url, headers=headers, timeout=30)
            response.raise_for_status()
            logging.info(f"Successfully fetched content from {url}")
            return response.text
        except requests.exceptions.HTTPError as e:
            logging.warning(f"HTTPError: {e}, Response Content: {response.text[:500]}")
            if 500 <= e.response.status_code < 600:
                sleep_time = backoff_factor * (2**attempt)
                logging.warning(
                    f"Server error: {e.response.status_code}, retrying in {sleep_time:.2f} seconds..."
                )
                time.sleep(sleep_time)
            else:
                raise
        except requests.exceptions.RequestException as e:
            logging.error(f"RequestException: {e}")
            raise
    raise Exception(f"Failed to fetch the page after {retries} attempts.")


def extract_cik_and_name(html_content):
    """
    Extracts CIK and company names from the HTML content.

    Args:
        html_content (str): The HTML content to parse.

    Returns:
        tuple: A list of tuples containing CIK and company name, and the BeautifulSoup object.
    """
    soup = BeautifulSoup(html_content, "html.parser")
    table = soup.find("table", {"class": "tableFile2"})
    results = []
    if table:
        table_rows = table.find_all("tr")[1:]  # Skip the header row
        for tr in table_rows:
            cik_number = (
                tr.find_all("td")[0].text.strip().lstrip("0")
            )  # Remove leading zeros from CIK
            company_name = tr.find_all("td")[1].text.strip()
            results.append((cik_number, company_name))
    else:
        logging.info("No companies found for the provided SIC code.")
    return results, soup


def process_all_pages(base_url):
    """
    Processes all pages for a given SIC code URL by following the "Next 40" pagination.

    Args:
        base_url (str): The base URL for fetching the data.

    Returns:
        list: A list of tuples containing CIK and company name.
    """
    results = []
    next_url = base_url
    while next_url:
        html_content = fetch_html(next_url)
        new_results, soup = extract_cik_and_name(html_content)
        if not new_results:
            if not results:
                logging.info(f"No data found for URL: {next_url}")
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
    logging.info(f"Extracted {len(results)} records from {base_url}")
    return results


def update_company_data_with_sic(companies_data, sic_code, extracted_data):
    """
    Updates the company data with the corresponding SIC code.

    Args:
        companies_data (dict): The dictionary containing company data.
        sic_code (str): The SIC code to update.
        extracted_data (list): The list of tuples containing CIK and company names.
    """
    for cik, name in extracted_data:
        if cik in companies_data:
            companies_data[cik]["SIC"] = sic_code
            logging.info(f"Updated {name} (CIK: {cik}) with SIC {sic_code}")
        else:
            logging.warning(f"CIK {cik} not found in initial data.")


def write_companies_data(cik_to_company, filename):
    """
    Writes the updated company data to a CSV file.

    Args:
        cik_to_company (dict): The dictionary mapping CIK to company data.
        filename (str): The output CSV file name.
    """
    with open(filename, mode="w", newline="", encoding="utf-8") as file:
        fieldnames = ["CIK", "Ticker", "Company Name", "SIC"]
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        for cik, data in cik_to_company.items():
            if "SIC" in data:
                for ticker in data["Ticker"]:
                    if len(ticker) <= 4:  # Check if the ticker is 4 characters or fewer
                        writer.writerow(
                            {
                                "CIK": cik,
                                "Ticker": ticker,
                                "Company Name": data["Company Name"],
                                "SIC": data["SIC"],
                            }
                        )
                        logging.info(
                            f"Writing {data['Company Name']} with ticker {ticker} to CSV."
                        )
                    else:
                        logging.warning(
                            f"Skipping ticker {ticker} for {data['Company Name']} as it is more than 4 characters."
                        )
            else:
                logging.warning(f"Skipping {data['Company Name']} as no SIC assigned.")


def main():
    """
    Main function that orchestrates the reading, processing, and writing of company and SIC data.
    """
    logging.info("Starting SIC input processing...")
    companies_data = read_json_data("SEC_all_cik_company_tickers.json")
    sic_codes = read_sic_codes("sic_code_list_from_sec.txt")

    for sic_code in sic_codes:
        base_url = f"https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&SIC={sic_code}&owner=exclude&match=&count=40"
        extracted_data = process_all_pages(base_url)
        if extracted_data:
            logging.info(
                f"Data fetched for SIC {sic_code}: {len(extracted_data)} records found."
            )
            update_company_data_with_sic(companies_data, sic_code, extracted_data)
        else:
            logging.info(f"No entries found for SIC {sic_code}. Skipping update.")

    write_companies_data(companies_data, "updated_SEC_all_cik_company_tickers.csv")
    logging.info("Finished processing SIC input.")


if __name__ == "__main__":
    main()
