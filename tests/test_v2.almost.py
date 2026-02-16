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
            "Cookie": "_gid=GA1.2.1168518052.1712663986; _ga_CSLL4ZEK4L=GS1.1.1712663986.3.1.1712665620.0.0.0; _ga=GA1.1.1634513009.1712574188; _ga_THXLXTHVBH=GS1.2.1712663986.2.1.1712665620.60.0.760441577",
            "Sec-CH-UA": '"Chromium";v="123", "Not:A-Brand";v="8"',
            "Sec-CH-UA-Mobile": "?0",
            "Sec-CH-UA-Platform": '"Linux"',
            "Sec-Fetch-Dest": "document",
            "Sec-Fetch-Mode": "navigate",
            "Sec-Fetch-Site": "none",
            "Sec-Fetch-User": "?1",
            "Upgrade-Insecure-Requests": "1",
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

    def extract_major_groups(self, html_content):
        soup = BeautifulSoup(html_content, "html.parser")
        major_groups = soup.find_all(
            "a", href=True, string=lambda t: t and "Major Group" in t
        )
        return [
            (mg.get_text(strip=True), f"{self.base_url}{mg['href']}")
            for mg in major_groups
        ]

    def extract_and_format_industry_groups(self, html_content):
        soup = BeautifulSoup(html_content, "html.parser")
        result = {}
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
            result[group_name] = industries
        return result

    def fetch_and_process_major_groups(self):
        main_page_content = self.fetch_url_content(
            "https://www.osha.gov/data/sic-manual"
        )
        if main_page_content:
            major_groups = self.extract_major_groups(main_page_content)
            for text, url in major_groups:
                print(f"Fetching content for: {text}, URL: {url}")
                group_content = self.fetch_url_content(url)
                if group_content:
                    industry_data = self.extract_and_format_industry_groups(
                        group_content
                    )
                    print(json.dumps(industry_data, indent=2))
                    print(f"Successfully fetched and processed content for {text}")
                else:
                    print(f"Failed to fetch content for {text}")

    def restructure_data(self, data):
        division = "Agriculture, Forestry, And Fishing"  # This needs to be adjusted or dynamically retrieved as per actual data.
        structured_output = []
        for major_group, content in data.items():
            if "Description" in content:
                continue
            for industry_group, industries in content.items():
                for industry in industries:
                    code = industry["Code"]
                    name = industry["Name"]
                    line = f"{code} > {division} > {major_group} > {industry_group} > {name}"
                    structured_output.append(line)
        return structured_output


if __name__ == "__main__":
    fetcher = OSHADataFetcher()
    # Store fetched data for each major group in a list
    all_data = []
    main_page_content = fetcher.fetch_url_content(
        "https://www.osha.gov/data/sic-manual"
    )
    if main_page_content:
        major_groups = fetcher.extract_major_groups(main_page_content)
        for text, url in major_groups:
            print(f"Fetching content for: {text}, URL: {url}")
            group_content = fetcher.fetch_url_content(url)
            if group_content:
                industry_data = fetcher.extract_and_format_industry_groups(
                    group_content
                )
                # Instead of just printing, add the fetched data to 'all_data'
                all_data.append(industry_data)
                print(f"Successfully fetched and processed content for {text}")
            else:
                print(f"Failed to fetch content for {text}")

    # Now, restructure all fetched data
    structured_outputs = []
    for data in all_data:
        structured_output = fetcher.restructure_data(data)
        structured_outputs.extend(structured_output)  # Combine all structured outputs

    # Finally, display or save the structured output
    for line in structured_outputs:
        print(line)
