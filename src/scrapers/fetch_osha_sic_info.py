"""Fetch and parse SIC classification data from the OSHA website."""

import requests
from bs4 import BeautifulSoup


def sec_get_webpage(url):
    """Fetch a webpage and return its HTML content."""
    headers = {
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
    try:
        response = requests.get(url, headers=headers, timeout=30)
        response.raise_for_status()  # This will raise an exception for HTTP errors
        return response.text
    except requests.RequestException as e:
        print(e)
        return None


def sec_parse_html(html_content, keyword="div"):
    """Extract text from all matching HTML elements."""
    try:
        soup = BeautifulSoup(html_content, "html.parser")
        elements = soup.find_all(keyword)
        return [element.get_text(strip=True) for element in elements]
    except Exception as e:
        print(e)
        return []


def sec_osha():
    """Fetch and display SIC manual data from the OSHA website."""
    url = "https://www.osha.gov/data/sic-manual"
    webpage_content = sec_get_webpage(url)
    if not webpage_content:
        print("Failed to retrieve webpage content.")
        return []

    soup = BeautifulSoup(webpage_content, "html.parser")

    # Assuming 'div' contains the necessary data. Adjust based on actual page structure.
    div_content = soup.find_all("div")

    # Logic to parse the div_content as per your requirements.
    # For demonstration, let's print the first few 'div' elements.
    for div in div_content[:5]:
        print(div.get_text(strip=True))

    # Implement the specific logic here to extract SIC codes and related data.
    # This might involve iterating over div_content or other elements,
    # extracting text, and structuring it into a format like sic_table.


# Example usage
sec_osha()
