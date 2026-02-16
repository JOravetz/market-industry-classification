import json
import re

import requests
from bs4 import BeautifulSoup


class OSHADataFetcher:
    def __init__(self):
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

    def parse_html(self, html_content):
        """Parse HTML to extract divisions and major groups."""
        print("Parsing main page HTML...")
        soup = BeautifulSoup(html_content, "html.parser")
        divisions = {}
        div_list = soup.find_all("li")
        start_index = next(
            (i for i, item in enumerate(div_list) if "Division A" in item.text), None
        )
        end_index = (
            next(
                (i for i, item in enumerate(div_list) if "Division J" in item.text),
                None,
            )
            + 1
        )

        for division in div_list[start_index:end_index]:
            division_name = (
                division.find("a").text if division.find("a") else "No Division Title"
            )
            print(f"Processing {division_name}...")
            major_groups = {}
            for major_group in division.find_all("ul"):
                for item in major_group.find_all("li"):
                    mg_name = (
                        item.find("a").text
                        if item.find("a")
                        else "No Major Group Title"
                    )
                    mg_url = (
                        self.base_url + item.find("a")["href"]
                        if item.find("a") and item.find("a").has_attr("href")
                        else None
                    )
                    if mg_url:
                        print(f"Fetching data for Major Group: {mg_name}")
                        mg_data = self.fetch_and_parse_major_group(mg_url)
                        major_groups[mg_name] = mg_data
                    else:
                        major_groups[mg_name] = []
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
