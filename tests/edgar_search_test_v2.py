import argparse
import csv
import json
import logging
import os

import requests
from bs4 import BeautifulSoup


def configure_logging():
    """Configures the logging settings."""
    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s"
    )


def parse_arguments():
    """
    Parses command-line arguments.

    Returns:
        argparse.Namespace: Parsed command-line arguments.
    """
    parser = argparse.ArgumentParser(
        description="Fetch companies from SEC EDGAR based on SIC code."
    )
    parser.add_argument(
        "--sic",
        type=int,
        default=2834,
        help="Standard Industrial Classification (SIC) code (default: 2834)",
    )
    parser.add_argument(
        "--output_format",
        choices=["html", "json", "csv"],
        default="html",
        help="Output format: html, json, or csv (default: html)",
    )
    return parser.parse_args()


def fetch_company_data(url, headers):
    """
    Fetches the company data from the SEC EDGAR website.

    Args:
        url (str): The URL to fetch data from.
        headers (dict): The headers to include in the request.

    Returns:
        BeautifulSoup: Parsed HTML content from the response.
    """
    response = requests.get(url, headers=headers)
    if response.status_code != 200:
        logging.error(
            f"Failed to retrieve the page. Status code: {response.status_code}"
        )
        return None
    return BeautifulSoup(response.content, "html.parser")


def update_links(soup, base_url):
    """
    Updates the relative links in the HTML content to absolute URLs.

    Args:
        soup (BeautifulSoup): Parsed HTML content.
        base_url (str): The base URL to prepend to the relative links.

    Returns:
        BeautifulSoup: Modified HTML content with updated links.
    """
    for a in soup.find_all("a", href=True):
        a["href"] = base_url + a["href"]
    return soup


def write_html_to_file(content, file_path):
    """
    Writes the HTML content to the specified file.

    Args:
        content (str): The HTML content to write.
        file_path (str): The file path where the content will be written.
    """
    with open(file_path, "a", encoding="utf-8") as f:
        f.write(content)
        f.write("\n\n")


def write_json_to_file(data, file_path):
    """
    Writes the JSON data to the specified file.

    Args:
        data (list): The list of dictionaries to write as JSON.
        file_path (str): The file path where the JSON data will be written.
    """
    with open(file_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4)


def write_csv_to_file(data, file_path):
    """
    Writes the CSV data to the specified file.

    Args:
        data (list): The list of dictionaries to write as CSV.
        file_path (str): The file path where the CSV data will be written.
    """
    with open(file_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["CIK", "Company Name", "State/Country"])
        writer.writeheader()
        writer.writerows(data)


def extract_company_data(table):
    """
    Extracts company data from the HTML table.

    Args:
        table (BeautifulSoup): The table containing company data.

    Returns:
        list: A list of dictionaries with CIK, company name, and state/country.
    """
    companies = []
    rows = table.find_all("tr")[1:]  # Skip header row
    for row in rows:
        columns = row.find_all("td")
        cik = columns[0].text.strip()
        company_name = columns[1].text.strip()
        state_country = columns[2].text.strip()
        companies.append(
            {"CIK": cik, "Company Name": company_name, "State/Country": state_country}
        )
    return companies


def main():
    """Main function to execute the script logic."""
    configure_logging()
    args = parse_arguments()

    base_url = "https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&SIC={sic}&owner=include&match=starts-with&start={start}&count=40&hidefilings=0"
    output_extension = args.output_format
    output_file = f"edgar_companies_{args.sic}.{output_extension}"
    sec_base_url = "https://www.sec.gov"

    # Ensure the output file is empty or create it if it doesn't exist
    open(output_file, "w").close()

    headers = {"User-Agent": "YourCompanyName Script (email@example.com)"}

    start = 0
    has_more_companies = True
    all_companies = []

    while has_more_companies:
        logging.info(f"Fetching companies starting at index {start} for SIC {args.sic}")
        url = base_url.format(sic=args.sic, start=start)
        soup = fetch_company_data(url, headers)

        if soup is None:
            break

        table = soup.find("table", class_="tableFile2")
        if not table:
            logging.info("No more tables found. Exiting.")
            break

        # Update links and extract data
        updated_soup = update_links(table, sec_base_url)
        company_data = extract_company_data(updated_soup)
        all_companies.extend(company_data)

        if args.output_format == "html":
            write_html_to_file(str(updated_soup), output_file)

        logging.info(f"Appended company data to {output_file}")

        # Check if the "Next 40" button exists to continue fetching
        next_button = soup.find("input", {"value": "Next 40"})
        if next_button:
            start += 40  # Increment the start index for the next set of companies
        else:
            has_more_companies = False  # No more pages to fetch

    # Final output based on format
    if args.output_format == "json":
        write_json_to_file(all_companies, output_file)
    elif args.output_format == "csv":
        write_csv_to_file(all_companies, output_file)

    logging.info(f"Data successfully written to {output_file}")


if __name__ == "__main__":
    main()
