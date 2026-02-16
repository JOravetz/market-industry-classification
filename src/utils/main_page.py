"""OSHA SIC Manual data fetcher and parser.

This module scrapes the OSHA SIC Manual website to extract division,
major group, and industry code information.
"""

import json
import re

import requests
from bs4 import BeautifulSoup


class OSHADataFetcher:
    """Fetcher for OSHA SIC Manual data."""

    def __init__(self):
        """Initialize OSHA data fetcher with base URL and headers."""
        self.base_url = "https://www.osha.gov"
        self.headers = {
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7",
            "Accept-Language": "en-US,en;q=0.9",
            "Cache-Control": "max-age=0",
            "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36",
        }

    def fetch_url_content(self, url):
        """Fetch content for any given URL."""
        print(f"Fetching content from URL: {url}")
        try:
            response = requests.get(
                url, headers=self.headers, allow_redirects=True, timeout=30
            )
            response.raise_for_status()
            return response.text
        except requests.RequestException as e:
            print(f"Failed to retrieve data from {url}: {e}")
            return None

    def fetch_and_process_divisions_and_major_groups(self):
        """Fetch and process each major group's URL from the SIC Manual."""
        print("Starting to process divisions and major groups...")
        main_page_content = self.fetch_url_content(f"{self.base_url}/data/sic-manual")
        if main_page_content:
            return self.parse_html(main_page_content)
        else:
            return {}

    def _find_division_range(self, div_list: list) -> tuple:
        """Find the range of division elements in the list.

        Args:
            div_list: List of BeautifulSoup elements

        Returns:
            Tuple of (start_index, end_index)
        """
        start_index = next(
            (i for i, item in enumerate(div_list) if "Division A" in item.text), None
        )
        end_index = next(
            (i for i, item in enumerate(div_list) if "Division J" in item.text), None
        )

        if end_index is not None:
            end_index += 1

        return start_index, end_index

    def _get_division_name(self, division) -> str:
        """Extract division name from element.

        Args:
            division: BeautifulSoup division element

        Returns:
            Division name string
        """
        anchor = division.find("a")
        return anchor.text if anchor else "No Division Title"

    def _get_major_group_info(self, item) -> tuple:
        """Extract major group name and URL from element.

        Args:
            item: BeautifulSoup list item element

        Returns:
            Tuple of (name, url)
        """
        anchor = item.find("a")

        if not anchor:
            return "No Major Group Title", None

        mg_name = anchor.text
        mg_url = None

        if anchor.has_attr("href"):
            mg_url = self.base_url + anchor["href"]

        return mg_name, mg_url

    def _process_major_groups(self, division) -> dict:
        """Process all major groups within a division.

        Args:
            division: BeautifulSoup division element

        Returns:
            Dictionary of major groups and their data
        """
        major_groups = {}

        for major_group in division.find_all("ul"):
            for item in major_group.find_all("li"):
                mg_name, mg_url = self._get_major_group_info(item)

                if mg_url:
                    print(f"Fetching data for Major Group: {mg_name}")
                    mg_data = self.fetch_and_parse_major_group(mg_url)
                    major_groups[mg_name] = mg_data
                else:
                    major_groups[mg_name] = []

        return major_groups

    def parse_html(self, html_content):
        """Parse HTML to extract divisions and major groups."""
        print("Parsing main page HTML...")
        soup = BeautifulSoup(html_content, "html.parser")
        divisions = {}
        div_list = soup.find_all("li")

        start_index, end_index = self._find_division_range(div_list)

        for division in div_list[start_index:end_index]:
            division_name = self._get_division_name(division)
            print(f"Processing {division_name}...")
            major_groups = self._process_major_groups(division)
            divisions[division_name] = major_groups

        return divisions

    def fetch_and_parse_major_group(self, url):
        """Fetch and parse major group to extract Industry Groups and Sub-Groups."""
        content = self.fetch_url_content(url)
        if content:
            print(f"Parsing data for URL: {url}")
            soup = BeautifulSoup(content, "html.parser")
            paragraphs = soup.find_all("p")
            result = []
            for para in paragraphs:
                next_sibling = para.find_next_sibling()
                if next_sibling and next_sibling.name == "ul":
                    group_title = para.get_text(strip=True)
                    industries = [
                        {
                            "Code": re.match(r"\d+", li.get_text()).group(),
                            "Name": re.sub(r"^\d+\s+", "", li.get_text()).strip(),
                        }
                        for li in next_sibling.find_all("li")
                        if re.match(r"\d+", li.get_text())
                    ]
                    result.append(
                        {"industry_group": group_title, "industries": industries}
                    )
            return result
        else:
            return []

    def to_json(self, data):
        """Convert dictionary data to JSON."""
        return json.dumps(data, indent=4)


if __name__ == "__main__":
    fetcher = OSHADataFetcher()
    divisions_data = fetcher.fetch_and_process_divisions_and_major_groups()
    json_data = fetcher.to_json(divisions_data)
    print(json_data)

    # Writing the JSON data to disk
    with open("sic_data.json", "w", encoding="ascii") as f:
        f.write(json_data)
        print("Data successfully written to sic_data.json")
