import json
import logging
import os
import random
import time
from dataclasses import dataclass
from typing import Dict, List, Optional
from urllib.parse import urljoin

import pandas as pd
import requests
from bs4 import BeautifulSoup

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[
        logging.FileHandler("osha_scraper_requests.log"),
        logging.StreamHandler(),
    ],
)


@dataclass
class SICEntry:
    """Data class for SIC code entries"""

    sic_code: str
    description: str
    source_url: str

    def to_dict(self):
        return {
            "sic_code": self.sic_code,
            "description": self.description,
            "source_url": self.source_url,
        }


class OSHARequestsScraper:
    """OSHA SIC Data Scraper using requests and BeautifulSoup (no Selenium needed)"""

    def __init__(self):
        self.base_url = "https://www.osha.gov/data/sic-manual"
        self.all_data: List[SICEntry] = []
        self.session = requests.Session()
        self.setup_session()

    def setup_session(self):
        """Setup requests session with proper headers to avoid blocking"""
        # Rotate between different realistic user agents
        user_agents = [
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:109.0) Gecko/20100101 Firefox/121.0",
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.1 Safari/605.1.15",
        ]

        self.session.headers.update(
            {
                "User-Agent": random.choice(
                    user_agents
                ),  # nosec B311 -- not used for security
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7",
                "Accept-Language": "en-US,en;q=0.9",
                "Accept-Encoding": "gzip, deflate, br",
                "Connection": "keep-alive",
                "Upgrade-Insecure-Requests": "1",
                "Sec-Fetch-Dest": "document",
                "Sec-Fetch-Mode": "navigate",
                "Sec-Fetch-Site": "none",
                "Sec-Fetch-User": "?1",
                "Cache-Control": "max-age=0",
                "DNT": "1",
                "Sec-CH-UA": '"Not_A Brand";v="8", "Chromium";v="120", "Google Chrome";v="120"',
                "Sec-CH-UA-Mobile": "?0",
                "Sec-CH-UA-Platform": '"Windows"',
            }
        )

        # Set additional session options
        self.session.max_redirects = 5
        logging.info("HTTP session configured with anti-detection headers")

    def random_delay(self, min_seconds: float = 2.0, max_seconds: float = 5.0):
        """Add random delay to be respectful to the server"""
        delay = random.uniform(
            min_seconds, max_seconds
        )  # nosec B311 -- not used for security
        logging.debug(f"Waiting {delay:.2f} seconds")
        time.sleep(delay)

    def get_page_content(self, url: str, retries: int = 3) -> Optional[BeautifulSoup]:
        """Fetch and parse a web page with retry logic"""
        for attempt in range(retries):
            try:
                logging.info(f"Fetching: {url} (attempt {attempt + 1}/{retries})")

                # Add some randomization to avoid detection
                self.random_delay(1, 3)

                # Rotate user agent for each request
                user_agents = [
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                ]
                self.session.headers["User-Agent"] = random.choice(
                    user_agents
                )  # nosec B311 -- not used for security

                response = self.session.get(url, timeout=30, allow_redirects=True)

                if response.status_code == 403:
                    logging.warning(
                        f"403 Forbidden for {url}, trying different approach"
                    )
                    if attempt < retries - 1:
                        # Try with different headers
                        self.session.headers.update(
                            {
                                "Referer": "https://www.osha.gov/",
                                "Origin": "https://www.osha.gov",
                            }
                        )
                        continue

                response.raise_for_status()

                soup = BeautifulSoup(response.content, "html.parser")
                logging.debug(f"Successfully parsed page: {url}")
                return soup

            except requests.exceptions.HTTPError as e:
                if e.response.status_code == 403:
                    logging.error(
                        f"Access denied (403) for {url}. This might be due to:"
                    )
                    logging.error("1. OSHA website blocking automated requests")
                    logging.error("2. IP-based rate limiting")
                    logging.error("3. Geographic restrictions")
                    logging.error("Try accessing the URL manually in a browser first")

                    if attempt < retries - 1:
                        logging.info("Waiting longer before retry...")
                        time.sleep(10 * (attempt + 1))  # Exponential backoff
                        continue

                logging.error(f"HTTP error for {url}: {e}")

            except requests.RequestException as e:
                logging.error(f"Request error for {url}: {e}")
                if attempt < retries - 1:
                    time.sleep(5)
                    continue

            except Exception as e:
                logging.error(f"Unexpected error parsing {url}: {e}")

        return None

    def extract_division_links(self) -> List[str]:
        """Extract all division links from the main SIC manual page"""
        soup = self.get_page_content(self.base_url)
        if not soup:
            logging.warning("Could not access main page, trying alternative approach")
            return self.get_alternative_division_links()

        division_links = []

        # Look for links in various containers
        selectors = [
            '.view-content a[href*="/sic/"]',
            '.views-table a[href*="/sic/"]',
            'table a[href*="/sic/"]',
            'a[href*="/data/sic-manual/sic/"]',
            'a[href*="/sic-manual/sic/"]',
        ]

        for selector in selectors:
            elements = soup.select(selector)
            for element in elements:
                href = element.get("href")
                if href:
                    full_url = urljoin(self.base_url, href)
                    if "/sic/" in full_url and full_url not in division_links:
                        division_links.append(full_url)
                        logging.debug(f"Found division link: {full_url}")

        # If no links found, try to find them in the page text
        if not division_links:
            division_links = self.get_alternative_division_links()

        logging.info(f"Found {len(division_links)} division links")
        return division_links

    def get_alternative_division_links(self) -> List[str]:
        """Alternative method to get SIC division links when main page is blocked"""
        logging.info("Using alternative method to generate SIC division links")

        # OSHA SIC manual typically has these major divisions
        # Based on standard SIC structure
        division_codes = [
            "01",
            "02",
            "07",
            "08",
            "09",  # Agriculture, Forestry, Fishing
            "10",
            "12",
            "13",
            "14",  # Mining
            "15",
            "16",
            "17",  # Construction
            "20",
            "21",
            "22",
            "23",
            "24",
            "25",
            "26",
            "27",
            "28",
            "29",  # Manufacturing
            "30",
            "31",
            "32",
            "33",
            "34",
            "35",
            "36",
            "37",
            "38",
            "39",  # Manufacturing (cont.)
            "40",
            "41",
            "42",
            "43",
            "44",
            "45",
            "46",
            "47",
            "48",
            "49",  # Transportation, Utilities
            "50",
            "51",  # Wholesale Trade
            "52",
            "53",
            "54",
            "55",
            "56",
            "57",
            "58",
            "59",  # Retail Trade
            "60",
            "61",
            "62",
            "63",
            "64",
            "65",
            "67",  # Finance, Insurance, Real Estate
            "70",
            "72",
            "73",
            "75",
            "76",
            "78",
            "79",  # Services
            "80",
            "81",
            "82",
            "83",
            "84",
            "86",
            "87",
            "88",
            "89",  # Services (cont.)
            "91",
            "92",
            "93",
            "94",
            "95",
            "96",
            "97",
            "99",  # Public Administration
        ]

        base_sic_url = "https://www.osha.gov/data/sic-manual/sic/"
        division_links = []

        for code in division_codes:
            full_url = f"{base_sic_url}{code}"
            division_links.append(full_url)

        logging.info(f"Generated {len(division_links)} potential division links")
        return division_links

    def _find_table_in_soup(self, soup) -> Optional:
        """Find table in BeautifulSoup object using various selectors.

        Args:
            soup: BeautifulSoup object

        Returns:
            Table element or None
        """
        table_selectors = [
            "table.views-table",
            "table",
            ".view-content table",
            ".main-content table",
        ]

        for selector in table_selectors:
            table = soup.select_one(selector)
            if table:
                logging.debug(f"Found table using selector: {selector}")
                return table

        return None

    def _is_valid_sic_row(self, cells: list, row_index: int) -> bool:
        """Check if table row contains valid SIC data.

        Args:
            cells: List of table cells
            row_index: Row index (0 is header)

        Returns:
            True if row should be processed
        """
        return len(cells) >= 2 and row_index != 0

    def _extract_sic_entry_from_row(
        self, cells: list, division_url: str
    ) -> Optional[SICEntry]:
        """Extract SIC entry from table row cells.

        Args:
            cells: List of table cells
            division_url: Source URL

        Returns:
            SICEntry or None if invalid
        """
        sic_code = cells[0].get_text(strip=True)
        description = cells[1].get_text(strip=True)

        # Validate data
        if sic_code and description and sic_code.replace(".", "").isdigit():
            return SICEntry(
                sic_code=sic_code,
                description=description,
                source_url=division_url,
            )

        return None

    def extract_sic_data_from_division(self, division_url: str) -> List[SICEntry]:
        """Extract SIC codes and descriptions from a specific division page"""
        soup = self.get_page_content(division_url)
        if not soup:
            return []

        # Find table
        table = self._find_table_in_soup(soup)
        if not table:
            logging.warning(f"No table found on {division_url}")
            return []

        # Extract data from table rows
        rows = table.find_all("tr")
        logging.debug(f"Found {len(rows)} rows in table")

        sic_entries = []
        for i, row in enumerate(rows):
            try:
                cells = row.find_all(["td", "th"])

                if not self._is_valid_sic_row(cells, i):
                    continue

                entry = self._extract_sic_entry_from_row(cells, division_url)
                if entry:
                    sic_entries.append(entry)

            except Exception as e:
                logging.debug(f"Error processing row {i}: {e}")
                continue

        logging.info(f"Extracted {len(sic_entries)} entries from {division_url}")
        return sic_entries

    def save_progress(self, filename: str = "sic_data_progress.json"):
        """Save current progress to prevent data loss"""
        try:
            data_dict = [entry.to_dict() for entry in self.all_data]
            with open(filename, "w", encoding="utf-8") as f:
                json.dump(data_dict, f, ensure_ascii=False, indent=2)
            logging.info(f"Progress saved to {filename} ({len(self.all_data)} entries)")
        except Exception as e:
            logging.error(f"Error saving progress: {e}")

    def load_progress(self, filename: str = "sic_data_progress.json") -> bool:
        """Load existing progress if available"""
        try:
            if not os.path.exists(filename):
                logging.info("No progress file found, starting fresh")
                return False

            with open(filename, "r", encoding="utf-8") as f:
                data = json.load(f)
                self.all_data = [
                    SICEntry(
                        sic_code=item["sic_code"],
                        description=item["description"],
                        source_url=item["source_url"],
                    )
                    for item in data
                ]
            logging.info(f"Loaded {len(self.all_data)} entries from {filename}")
            return True
        except Exception as e:
            logging.error(f"Error loading progress: {e}")
            return False

    def validate_data(self) -> Dict[str, int]:
        """Validate the quality of extracted data"""
        stats = {
            "total_entries": len(self.all_data),
            "empty_codes": 0,
            "empty_descriptions": 0,
            "duplicate_codes": 0,
            "invalid_codes": 0,
        }

        seen_codes = set()

        for entry in self.all_data:
            # Check for empty codes
            if not entry.sic_code or entry.sic_code.strip() == "":
                stats["empty_codes"] += 1
                continue

            # Check for duplicates
            if entry.sic_code in seen_codes:
                stats["duplicate_codes"] += 1
            else:
                seen_codes.add(entry.sic_code)

            # Check for empty descriptions
            if not entry.description or entry.description.strip() == "":
                stats["empty_descriptions"] += 1

            # Check for invalid code format
            if not entry.sic_code.replace(".", "").isdigit():
                stats["invalid_codes"] += 1

        logging.info(f"Data validation: {stats}")
        return stats

    def save_final_output(self):
        """Save the final extracted data to CSV and JSON files"""
        try:
            if not self.all_data:
                logging.warning("No data to save")
                return

            # Convert to list of dictionaries
            data_dicts = [entry.to_dict() for entry in self.all_data]

            # Save CSV
            df = pd.DataFrame(data_dicts)
            csv_filename = "sic_manual_data_requests.csv"
            df.to_csv(csv_filename, index=False)
            logging.info(f"Data saved to {csv_filename}")

            # Save JSON
            json_filename = "sic_manual_data_requests.json"
            with open(json_filename, "w", encoding="utf-8") as f:
                json.dump(data_dicts, f, ensure_ascii=False, indent=2)
            logging.info(f"Data saved to {json_filename}")

            # Generate summary
            self.generate_summary_report()

        except Exception as e:
            logging.error(f"Error saving final output: {e}")

    def generate_summary_report(self):
        """Generate a summary report of the scraped data"""
        try:
            total_codes = len(self.all_data)
            unique_codes = len(set(entry.sic_code for entry in self.all_data))

            # Division analysis
            divisions = {}
            for entry in self.all_data:
                if entry.sic_code and entry.sic_code.replace(".", "").isdigit():
                    # Get first digit or two digits for division
                    division_key = (
                        entry.sic_code[:2]
                        if len(entry.sic_code) >= 2
                        else entry.sic_code[:1]
                    )
                    divisions[division_key] = divisions.get(division_key, 0) + 1

            # Create report
            report = f"""
OSHA SIC Data Scraping Summary Report
====================================
Generated: {time.strftime('%Y-%m-%d %H:%M:%S')}
Scraper: HTTP Requests + BeautifulSoup

Data Statistics:
- Total SIC codes extracted: {total_codes}
- Unique SIC codes: {unique_codes}
- Duplicate codes: {total_codes - unique_codes}

Top Divisions by Code Count:
"""

            for division, count in sorted(
                divisions.items(), key=lambda x: x[1], reverse=True
            )[:10]:
                report += f"- Division {division}: {count} codes\n"

            # Save report
            with open("scraping_summary_report.txt", "w") as f:
                f.write(report)

            logging.info("Summary report generated")
            print(report)

        except Exception as e:
            logging.error(f"Error generating summary: {e}")

    def run(self):
        """Main execution method"""
        try:
            logging.info("Starting OSHA SIC data scraping with HTTP requests")

            # Load existing progress
            self.load_progress()

            # Get division links
            division_links = self.extract_division_links()
            if not division_links:
                logging.error("No division links found. Exiting.")
                return False

            # Track processed URLs to avoid duplicates
            processed_urls = set(entry.source_url for entry in self.all_data)

            # Process each division
            for i, division_url in enumerate(division_links, 1):
                if division_url in processed_urls:
                    logging.info(f"Skipping already processed: {division_url}")
                    continue

                logging.info(
                    f"Processing division {i}/{len(division_links)}: {division_url}"
                )

                division_data = self.extract_sic_data_from_division(division_url)

                if division_data:
                    self.all_data.extend(division_data)
                    self.save_progress()
                else:
                    logging.warning(f"No data extracted from {division_url}")

                # Respectful delay
                self.random_delay(2, 4)

            # Final processing
            if self.all_data:
                self.validate_data()
                self.save_final_output()
                logging.info("🎉 Scraping completed successfully!")
                return True
            else:
                logging.warning("No data was extracted")
                return False

        except Exception as e:
            logging.error(f"Error in main execution: {e}")
            return False
        finally:
            self.session.close()
            logging.info("HTTP session closed")


def test_osha_access():
    """Test function to check OSHA website accessibility"""
    print("🔍 Testing OSHA website accessibility...")

    test_urls = [
        "https://www.osha.gov",
        "https://www.osha.gov/data/sic-manual",
        "https://www.osha.gov/data/sic-manual/sic/20",
    ]

    session = requests.Session()
    session.headers.update(
        {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.9",
        }
    )

    for url in test_urls:
        try:
            print(f"Testing: {url}")
            response = session.get(url, timeout=15)
            print(f"  Status: {response.status_code}")
            print(f"  Size: {len(response.content)} bytes")

            if response.status_code == 200:
                print("  ✅ Accessible")
            elif response.status_code == 403:
                print("  ❌ Access Forbidden (403)")
                print("     This might be due to:")
                print("     - Bot detection")
                print("     - IP blocking")
                print("     - Geographic restrictions")
            else:
                print(f"  ⚠️  Status code: {response.status_code}")

        except Exception as e:
            print(f"  ❌ Error: {e}")

        print()

    session.close()


def main():
    """Main function to run the scraper"""
    try:
        # First test accessibility
        test_osha_access()

        # Ask user if they want to continue
        response = (
            input("Do you want to continue with scraping? (y/n): ").lower().strip()
        )
        if response != "y":
            print("Scraping cancelled by user")
            return

        scraper = OSHARequestsScraper()
        success = scraper.run()

        if success:
            print("\n✅ OSHA SIC data scraping completed successfully!")
            print("📁 Check the following files:")
            print("   - sic_manual_data_requests.csv")
            print("   - sic_manual_data_requests.json")
            print("   - scraping_summary_report.txt")
        else:
            print("\n❌ Scraping failed - check the log file for details")

    except Exception as e:
        logging.error(f"Critical error: {e}")
        print(f"\n💥 Critical error: {e}")


if __name__ == "__main__":
    # Add command line option for testing only
    import sys

    if len(sys.argv) > 1 and sys.argv[1] == "test":
        test_osha_access()
    else:
        main()
