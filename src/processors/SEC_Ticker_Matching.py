import requests
from bs4 import BeautifulSoup
import pandas as pd


def fetch_sec_data(sic_code):
    url = f"https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&SIC={sic_code}&owner=include&match=&start=0&count=100&hidefilings=0"
    headers = {
        "User-Agent": "Mozilla/5.0 (compatible; MyDataHarvester/1.0; +http://mywebsite.com/info)"
    }
    response = requests.get(url, headers=headers)
    return response.text


def parse_html(html_content):
    soup = BeautifulSoup(html_content, "html.parser")
    companies = []
    for tr in soup.find_all("table", class_="tableFile2")[0].find_all("tr")[1:]:
        tds = tr.find_all("td")
        if len(tds) >= 2:
            cik = tds[0].text.strip()
            company_name = tds[1].text.strip()
            companies.append({"CIK": cik, "Company": company_name})
    return companies


def read_tickers():
    ticker_df = pd.read_csv(
        "tickers.txt",
        delimiter="|",
        names=["Ticker", "Company"],
        dtype={"Ticker": str, "Company": str},
    )
    return ticker_df


def match_companies(companies, ticker_df):
    results = []
    for company in companies:
        matches = ticker_df[
            ticker_df["Company"].str.contains(company["Company"], case=False, na=False)
        ]
        if not matches.empty:
            for index, match in matches.iterrows():
                results.append(
                    {
                        "CIK": company["CIK"],
                        "SEC Company": company["Company"],
                        "Ticker": match["Ticker"],
                        "Matched Company": match["Company"],
                    }
                )
        else:
            results.append(
                {
                    "CIK": company["CIK"],
                    "SEC Company": company["Company"],
                    "Ticker": "No ticker found",
                    "Matched Company": "No match found",
                }
            )
    return results


def main():
    sic_code = "2834"  # Example SIC code
    html_content = fetch_sec_data(sic_code)
    companies = parse_html(html_content)
    ticker_df = read_tickers()
    matched_results = match_companies(companies, ticker_df)

    for result in matched_results:
        print(
            f"CIK: {result['CIK']}, SEC Company: {result['SEC Company']}, Ticker: {result['Ticker']}, Matched Company: {result['Matched Company']}"
        )


if __name__ == "__main__":
    main()
