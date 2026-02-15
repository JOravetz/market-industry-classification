import logging
import time
import json
import asyncio
import os
from e2b_code_interpreter import Sandbox
from pydantic import BaseModel
from typing import List

# Load environment variables
from dotenv import load_dotenv

load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[logging.FileHandler("simple_sic_scraper.log"), logging.StreamHandler()],
)


class SICEntry(BaseModel):
    """Data model for SIC code entries"""

    sic_code: str
    description: str
    source_url: str


class SimpleSICOSHAScraper:
    """Simple OSHA SIC Data Scraper using direct HTTP requests and E2B"""

    def __init__(self):
        self.base_url = "https://www.osha.gov/data/sic-manual"
        self.all_data: List[SICEntry] = []
        self.sandbox = None

    async def setup_e2b_environment(self):
        """Setup E2B sandbox with required dependencies"""
        try:
            logging.info("🚀 Setting up E2B environment...")

            # Install required dependencies in E2B environment
            logging.info("📦 Installing dependencies in E2B sandbox...")
            install_result = self.sandbox.run_code(
                """
# Install required packages
import subprocess
import sys

packages = [
    'requests',
    'beautifulsoup4',
    'pandas',
    'pydantic',
    'python-dotenv',
    'lxml'
]

for package in packages:
    try:
        subprocess.check_call([sys.executable, '-m', 'pip', 'install', package])
        print(f"✅ Installed {package}")
    except Exception as e:
        print(f"❌ Failed to install {package}: {e}")

print("🎉 All dependencies installed successfully!")
            """
            )

            if install_result.error:
                logging.error(f"Error installing dependencies: {install_result.error}")
                raise Exception(
                    f"Failed to install dependencies in E2B: {install_result.error}"
                )

            logging.info("✅ E2B environment setup complete")
            return True

        except Exception as e:
            logging.error(f"Failed to setup E2B environment: {e}")
            raise

    async def run_simple_scraper(self):
        """Execute the simple scraper directly in E2B cloud environment"""
        try:
            logging.info("🚀 Executing simple scraper in E2B cloud environment...")

            # Execute the scraper code directly
            result = self.sandbox.run_code(
                '''
import requests
import json
import pandas as pd
import re
from bs4 import BeautifulSoup
from pydantic import BaseModel
from typing import List
import time

class SICEntry(BaseModel):
    """Data model for SIC code entries"""
    sic_code: str
    description: str
    source_url: str

class SimpleScraper:
    def __init__(self):
        self.base_url = "https://www.osha.gov/data/sic-manual"
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        })
    
    def get_division_links(self):
        """Get all division links from the main SIC manual page"""
        try:
            print(f"🔍 Fetching main page: {self.base_url}")
            response = self.session.get(self.base_url, timeout=30)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Look for links that might contain SIC divisions
            division_links = []
            
            # Method 1: Look for specific SIC division patterns
            for link in soup.find_all('a', href=True):
                href = link.get('href')
                if href:
                    # Convert relative URLs to absolute
                    if href.startswith('/'):
                        href = 'https://www.osha.gov' + href
                    elif href.startswith('../'):
                        href = href.replace('../', 'https://www.osha.gov/')
                    
                    # Look for SIC-related URLs
                    if any(pattern in href.lower() for pattern in ['/sic/', 'sic-', 'division', 'industry']):
                        division_links.append(href)
                        print(f"Found potential division link: {href}")
            
            # Method 2: Look for downloadable documents
            for link in soup.find_all('a', href=True):
                href = link.get('href')
                text = link.get_text().lower()
                if href and any(ext in href.lower() for ext in ['.pdf', '.doc', '.xls']):
                    if 'sic' in text or 'manual' in text or 'industry' in text:
                        if href.startswith('/'):
                            href = 'https://www.osha.gov' + href
                        division_links.append(href)
                        print(f"Found document: {href}")
            
            # Remove duplicates
            division_links = list(set(division_links))
            print(f"✅ Found {len(division_links)} potential division links")
            
            return division_links
            
        except Exception as e:
            print(f"❌ Error fetching division links: {e}")
            return []
    
    def extract_sic_from_page(self, url):
        """Extract SIC codes from a specific page"""
        try:
            print(f"🔍 Extracting SIC codes from: {url}")
            response = self.session.get(url, timeout=30)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            sic_entries = []
            
            # Method 1: Look for tables with SIC codes
            tables = soup.find_all('table')
            for table in tables:
                rows = table.find_all('tr')
                for row in rows:
                    cells = row.find_all(['td', 'th'])
                    if len(cells) >= 2:
                        first_cell = cells[0].get_text().strip()
                        second_cell = cells[1].get_text().strip()
                        
                        # Check if first cell looks like a SIC code (4 digits)
                        if re.match(r'^\\d{4}$', first_cell):
                            sic_entries.append(SICEntry(
                                sic_code=first_cell,
                                description=second_cell,
                                source_url=url
                            ))
            
            # Method 2: Look for structured lists
            lists = soup.find_all(['ul', 'ol', 'dl'])
            for list_elem in lists:
                items = list_elem.find_all('li')
                for item in items:
                    text = item.get_text().strip()
                    # Look for patterns like "1234 - Description" or "1234: Description"
                    match = re.match(r'^(\\d{4})\\s*[-:]\\s*(.+)$', text)
                    if match:
                        code, desc = match.groups()
                        sic_entries.append(SICEntry(
                            sic_code=code.strip(),
                            description=desc.strip(),
                            source_url=url
                        ))
            
            # Method 3: Look for paragraph text with SIC patterns
            paragraphs = soup.find_all('p')
            for p in paragraphs:
                text = p.get_text()
                # Find all 4-digit codes followed by descriptions
                matches = re.findall(r'(\\d{4})\\s*[-:]\\s*([^\\n\\r.]{10,100})', text)
                for match in matches:
                    code, desc = match
                    sic_entries.append(SICEntry(
                        sic_code=code.strip(),
                        description=desc.strip(),
                        source_url=url
                    ))
            
            print(f"✅ Extracted {len(sic_entries)} SIC codes from {url}")
            return sic_entries
            
        except Exception as e:
            print(f"❌ Error extracting from {url}: {e}")
            return []
    
    def run_scraper(self):
        """Main scraper execution"""
        try:
            print("🚀 Starting simple OSHA SIC scraper")
            
            # Get division links
            division_links = self.get_division_links()
            if not division_links:
                print("❌ No division links found, trying alternative approach")
                # Try some known OSHA SIC URLs as fallback
                division_links = [
                    "https://www.osha.gov/data/sic-manual/sic",
                    "https://www.osha.gov/pls/imis/sic_manual.html",
                    "https://www.osha.gov/data/sic-search"
                ]
            
            print(f"📋 Processing {len(division_links)} links")
            
            # Process each link
            all_entries = []
            for i, url in enumerate(division_links[:10], 1):  # Limit to first 10 to avoid timeout
                print(f"🔄 Processing link {i}/{min(10, len(division_links))}: {url}")
                
                entries = self.extract_sic_from_page(url)
                if entries:
                    all_entries.extend(entries)
                
                # Respectful delay
                time.sleep(1)
            
            # Save results
            if all_entries:
                # Convert to dictionaries for JSON serialization
                data_dicts = [entry.dict() for entry in all_entries]
                
                # Save as JSON
                with open('sic_data_results.json', 'w') as f:
                    json.dump(data_dicts, f, indent=2)
                
                # Save as CSV  
                df = pd.DataFrame(data_dicts)
                df.to_csv('sic_data_results.csv', index=False)
                
                print(f"✅ Scraping complete! Extracted {len(all_entries)} SIC entries")
                return data_dicts
            else:
                print("⚠️ No SIC data was extracted")
                return []
                
        except Exception as e:
            print(f"❌ Scraper error: {e}")
            return []

# Run the scraper
scraper = SimpleScraper()
results = scraper.run_scraper()

print(f"\\n🎉 Scraping Results Summary:")
print(f"Total SIC entries extracted: {len(results)}")

if results:
    print("\\n📋 Sample entries:")
    for i, entry in enumerate(results[:5]):
        print(f"{i+1}. SIC {entry['sic_code']}: {entry['description']}")

print(f"\\n✅ Final result: {len(results)} entries extracted")
            '''
            )

            if result.error:
                logging.error(f"❌ Scraper execution error: {result.error}")
                return False

            logging.info("✅ Scraper execution completed")

            # Debug: Check what we got back
            logging.info(f"📋 Execution result type: {type(result)}")

            # Try different ways to access the output
            if hasattr(result, "logs"):
                if hasattr(result.logs, "stdout") and result.logs.stdout:
                    stdout_output = (
                        "".join(result.logs.stdout)
                        if isinstance(result.logs.stdout, list)
                        else str(result.logs.stdout)
                    )
                    logging.info(f"📋 Stdout: {stdout_output[:500]}...")
                if hasattr(result.logs, "stderr") and result.logs.stderr:
                    stderr_output = (
                        "".join(result.logs.stderr)
                        if isinstance(result.logs.stderr, list)
                        else str(result.logs.stderr)
                    )
                    logging.info(f"📋 Stderr: {stderr_output[:500]}...")

            return True

        except Exception as e:
            logging.error(f"❌ Failed to run simple scraper: {e}")
            return False

    async def download_results(self):
        """Download results from E2B environment"""
        try:
            logging.info("⬇️ Downloading results from E2B...")

            # List available files
            files_result = self.sandbox.run_code(
                "import os; print('Available files:', os.listdir('.'))"
            )
            if hasattr(files_result, "logs") and files_result.logs.stdout:
                stdout_text = (
                    "".join(files_result.logs.stdout)
                    if isinstance(files_result.logs.stdout, list)
                    else str(files_result.logs.stdout)
                )
                logging.info(f"📁 Available files: {stdout_text}")

            # Download JSON results
            try:
                json_result = self.sandbox.run_code(
                    """
try:
    with open('sic_data_results.json', 'r') as f:
        content = f.read()
    print("JSON_CONTENT_START")
    print(content)
    print("JSON_CONTENT_END")
except Exception as e:
    print(f"Error reading JSON: {e}")
                """
                )

                if hasattr(json_result, "logs") and json_result.logs.stdout:
                    stdout_text = (
                        "".join(json_result.logs.stdout)
                        if isinstance(json_result.logs.stdout, list)
                        else str(json_result.logs.stdout)
                    )
                    if "JSON_CONTENT_START" in stdout_text:
                        # Extract content between markers
                        lines = stdout_text.split("\n")
                        start_idx = None
                        end_idx = None

                        for i, line in enumerate(lines):
                            if "JSON_CONTENT_START" in line:
                                start_idx = i + 1
                            elif "JSON_CONTENT_END" in line:
                                end_idx = i
                                break

                        if start_idx is not None and end_idx is not None:
                            json_content = "\n".join(lines[start_idx:end_idx])
                            with open("sic_data_simple_results.json", "w") as f:
                                f.write(json_content)
                            logging.info("✅ Downloaded JSON results")

            except Exception as e:
                logging.warning(f"⚠️ Could not download JSON: {e}")

            # Download CSV results
            try:
                csv_result = self.sandbox.run_code(
                    """
try:
    with open('sic_data_results.csv', 'r') as f:
        content = f.read()
    print("CSV_CONTENT_START")
    print(content)
    print("CSV_CONTENT_END")
except Exception as e:
    print(f"Error reading CSV: {e}")
                """
                )

                if hasattr(csv_result, "logs") and csv_result.logs.stdout:
                    stdout_text = (
                        "".join(csv_result.logs.stdout)
                        if isinstance(csv_result.logs.stdout, list)
                        else str(csv_result.logs.stdout)
                    )
                    if "CSV_CONTENT_START" in stdout_text:
                        # Extract content between markers
                        lines = stdout_text.split("\n")
                        start_idx = None
                        end_idx = None

                        for i, line in enumerate(lines):
                            if "CSV_CONTENT_START" in line:
                                start_idx = i + 1
                            elif "CSV_CONTENT_END" in line:
                                end_idx = i
                                break

                        if start_idx is not None and end_idx is not None:
                            csv_content = "\n".join(lines[start_idx:end_idx])
                            with open("sic_data_simple_results.csv", "w") as f:
                                f.write(csv_content)
                            logging.info("✅ Downloaded CSV results")

            except Exception as e:
                logging.warning(f"⚠️ Could not download CSV: {e}")

            # Load and validate data
            try:
                with open("sic_data_simple_results.json", "r") as f:
                    data = json.load(f)
                    self.all_data = [SICEntry(**item) for item in data]
                logging.info(f"✅ Loaded {len(self.all_data)} SIC entries")
                return True
            except Exception as e:
                logging.error(f"❌ Failed to load results: {e}")
                return False

        except Exception as e:
            logging.error(f"❌ Failed to download results: {e}")
            return False

    async def generate_summary_report(self):
        """Generate a summary report of the scraped data"""
        try:
            if not self.all_data:
                logging.warning("⚠️ No data available for report generation")
                return

            # Basic statistics
            total_codes = len(self.all_data)
            unique_codes = len(set(entry.sic_code for entry in self.all_data))

            # Division analysis (first digit of SIC code)
            divisions = {}
            for entry in self.all_data:
                if (
                    entry.sic_code
                    and len(entry.sic_code) > 0
                    and entry.sic_code[0].isdigit()
                ):
                    first_digit = entry.sic_code[0]
                    divisions[first_digit] = divisions.get(first_digit, 0) + 1

            # Create summary report
            report = f"""
Simple OSHA SIC Data Scraping Summary Report
===========================================
Generated: {time.strftime('%Y-%m-%d %H:%M:%S')}
Execution Environment: E2B Cloud Containers
Method: Direct HTTP Requests + BeautifulSoup

Data Statistics:
- Total SIC codes extracted: {total_codes}
- Unique SIC codes: {unique_codes}
- Duplicate codes: {total_codes - unique_codes}

Division Distribution:
"""
            for division, count in sorted(divisions.items()):
                report += f"- Division {division}: {count} codes\n"

            report += """
Sample Entries:
"""
            for i, entry in enumerate(self.all_data[:10]):
                report += f"- SIC {entry.sic_code}: {entry.description[:60]}...\n"

            # Save report
            with open("simple_scraping_summary_report.txt", "w") as f:
                f.write(report)

            logging.info("✅ Summary report generated")
            print(report)

        except Exception as e:
            logging.error(f"❌ Error generating summary report: {e}")

    async def run(self):
        """Main execution method"""
        try:
            # Use E2B with proper context manager
            with Sandbox() as sandbox:
                self.sandbox = sandbox

                # Setup E2B environment
                await self.setup_e2b_environment()

                # Run simple scraper in cloud
                success = await self.run_simple_scraper()
                if not success:
                    logging.error("❌ Simple scraper execution failed")
                    return False

                # Download results
                download_success = await self.download_results()
                if not download_success:
                    logging.error("❌ Failed to download results")
                    return False

                # Generate report
                await self.generate_summary_report()

                logging.info("🎉 Simple OSHA SIC data scraping completed successfully!")
                return True

        except Exception as e:
            logging.error(f"❌ Error in main execution: {e}")
            return False


async def main():
    """Main function to run the simple scraper"""
    try:
        # Check for required API key
        if not os.getenv("E2B_API_KEY"):
            logging.error("❌ E2B_API_KEY environment variable not set")
            logging.info("💡 Please add E2B_API_KEY to your .env file")
            logging.info("💡 Get your E2B API key from: https://e2b.dev/docs")
            return

        scraper = SimpleSICOSHAScraper()
        success = await scraper.run()

        if success:
            logging.info("🎉 Simple OSHA SIC data scraping completed successfully!")
        else:
            logging.error("❌ Simple scraping failed")

    except Exception as e:
        logging.error(f"❌ Critical error in main: {e}")


if __name__ == "__main__":
    # Run the async main function
    asyncio.run(main())
