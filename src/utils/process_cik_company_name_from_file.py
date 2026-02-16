"""Extract CIK numbers and company names from SEC HTML filing tables."""

from bs4 import BeautifulSoup


def extract_cik_and_name(file_path):
    """Parse an SEC HTML table file and return (CIK, company_name) pairs."""
    # Open and read the HTML file
    with open(file_path, "r", encoding="utf-8") as file:
        html_content = file.read()

    # Parse the HTML content using BeautifulSoup
    soup = BeautifulSoup(html_content, "html.parser")

    # Find all table rows in the table with class 'tableFile2'
    table_rows = soup.find("table", {"class": "tableFile2"}).find_all("tr")[
        1:
    ]  # skip header row

    results = []
    for tr in table_rows:
        # Extract CIK number and company name from the rows
        cik_number = tr.find_all("td")[0].text.strip()
        company_name = tr.find_all("td")[1].text.strip()
        results.append((cik_number, company_name))

    return results


# File path to your HTML file
file_path = "stuff1"

# Get results
extracted_data = extract_cik_and_name(file_path)
for cik, name in extracted_data:
    print(f"{cik},{name}")
