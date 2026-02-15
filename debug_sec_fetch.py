#!/usr/bin/env python3
"""Debug script to check what SEC API returns"""

import requests
import json

def main():
    SEC_COMPANY_TICKERS_URL = "https://www.sec.gov/files/company_tickers_exchange.json"
    headers = {
        'User-Agent': 'jjoravet@yahoo.com',
        'Connection': 'keep-alive',
        'Host': 'www.sec.gov',
        'Accept-Encoding': 'gzip, deflate'
    }
    
    print("Fetching data from SEC API...")
    response = requests.get(SEC_COMPANY_TICKERS_URL, headers=headers)
    response.raise_for_status()
    
    data = response.json()
    companies = data.get('data', [])
    
    print(f"Total companies from SEC API: {len(companies)}")
    print(f"First 5 companies:")
    
    for i, entry in enumerate(companies[:5]):
        print(f"  {i+1}. CIK: {entry[0]}, Name: {entry[1]}, Ticker: {entry[2]}, Exchange: {entry[3]}")
    
    print(f"Last 5 companies:")
    for i, entry in enumerate(companies[-5:], len(companies)-5):
        print(f"  {i+1}. CIK: {entry[0]}, Name: {entry[1]}, Ticker: {entry[2]}, Exchange: {entry[3]}")

if __name__ == "__main__":
    main()