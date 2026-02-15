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
    # Continue processing the soup object as needed
    print(soup.prettify())
else:
    print(f"Failed to retrieve the page. Status code: {response.status_code}")
