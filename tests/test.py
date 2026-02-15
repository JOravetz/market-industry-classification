import requests
from bs4 import BeautifulSoup


def sec_get_webpage(url):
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
        response = requests.get(url, headers=headers)
        response.raise_for_status()  # This will raise an exception for HTTP errors
        return response.text
    except requests.RequestException as e:
        print(e)
        return None


def sec_parse_html(html_content, keyword):
    try:
        soup = BeautifulSoup(html_content, "html.parser")
        elements = soup.find_all(keyword)
        return [element.get_text(strip=True) for element in elements]
    except Exception as e:
        print(e)
        return []


def get_ind(id, code):
    url = f"https://www.osha.gov/pls/imis/sic_manual"
    webpage_content = sec_get_webpage(url)
    print(webpage_content)
    import sys

    sys.exit(0)
    div_content = sec_parse_html(webpage_content, "div")

    # Finding the start and end points for the desired data segment
    start_index = next(
        (i for i, item in enumerate(div_content) if f"Industry Group {code}" in item),
        None,
    )
    end_index = next(
        (
            i
            for i, item in enumerate(div_content)
            if "SIC Search Division Structure" in item
        ),
        None,
    )

    if start_index is not None and end_index is not None:
        relevant_content = div_content[start_index:end_index]
    else:
        relevant_content = []

    data = [["Code", "Industry Group", "Industry"]]
    current_group = ""

    for item in relevant_content:
        if "Industry Group" in item:
            current_group = " ".join(item.split()[3:])  # Skipping "Industry Group XYZ:"
        else:
            parts = item.split()
            code = parts[0]
            industry = " ".join(parts[1:])
            data.append([code, current_group, industry])

    return data


def sec_osha():
    url = "https://www.osha.gov/data/sic_manual"
    webpage_content = sec_get_webpage(url)
    div_content = sec_parse_html(webpage_content, "div")

    # Identifying the sections for Division and Major Groups
    division_start = next(
        (i for i, item in enumerate(div_content) if "SIC Division Structure" in item),
        None,
    )
    major_group_end = next(
        (i for i, item in enumerate(div_content) if "Major Group 99" in item), None
    )

    if division_start is not None and major_group_end is not None:
        relevant_content = div_content[division_start + 1 : major_group_end]
    else:
        relevant_content = []

    sic_table = [["Code", "Division", "Major Group", "Industry Group", "Industry"]]

    division = ""
    for item in relevant_content:
        if ":" in item:
            if "Division" in item:
                division = item.split(": ")[1]
            else:
                parts = item.split(": ")
                major_group = parts[1]
                code = parts[0].split()[2]
                id = parts[0].split("id=")[-1]
                industry_group_data = get_ind(id, code)
                for row in industry_group_data[1:]:  # Skip header row
                    sic_table.append([row[0], division, major_group, row[1], row[2]])

    return sic_table


# Example usage
sic_data = sec_osha()
for row in sic_data[:5]:  # Printing the first 5 rows as an example
    print(row)
