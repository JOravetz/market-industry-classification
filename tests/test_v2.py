import json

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
        try:
            response = requests.get(url, headers=self.headers, allow_redirects=True)
            response.raise_for_status()
            return response.text
        except requests.RequestException as e:
            print(f"Failed to retrieve data from {url}: {e}")
            return None

    def extract_and_format_industry_groups(self, html_content):
        soup = BeautifulSoup(html_content, "html.parser")
        result = {}
        title = soup.find("title").get_text()
        division_name = (
            title.split("|")[0].strip() if "|" in title else "Unknown Division"
        )
        result["Division"] = division_name

        major_group_name = soup.find("h3").get_text(strip=True)
        description_paragraphs = soup.find("h3").find_next_siblings("p", limit=2)
        description = " ".join(
            p.get_text(" ", strip=True) for p in description_paragraphs
        )
        result[major_group_name] = {"Description": description}

        industry_groups = {}
        current_group_name = None
        for element in description_paragraphs[-1].find_next_siblings():
            if element.name == "p" and "Industry Group" in element.text:
                current_group_name = element.get_text(strip=True)
                industry_groups[current_group_name] = []
            elif element.name == "ul" and current_group_name:
                industries = element.find_all("li")
                for industry in industries:
                    industry_text = industry.get_text(strip=True)
                    code, name = industry_text[:4], industry_text[4:]
                    industry_groups[current_group_name].append(
                        {"Code": code, "Name": name}
                    )

        for group_name, industries in industry_groups.items():
            result[major_group_name]["Industry Groups"] = industry_groups
        return result

    def fetch_and_process_major_groups(self, url):
        group_content = self.fetch_url_content(url)
        if group_content:
            industry_data = self.extract_and_format_industry_groups(group_content)
            return industry_data
        else:
            print(f"Failed to fetch content for URL: {url}")
            return {}


if __name__ == "__main__":
    fetcher = OSHADataFetcher()
    url = "https://www.osha.gov/data/sic-manual/major-group-01"
    result = fetcher.fetch_and_process_major_groups(url)
    print(json.dumps(result, indent=2))
