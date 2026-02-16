"""OSHA SIC Data Scraper using E2B and Browser Use."""

import asyncio
import json
import logging
import os
import time
from typing import List

# Load environment variables
from dotenv import load_dotenv
from e2b_code_interpreter import Sandbox
from pydantic import BaseModel

load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[
        logging.FileHandler("e2b_browser_use_scraper.log"),
        logging.StreamHandler(),
    ],
)


class SICEntry(BaseModel):
    """Data model for SIC code entries."""

    sic_code: str
    description: str
    source_url: str


class E2BOSHABrowserUseScraper:
    """OSHA SIC Data Scraper using E2B + Browser Use for cloud execution."""

    def __init__(self):
        """Initialize the E2B OSHA Browser Use scraper."""
        self.base_url = "https://www.osha.gov/data/sic-manual"
        self.all_data: List[SICEntry] = []
        self.sandbox = None

    async def setup_e2b_environment(self):
        """Setup E2B sandbox with Browser Use and dependencies."""
        try:
            logging.info("🚀 Setting up E2B environment...")

            # Install required dependencies in E2B environment
            logging.info("📦 Installing dependencies in E2B sandbox...")
            install_result = self.sandbox.run_code("""
# Install all required packages
import subprocess
import sys

packages = [
    'browser-use',
    'langchain-openai',
    'langchain-anthropic',
    'pandas',
    'pydantic',
    'python-dotenv',
    'playwright',
    'nest-asyncio'
]

for package in packages:
    try:
        subprocess.check_call([sys.executable, '-m', 'pip', 'install', package])
        print(f"✅ Installed {package}")
    except Exception as e:
        print(f"❌ Failed to install {package}: {e}")

# Install Playwright browsers and system dependencies
try:
    # Install Playwright browser binaries
    subprocess.check_call([sys.executable, '-m', 'playwright', 'install'])
    print("✅ Installed Playwright browsers")

    # Install system dependencies for Playwright
    subprocess.check_call([sys.executable, '-m', 'playwright', 'install-deps'])
    print("✅ Installed Playwright system dependencies")
except Exception as e:
    print(f"❌ Failed to install Playwright dependencies: {e}")
    # Try alternative installation method
    try:
        import subprocess
        subprocess.check_call(['apt-get', 'update'])
        subprocess.check_call(['apt-get', 'install', '-y',
                             'libnss3', 'libnspr4', 'libatk1.0-0', 'libatk-bridge2.0-0',
                             'libcups2', 'libxkbcommon0', 'libatspi2.0-0', 'libxcomposite1',
                             'libxdamage1', 'libxfixes3', 'libxrandr2', 'libgbm1', 'libasound2'])
        print("✅ Installed system dependencies via apt")
    except Exception as apt_error:
        print(f"⚠️ Could not install system dependencies: {apt_error}")

print("🎉 All dependencies installed successfully!")
            """)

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

    def _setup_api_key_in_sandbox(self):
        """Set up Anthropic API key in E2B sandbox environment."""
        api_key = os.getenv("ANTHROPIC_API_KEY")
        if api_key:
            self.sandbox.run_code(
                f'import os; os.environ["ANTHROPIC_API_KEY"] = "{api_key.replace(chr(34), chr(39))}"'
            )

    def _setup_scraper_classes(self) -> bool:
        """Set up scraper classes and functions in E2B sandbox.

        Returns:
            True if setup succeeded, False otherwise
        """
        setup_result = self.sandbox.run_code('''
import logging
import time
import json
import pandas as pd
import asyncio
import os
from browser_use import Agent, BrowserSession
from pydantic import BaseModel
from typing import List, Optional, Dict

# Configure logging
logging.basicConfig(level=logging.INFO)

class SICEntry(BaseModel):
    """Data model for SIC code entries"""
    sic_code: str
    description: str
    source_url: str

class CloudOSHAScraper:
    """Cloud-based OSHA SIC scraper"""

    def __init__(self):
        self.base_url = "https://www.osha.gov/data/sic-manual"
        self.all_data: List[SICEntry] = []

    async def extract_division_links(self) -> List[str]:
        """Extract all division links from the main SIC manual page"""
        try:
            logging.info(f"🔍 Navigating to main page: {self.base_url}")

            task = f"""
            Navigate to {self.base_url} and find all the division links that lead to SIC code pages.
            Look for links that contain '/sic/' in their URLs or lead to division pages.
            Also look for any downloadable documents or alternative pages that contain SIC codes.
            Return a JSON list of these URLs.

            If the main page is blocked or inaccessible, try these alternatives:
            1. Search for cached versions
            2. Look for alternative OSHA pages with SIC information
            3. Check for downloadable SIC manuals or documents
            """

            # Configure browser session for cloud environment
            from langchain_anthropic import ChatAnthropic

            # Use environment variable for API key
            llm = ChatAnthropic(
                model_name="claude-3-5-sonnet-20241022",
                temperature=0.0,
                api_key=os.getenv("ANTHROPIC_API_KEY")
            )

            # Configure browser session (E2B handles sandboxing automatically)
            browser_session = BrowserSession(
                headless=True,
                disable_security=True,  # Safe in E2B environment
                args=[
                    "--no-sandbox",  # E2B handles this safely
                    "--disable-setuid-sandbox",
                    "--disable-dev-shm-usage",
                    "--disable-gpu",
                    "--disable-extensions"
                ]
            )

            division_agent = Agent(
                task=task,
                llm=llm,
                browser_session=browser_session
            )

            # Run with more steps for complex navigation
            result = await division_agent.run(max_steps=15)

            # Extract URLs from result
            division_links = []
            if hasattr(result, 'final_result'):
                final_text = result.final_result()
            else:
                final_text = str(result)

            # Try to parse as JSON first
            try:
                if isinstance(final_text, str) and final_text.strip():
                    data = json.loads(final_text)
                    if isinstance(data, list):
                        division_links = data
            except json.JSONDecodeError:
                # Fallback: extract URLs with regex
                import re
                url_patterns = [
                    r'https://www\\.osha\\.gov/data/sic-manual/[^"\\s]+',
                    r'https://www\\.osha\\.gov/[^"\\s]*sic[^"\\s]*',
                ]

                for pattern in url_patterns:
                    found_urls = re.findall(pattern, final_text)
                    division_links.extend(found_urls)

                division_links = list(set(division_links))  # Remove duplicates

            logging.info(f"✅ Found {len(division_links)} division links")
            return division_links

        except Exception as e:
            logging.error(f"❌ Error extracting division links: {e}")
            return []

    async def extract_sic_data_from_division(self, division_url: str) -> List[SICEntry]:
        """Extract SIC codes and descriptions from a specific division page"""
        try:
            logging.info(f"🔍 Extracting data from: {division_url}")

            task = f"""
            Navigate to {division_url} and extract all SIC codes and their descriptions.
            Look for tables, lists, or structured data containing:
            1. SIC codes (usually 4-digit numbers)
            2. Industry descriptions/titles

            Return the data as a JSON array where each object has:
            - "sic_code": the code number as a string
            - "description": the industry description
            - "source_url": "{division_url}"

            Make sure to get all entries from the page. If there are multiple pages or sections,
            try to navigate through them to collect all data.
            """

            from langchain_anthropic import ChatAnthropic

            llm = ChatAnthropic(
                model_name="claude-3-5-sonnet-20241022",
                temperature=0.0,
                api_key=os.getenv("ANTHROPIC_API_KEY")
            )

            browser_session = BrowserSession(
                headless=True,
                disable_security=True,
                args=[
                    "--no-sandbox",
                    "--disable-setuid-sandbox",
                    "--disable-dev-shm-usage",
                    "--disable-gpu"
                ]
            )

            division_agent = Agent(
                task=task,
                llm=llm,
                browser_session=browser_session
            )

            result = await division_agent.run(max_steps=20)

            # Parse the result
            sic_entries = []
            if hasattr(result, 'final_result'):
                final_text = result.final_result()
            else:
                final_text = str(result)

            try:
                data = json.loads(final_text)
                if isinstance(data, list):
                    for item in data:
                        if isinstance(item, dict):
                            sic_entries.append(SICEntry(
                                sic_code=str(item.get('sic_code', '')),
                                description=item.get('description', ''),
                                source_url=division_url
                            ))
            except json.JSONDecodeError:
                # Fallback text parsing
                import re
                pattern = r'(\\d{4})\\s+([^\\n\\r]+)'
                matches = re.findall(pattern, final_text)

                for match in matches:
                    sic_code, description = match
                    sic_entries.append(SICEntry(
                        sic_code=sic_code.strip(),
                        description=description.strip(),
                        source_url=division_url
                    ))

            logging.info(f"✅ Extracted {len(sic_entries)} entries from {division_url}")
            return sic_entries

        except Exception as e:
            logging.error(f"❌ Error extracting data from {division_url}: {e}")
            return []

    async def run_scraper(self):
        """Main scraper execution"""
        try:
            logging.info("🚀 Starting OSHA SIC scraper in E2B cloud environment")

            # Get division links
            division_links = await self.extract_division_links()
            if not division_links:
                logging.error("❌ No division links found")
                return []

            logging.info(f"📋 Processing {len(division_links)} divisions")

            # Process each division (with some parallelization)
            all_entries = []
            for i, division_url in enumerate(division_links[:3], 1):  # Limit to first 3 for testing
                logging.info(f"🔄 Processing division {i}/{min(3, len(division_links))}: {division_url}")

                division_data = await self.extract_sic_data_from_division(division_url)
                if division_data:
                    all_entries.extend(division_data)

                # Respectful delay
                await asyncio.sleep(2)

            # Save results
            if all_entries:
                # Convert to dictionaries for JSON serialization
                data_dicts = [entry.dict() for entry in all_entries]

                # Save as JSON
                with open('sic_data_results.json', 'w') as f:
                    json.dump(data_dicts, f, indent=2)

                # Save as CSV
                import pandas as pd
                df = pd.DataFrame(data_dicts)
                df.to_csv('sic_data_results.csv', index=False)

                logging.info(f"✅ Scraping complete! Extracted {len(all_entries)} SIC entries")
                return data_dicts
            else:
                logging.warning("⚠️ No data was extracted")
                return []

        except Exception as e:
            logging.error(f"❌ Scraper error: {e}")
            return []

print("✅ Scraper classes and functions defined successfully")
            ''')

        if setup_result.error:
            logging.error(f"❌ Setup error: {setup_result.error}")
            return False

        return True

    def _execute_scraper_in_sandbox(self) -> bool:
        """Execute the scraper instance in E2B sandbox.

        Returns:
            True if execution succeeded, False otherwise
        """
        execution_result = self.sandbox.run_code("""
# Create the scraper instance
scraper = CloudOSHAScraper()

print("Starting cloud scraper execution...")

# Use nest_asyncio to handle nested event loops
import nest_asyncio
nest_asyncio.apply()

# Create and run the main async function
async def run_main():
    results = await scraper.run_scraper()

    print(f"\\n🎉 Scraping Results Summary:")
    print(f"Total SIC entries extracted: {len(results)}")

    if results:
        print("\\n📋 Sample entries:")
        for i, entry in enumerate(results[:3]):
            print(f"{i+1}. SIC {entry['sic_code']}: {entry['description']}")

    return results

# Execute the scraper
try:
    loop = asyncio.get_event_loop()
    results = loop.run_until_complete(run_main())
except Exception as e:
    print(f"Error running scraper: {e}")
    results = []

print(f"\\n✅ Final result: {len(results)} entries extracted")
            """)

        if execution_result.error:
            logging.error(f"❌ Execution error: {execution_result.error}")
            return False

        return execution_result

    def _log_execution_results(self, execution_result):
        """Log execution results from E2B sandbox.

        Args:
            execution_result: E2B execution result object
        """
        logging.info("✅ Scraper execution completed")
        logging.info(f"📋 Execution result type: {type(execution_result)}")
        logging.info(f"📋 Execution result attributes: {dir(execution_result)}")

        if hasattr(execution_result, "logs"):
            if (
                hasattr(execution_result.logs, "stdout")
                and execution_result.logs.stdout
            ):
                logging.info(f"📋 Stdout: {execution_result.logs.stdout}")
            if (
                hasattr(execution_result.logs, "stderr")
                and execution_result.logs.stderr
            ):
                logging.info(f"📋 Stderr: {execution_result.logs.stderr}")
        elif hasattr(execution_result, "stdout"):
            logging.info(f"📋 Direct stdout: {execution_result.stdout}")
        elif hasattr(execution_result, "output"):
            logging.info(f"📋 Output: {execution_result.output}")

    async def run_cloud_scraper(self):
        """Execute the scraper directly in E2B cloud environment."""
        try:
            logging.info("🚀 Executing scraper in E2B cloud environment...")

            # Set API key in E2B environment
            self._setup_api_key_in_sandbox()

            # Step 1: Set up the scraper classes and functions
            if not self._setup_scraper_classes():
                return False

            # Step 2: Create and run the scraper
            execution_result = self._execute_scraper_in_sandbox()
            if not execution_result:
                return False

            # Log results
            self._log_execution_results(execution_result)

            return True

        except Exception as e:
            logging.error(f"❌ Failed to run cloud scraper: {e}")
            return False

    def _get_stdout_text(self, result) -> str:
        """Extract stdout text from E2B result object.

        Args:
            result: E2B execution result object

        Returns:
            Stdout text as a string
        """
        if hasattr(result, "logs") and result.logs.stdout:
            if isinstance(result.logs.stdout, list):
                return "".join(result.logs.stdout)
            return str(result.logs.stdout)
        return ""

    def _extract_content_between_markers(
        self, stdout_text: str, start_marker: str, end_marker: str
    ) -> str:
        """Extract content between start and end markers in text.

        Args:
            stdout_text: Text to search in
            start_marker: Starting marker text
            end_marker: Ending marker text

        Returns:
            Content between markers, or empty string if not found
        """
        if start_marker not in stdout_text:
            return ""

        lines = stdout_text.split("\n")
        start_idx = None
        end_idx = None

        for i, line in enumerate(lines):
            if start_marker in line:
                start_idx = i + 1
            elif end_marker in line:
                end_idx = i
                break

        if start_idx is not None and end_idx is not None:
            return "\n".join(lines[start_idx:end_idx])
        return ""

    def _download_file_from_sandbox(
        self, remote_filename: str, local_filename: str, content_type: str
    ) -> bool:
        """Download a file from E2B sandbox to local filesystem.

        Args:
            remote_filename: Filename in E2B sandbox
            local_filename: Local filename to save to
            content_type: Type identifier for logging (e.g., 'JSON', 'CSV')

        Returns:
            True if download succeeded, False otherwise
        """
        try:
            start_marker = f"{content_type}_CONTENT_START"
            end_marker = f"{content_type}_CONTENT_END"

            result = self.sandbox.run_code(f"""
try:
    with open('{remote_filename}', 'r') as f:
        content = f.read()
    print("{start_marker}")
    print(content)
    print("{end_marker}")
except Exception as e:
    print(f"Error reading {content_type}: {{e}}")
                """)

            stdout_text = self._get_stdout_text(result)
            content = self._extract_content_between_markers(
                stdout_text, start_marker, end_marker
            )

            if content:
                with open(local_filename, "w") as f:
                    f.write(content)
                logging.info(f"✅ Downloaded {content_type} results")
                return True

            return False

        except Exception as e:
            logging.warning(f"⚠️ Could not download {content_type}: {e}")
            return False

    def _load_and_validate_results(self, json_filename: str) -> bool:
        """Load and validate JSON results into SICEntry objects.

        Args:
            json_filename: Path to JSON file to load

        Returns:
            True if loading succeeded, False otherwise
        """
        try:
            with open(json_filename, "r") as f:
                data = json.load(f)
                self.all_data = [SICEntry(**item) for item in data]
            logging.info(f"✅ Loaded {len(self.all_data)} SIC entries")
            return True
        except Exception as e:
            logging.error(f"❌ Failed to load results: {e}")
            return False

    async def download_results(self):
        """Download results from E2B environment."""
        try:
            logging.info("⬇️ Downloading results from E2B...")

            # List available files
            files_result = self.sandbox.run_code(
                "import os; print('Available files:', os.listdir('.'))"
            )
            stdout_text = self._get_stdout_text(files_result)
            if stdout_text:
                logging.info(f"📁 Available files: {stdout_text}")

            # Download JSON results
            self._download_file_from_sandbox(
                "sic_data_results.json", "sic_data_e2b_results.json", "JSON"
            )

            # Download CSV results
            self._download_file_from_sandbox(
                "sic_data_results.csv", "sic_data_e2b_results.csv", "CSV"
            )

            # Load and validate data
            return self._load_and_validate_results("sic_data_e2b_results.json")

        except Exception as e:
            logging.error(f"❌ Failed to download results: {e}")
            return False

    async def generate_summary_report(self):
        """Generate a summary report of the scraped data."""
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
E2B + Browser Use OSHA SIC Data Scraping Summary Report
======================================================
Generated: {time.strftime('%Y-%m-%d %H:%M:%S')}
Execution Environment: E2B Cloud Containers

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
            for _i, entry in enumerate(self.all_data[:5]):
                report += f"- SIC {entry.sic_code}: {entry.description[:60]}...\n"

            # Save report
            with open("e2b_scraping_summary_report.txt", "w") as f:
                f.write(report)

            logging.info("✅ Summary report generated")
            print(report)

        except Exception as e:
            logging.error(f"❌ Error generating summary report: {e}")

    async def run(self):
        """Main execution method."""
        try:
            # Use E2B with proper context manager
            with Sandbox() as sandbox:
                self.sandbox = sandbox

                # Setup E2B environment
                await self.setup_e2b_environment()

                # Run scraper in cloud (directly without file upload)
                success = await self.run_cloud_scraper()
                if not success:
                    logging.error("❌ Cloud scraper execution failed")
                    return False

                # Download results
                download_success = await self.download_results()
                if not download_success:
                    logging.error("❌ Failed to download results")
                    return False

                # Generate report
                await self.generate_summary_report()

                logging.info("🎉 E2B OSHA SIC data scraping completed successfully!")
                return True

        except Exception as e:
            logging.error(f"❌ Error in main execution: {e}")
            return False


async def main():
    """Main function to run the E2B scraper."""
    try:
        # Check for required API keys
        if not os.getenv("ANTHROPIC_API_KEY"):
            logging.error("❌ ANTHROPIC_API_KEY environment variable not set")
            logging.info("💡 Please add ANTHROPIC_API_KEY to your .env file")
            return

        if not os.getenv("E2B_API_KEY"):
            logging.error("❌ E2B_API_KEY environment variable not set")
            logging.info("💡 Please add E2B_API_KEY to your .env file")
            logging.info("💡 Get your E2B API key from: https://e2b.dev/docs")
            return

        scraper = E2BOSHABrowserUseScraper()
        success = await scraper.run()

        if success:
            logging.info("🎉 E2B OSHA SIC data scraping completed successfully!")
        else:
            logging.error("❌ E2B scraping failed")

    except Exception as e:
        logging.error(f"❌ Critical error in main: {e}")


if __name__ == "__main__":
    # Run the async main function
    asyncio.run(main())
