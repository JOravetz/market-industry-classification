import sys
import time

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By


def setup_chrome_driver():
    """Set up Chrome driver with SEC-specific options"""
    chrome_options = Options()
    chrome_options.add_argument("--headless=new")
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")
    chrome_options.add_argument("--disable-blink-features=AutomationControlled")
    chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
    chrome_options.add_experimental_option("useAutomationExtension", False)
    chrome_options.add_argument(
        "--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/130.0.0.0 Safari/537.36"
    )

    try:
        service = Service()
        driver = webdriver.Chrome(service=service, options=chrome_options)
        driver.set_page_load_timeout(30)
        return driver
    except Exception as e:
        print(f"Error setting up Chrome driver: {str(e)}")
        return None


def get_office_mappings():
    """Define the office mappings for SIC codes"""
    office_mappings = {
        # Agricultural and Basic Industries (100-999)
        range(100, 1000): "Industrial Applications and Services",
        # Mining and Energy (1000-1499)
        range(1000, 1500): "Office of Energy & Transportation",
        # Construction (1500-1799)
        range(1500, 1800): "Office of Trade & Services",
        # Manufacturing (2000-3999)
        range(2000, 2800): "Office of Manufacturing",
        range(2800, 2833): "Industrial Applications and Services",
        range(2833, 2837): "Office of Life Sciences",
        range(2840, 2900): "Office of Trade & Services",
        range(2911, 3000): "Office of Energy & Transportation",
        range(3011, 3500): "Office of Manufacturing",
        range(3510, 3600): "Office of Technology",
        range(3600, 3800): "Office of Manufacturing",
        range(3810, 3900): "Office of Trade & Services",
        range(3910, 4000): "Office of Manufacturing",
        # Transportation and Utilities (4000-4999)
        range(4000, 4800): "Office of Energy & Transportation",
        range(4812, 4900): "Office of Technology",
        range(4900, 5000): "Office of Energy & Transportation",
        # Trade and Services (5000-5999)
        range(5000, 6000): "Office of Trade & Services",
        # Finance and Real Estate (6000-6799)
        range(6000, 6800): "Office of Trade & Services",
        # Services (7000-8999)
        range(7000, 7370): "Office of Trade & Services",
        range(7370, 7377): "Office of Technology",
        range(7377, 8000): "Office of Trade & Services",
        range(8000, 8100): "Industrial Applications and Services",
        range(8100, 9000): "Office of Trade & Services",
        # International and Others (9000-9999)
        range(9000, 10000): "Office of Trade & Services",
    }

    # Special case mappings
    special_cases = {
        "6189": "Office of Structured Finance",
        "6199": "Office of Finance or Office of Crypto Assets",
        "6221": "Office of Crypto Assets",
        "8880": "Office of International Corp Fin",
        "8888": "Office of International Corp Fin",
        "9721": "Office of International Corp Fin",
    }

    return office_mappings, special_cases


def get_industry_mappings():
    """Define the industry title mappings for SIC codes"""
    industry_mappings = {
        # Agricultural and Basic Industries
        range(100, 1000): "Industrial Applications and Services",
        # Mining and Energy
        range(1000, 1500): "Office of Energy & Transportation",
        # Construction
        range(1500, 1800): "Office of Real Estate & Construction",
        # Manufacturing
        range(2000, 2800): "Office of Manufacturing",
        range(2800, 2833): "Industrial Applications and Services",
        range(2833, 2837): "Office of Life Sciences",
        range(2840, 2900): "Industrial Applications and Services",
        range(2911, 3000): "Office of Energy & Transportation",
        range(3000, 3080): "Office of Manufacturing",
        range(3080, 3090): "Industrial Applications and Services",
        range(3090, 3510): "Office of Manufacturing",
        range(3510, 3600): "Office of Technology",
        range(3600, 3821): "Office of Manufacturing",
        range(3821, 3900): "Industrial Applications and Services",
        range(3910, 4000): "Office of Manufacturing",
        # Transportation, Communications, and Utilities
        range(4000, 4812): "Office of Energy & Transportation",
        range(4812, 4900): "Office of Technology",
        range(4900, 5000): "Office of Energy & Transportation",
        # Trade
        range(5000, 6000): "Office of Trade & Services",
        # Finance, Insurance, and Real Estate
        range(6000, 6500): "Office of Finance",
        range(6500, 7200): "Office of Real Estate & Construction",
        # Services
        range(7200, 7370): "Office of Trade & Services",
        range(7370, 7377): "Office of Technology",
        range(7377, 8000): "Office of Trade & Services",
        range(8000, 8100): "Industrial Applications and Services",
        range(8100, 8300): "Office of Trade & Services",
        range(8300, 8351): "Industrial Applications and Services",
        range(8351, 8731): "Office of Trade & Services",
        range(8731, 8741): "Industrial Applications and Services",
        range(8741, 8880): "Office of Trade & Services",
        range(8880, 8900): "Office of International Corp Fin",
        range(8900, 9721): "Office of Trade & Services",
        range(9721, 9722): "Office of International Corp Fin",
        range(9722, 9995): "Office of Trade & Services",
        range(9995, 10000): "Office of Real Estate & Construction",
    }

    # Special case mappings for industry titles
    special_cases = {
        "6189": "Office of Structured Finance",
        "6199": "Office of Finance or Office of Crypto Assets",
        "6221": "Office of Crypto Assets",
    }

    return industry_mappings, special_cases


def get_assignments(sic_code):
    """Get office and industry assignments for a SIC code"""
    office_mappings, office_special_cases = get_office_mappings()
    industry_mappings, industry_special_cases = get_industry_mappings()

    sic_num = int(sic_code)

    # Check special cases first
    office = office_special_cases.get(sic_code)
    industry = industry_special_cases.get(sic_code)

    # If not a special case, check ranges
    if not office:
        for code_range, mapped_office in office_mappings.items():
            if sic_num in code_range:
                office = mapped_office
                break

    if not industry:
        for code_range, mapped_industry in industry_mappings.items():
            if sic_num in code_range:
                industry = mapped_industry
                break

    # Default values if no mapping found
    if not office:
        office = "Office of Trade & Services"
    if not industry:
        industry = "Office of Trade & Services"

    return office, industry


def fetch_sic_codes():
    """Fetch SIC codes from SEC website"""
    url = "https://www.sec.gov/corpfin/division-of-corporation-finance-standard-industrial-classification-sic-code-list"
    driver = None

    try:
        print("Setting up Chrome driver...")
        driver = setup_chrome_driver()
        if not driver:
            return None

        print("Loading page...")
        driver.get(url)
        time.sleep(2)

        print("Extracting data...")
        table = driver.find_element(By.TAG_NAME, "table")
        rows = table.find_elements(By.TAG_NAME, "tr")[1:]  # Skip header

        sic_codes = []
        for row in rows:
            try:
                columns = row.find_elements(By.TAG_NAME, "td")
                if len(columns) >= 2:
                    sic_code = columns[0].text.strip()
                    title = columns[1].text.strip()
                    if sic_code and title:
                        office, industry = get_assignments(sic_code)
                        sic_codes.append(
                            {
                                "sic_code": sic_code,
                                "office": office,
                                "industry": industry,
                                "title": title,
                            }
                        )
            except Exception as e:
                print(f"Error processing row: {str(e)}")
                continue

        return sic_codes

    except Exception as e:
        print(f"Error during scraping: {str(e)}")
        return None
    finally:
        if driver:
            try:
                driver.quit()
            except Exception:  # nosec B110 -- best-effort cleanup
                pass


def save_to_file(sic_codes, output_file):
    """Save the extracted data to a file"""
    try:
        with open(output_file, "w", encoding="utf-8") as file:
            # Write header
            file.write("SIC Code\tOffice\tIndustry Title\n")

            # Write data
            for entry in sorted(sic_codes, key=lambda x: int(x["sic_code"])):
                file.write(
                    f"{entry['sic_code']}\t{entry['office']}\t{entry['industry']}\n"
                )

        print(f"SIC code list saved to {output_file}")
        return True
    except Exception as e:
        print(f"Error saving to file: {str(e)}")
        return False


def main():
    output_file = "sic_code_list_from_sec.txt"

    print("Fetching SIC codes...")
    sic_codes = fetch_sic_codes()

    if sic_codes:
        print(f"\nSuccessfully retrieved {len(sic_codes)} SIC codes")
        if save_to_file(sic_codes, output_file):
            print("Data successfully saved")
            return True
    else:
        print("\nFailed to retrieve SIC codes")
        return False


if __name__ == "__main__":
    try:
        success = main()
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\nOperation cancelled by user")
        sys.exit(1)
    except Exception as e:
        print(f"Fatal error: {str(e)}")
        sys.exit(1)
