import requests
from bs4 import BeautifulSoup

# Define the URL
url = "https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&SIC=2834&owner=include&match=starts-with&start=0&count=40&hidefilings=0"

# Set a User-Agent header
headers = {"User-Agent": "YourCompanyName Script (email@example.com)"}

# Make the request
response = requests.get(url, headers=headers)

# Check if the request was successful
if response.status_code == 200:
    soup = BeautifulSoup(response.content, "html.parser")

    # Find the table containing the company data
    table = soup.find("table", class_="tableFile2")

    # Extract rows from the table
    rows = table.find_all("tr")[1:]  # Skipping the header row

    # Iterate over the rows and extract the relevant data
    companies = []
    for row in rows:
        columns = row.find_all("td")
        cik = columns[0].text.strip()
        company_name = columns[1].text.strip()
        state_country = columns[2].text.strip()

        companies.append(
            {"CIK": cik, "Company Name": company_name, "State/Country": state_country}
        )

    # Output the extracted data
    for company in companies:
        print(
            f"CIK: {company['CIK']}, Company Name: {company['Company Name']}, State/Country: {company['State/Country']}"
        )
else:
    print(f"Failed to retrieve the page. Status code: {response.status_code}")
