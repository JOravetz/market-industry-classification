import asyncio
import json
import logging
import time
from typing import Dict, List

import pandas as pd
from browser_use import Agent

# Load environment variables
from dotenv import load_dotenv
from pydantic import BaseModel

load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[logging.FileHandler("browser_use_scraper.log"), logging.StreamHandler()],
)


class SICEntry(BaseModel):
    """Data model for SIC code entries"""

    sic_code: str
    description: str
    source_url: str


class OSHABrowserUseScraper:
    """OSHA SIC Data Scraper using Browser Use AI agent"""

    def __init__(self):
        self.base_url = "https://www.osha.gov/data/sic-manual"
        self.all_data: List[SICEntry] = []

    async def extract_division_links(self) -> List[str]:
        """Extract all division links from the main SIC manual page"""
        try:
            logging.info(f"Navigating to main page: {self.base_url}")

            # Use natural language to instruct the agent
            task = f"""
            Navigate to {self.base_url} and find all the division links that lead to SIC code pages.
            Look for links that contain '/sic/' in their URLs or lead to division pages.
            Return a JSON list of these URLs.
            """

            # Create a new agent instance for this specific task
            import os

            from langchain_anthropic import ChatAnthropic
            from langchain_openai import ChatOpenAI

            # Initialize LLM
            llm = None
            if os.getenv("OPENAI_API_KEY"):
                llm = ChatOpenAI(model="gpt-4o-mini", temperature=0.0)
            elif os.getenv("ANTHROPIC_API_KEY"):
                llm = ChatAnthropic(
                    model_name="claude-3-5-sonnet-20241022", temperature=0.0
                )

            # Create a specific agent for this division link extraction task with browser config
            from browser_use import BrowserSession

            # Configure browser session to disable sandbox (fixes Linux sandboxing issues)
            browser_session = BrowserSession(
                disable_security=True,
                headless=True,  # Run in headless mode for better performance
                args=[
                    "--no-sandbox",
                    "--disable-setuid-sandbox",
                    "--disable-dev-shm-usage",
                ],
            )

            division_agent = Agent(task=task, llm=llm, browser_session=browser_session)

            # Run the agent with explicit max_steps parameter
            result = await division_agent.run(max_steps=10)

            # Extract the final result from the agent history
            if hasattr(result, "final_result"):
                final_text = result.final_result()
            elif hasattr(result, "content"):
                final_text = result.content
            else:
                final_text = str(result)

            # Parse the result to extract URLs
            if isinstance(final_text, str):
                try:
                    division_links = json.loads(final_text)
                except json.JSONDecodeError:
                    # If result is not JSON, extract URLs manually
                    division_links = self._extract_urls_from_text(final_text)
            elif isinstance(final_text, list):
                division_links = final_text
            else:
                # Handle case where result might be a different type
                division_links = []
                logging.warning(f"Unexpected result type: {type(final_text)}")

            logging.info(f"Found {len(division_links)} division links")
            return division_links

        except Exception as e:
            logging.error(f"Error extracting division links: {e}")
            return []

    def _extract_urls_from_text(self, text: str) -> List[str]:
        """Helper method to extract URLs from text response"""
        import re

        # More flexible URL pattern to catch various OSHA SIC URLs
        url_patterns = [
            r'https://www\.osha\.gov/data/sic-manual/[^"\s]+',
            r'https://www\.osha\.gov/[^"\s]*sic[^"\s]*',
        ]

        urls = []
        for pattern in url_patterns:
            found_urls = re.findall(pattern, text)
            urls.extend(found_urls)

        return list(set(urls))  # Remove duplicates

    def _initialize_llm(self):
        """Initialize LLM based on available API keys.

        Returns:
            Initialized LLM object or None
        """
        import os

        from langchain_anthropic import ChatAnthropic
        from langchain_openai import ChatOpenAI

        if os.getenv("OPENAI_API_KEY"):
            return ChatOpenAI(model="gpt-4o-mini", temperature=0.0)
        elif os.getenv("ANTHROPIC_API_KEY"):
            return ChatAnthropic(
                model_name="claude-3-5-sonnet-20241022", temperature=0.0
            )
        return None

    def _create_browser_session(self):
        """Create browser session with anti-detection configuration.

        Returns:
            BrowserSession object
        """
        from browser_use import BrowserSession

        return BrowserSession(
            disable_security=True,
            headless=True,
            args=[
                "--no-sandbox",
                "--disable-setuid-sandbox",
                "--disable-dev-shm-usage",
            ],
        )

    def _extract_final_result(self, result) -> str:
        """Extract final result text from agent result.

        Args:
            result: Agent result object

        Returns:
            Result text as string
        """
        if hasattr(result, "final_result"):
            return result.final_result()
        elif hasattr(result, "content"):
            return result.content
        else:
            return str(result)

    def _parse_sic_entries_from_json(
        self, data: list, division_url: str
    ) -> List[SICEntry]:
        """Parse SIC entries from JSON data.

        Args:
            data: List of dictionaries
            division_url: Source URL

        Returns:
            List of SICEntry objects
        """
        sic_entries = []
        for item in data:
            if isinstance(item, dict):
                sic_entries.append(
                    SICEntry(
                        sic_code=str(item.get("sic_code", "")),
                        description=item.get("description", ""),
                        source_url=division_url,
                    )
                )
        return sic_entries

    def _parse_result_text(self, final_text, division_url: str) -> List[SICEntry]:
        """Parse result text to extract SIC entries.

        Args:
            final_text: Result text from agent
            division_url: Source URL

        Returns:
            List of SICEntry objects
        """
        sic_entries = []

        if isinstance(final_text, str):
            try:
                data = json.loads(final_text)
                if isinstance(data, list):
                    sic_entries = self._parse_sic_entries_from_json(data, division_url)
            except json.JSONDecodeError:
                logging.warning(f"Could not parse JSON from division {division_url}")
                sic_entries = self._extract_sic_from_text(final_text, division_url)
        elif isinstance(final_text, list):
            sic_entries = self._parse_sic_entries_from_json(final_text, division_url)

        return sic_entries

    async def extract_sic_data_from_division(self, division_url: str) -> List[SICEntry]:
        """Extract SIC codes and descriptions from a specific division page"""
        try:
            logging.info(f"Extracting data from: {division_url}")

            task = f"""
            Navigate to {division_url} and extract all SIC codes and their descriptions.
            Look for tables, lists, or structured data containing:
            1. SIC codes (usually 4-digit numbers)
            2. Industry descriptions/titles

            Return the data as a JSON array where each object has:
            - "sic_code": the code number as a string
            - "description": the industry description
            - "source_url": "{division_url}"

            Make sure to get all entries from the page, not just the first few.
            If there are multiple pages or sections, try to get all data.
            """

            # Initialize components
            llm = self._initialize_llm()
            browser_session = self._create_browser_session()

            # Create and run agent
            division_agent = Agent(task=task, llm=llm, browser_session=browser_session)
            result = await division_agent.run(max_steps=15)

            # Extract and parse result
            final_text = self._extract_final_result(result)
            sic_entries = self._parse_result_text(final_text, division_url)

            logging.info(f"Extracted {len(sic_entries)} entries from {division_url}")
            return sic_entries

        except Exception as e:
            logging.error(f"Error extracting data from {division_url}: {e}")
            return []

    def _extract_sic_from_text(self, text: str, source_url: str) -> List[SICEntry]:
        """Fallback method to extract SIC data from text when JSON parsing fails"""
        import re

        sic_entries = []

        # Pattern to match SIC codes and descriptions
        # This is a basic pattern - you might need to adjust based on actual content
        pattern = r"(\d{4})\s+([^\n\r]+)"
        matches = re.findall(pattern, text)

        for match in matches:
            sic_code, description = match
            sic_entries.append(
                SICEntry(
                    sic_code=sic_code.strip(),
                    description=description.strip(),
                    source_url=source_url,
                )
            )

        return sic_entries

    async def save_progress(self, filename: str = "sic_data_progress.json"):
        """Save current progress to prevent data loss"""
        try:
            data_dict = [entry.dict() for entry in self.all_data]
            with open(filename, "w", encoding="utf-8") as f:
                json.dump(data_dict, f, ensure_ascii=False, indent=2)
            logging.info(f"Progress saved to {filename} - {len(data_dict)} entries")
        except Exception as e:
            logging.error(f"Error saving progress: {e}")

    async def load_progress(self, filename: str = "sic_data_progress.json") -> bool:
        """Load existing progress if available"""
        try:
            with open(filename, "r", encoding="utf-8") as f:
                data = json.load(f)
                self.all_data = [SICEntry(**item) for item in data]
            logging.info(f"Loaded {len(self.all_data)} entries from {filename}")
            return True
        except FileNotFoundError:
            logging.info("No progress file found, starting fresh")
            return False
        except Exception as e:
            logging.error(f"Error loading progress: {e}")
            return False

    async def validate_data(self) -> Dict[str, int]:
        """Validate the quality of extracted data"""
        validation_stats = {
            "total_entries": len(self.all_data),
            "empty_codes": 0,
            "empty_descriptions": 0,
            "duplicate_codes": 0,
            "invalid_format_codes": 0,
        }

        seen_codes = set()
        for entry in self.all_data:
            if not entry.sic_code or entry.sic_code.strip() == "":
                validation_stats["empty_codes"] += 1
            elif entry.sic_code in seen_codes:
                validation_stats["duplicate_codes"] += 1
            elif not entry.sic_code.replace(
                "-", ""
            ).isdigit():  # Allow for codes like "1234-5"
                validation_stats["invalid_format_codes"] += 1

            if not entry.description or entry.description.strip() == "":
                validation_stats["empty_descriptions"] += 1

            seen_codes.add(entry.sic_code)

        logging.info(f"Data validation: {validation_stats}")
        return validation_stats

    async def save_final_output(self):
        """Save the final extracted data to CSV and JSON files"""
        try:
            if not self.all_data:
                logging.warning("No data to save")
                return

            # Convert to DataFrame for CSV output
            data_dicts = [entry.dict() for entry in self.all_data]
            df = pd.DataFrame(data_dicts)

            # Save CSV
            csv_filename = "sic_manual_data_browser_use.csv"
            df.to_csv(csv_filename, index=False)
            logging.info(f"Data saved to {csv_filename}")

            # Save JSON
            json_filename = "sic_manual_data_browser_use.json"
            with open(json_filename, "w", encoding="utf-8") as f:
                json.dump(data_dicts, f, ensure_ascii=False, indent=2)
            logging.info(f"Data saved to {json_filename}")

            # Generate summary report
            await self.generate_summary_report()

        except Exception as e:
            logging.error(f"Error saving final output: {e}")

    async def generate_summary_report(self):
        """Generate a summary report of the scraped data"""
        try:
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
OSHA SIC Data Scraping Summary Report
====================================
Generated: {time.strftime('%Y-%m-%d %H:%M:%S')}

Data Statistics:
- Total SIC codes extracted: {total_codes}
- Unique SIC codes: {unique_codes}
- Duplicate codes: {total_codes - unique_codes}

Division Distribution:
"""
            for division, count in sorted(divisions.items()):
                report += f"- Division {division}: {count} codes\n"

            # Save report
            with open("scraping_summary_report.txt", "w") as f:
                f.write(report)

            logging.info("Summary report generated")
            print(report)

        except Exception as e:
            logging.error(f"Error generating summary report: {e}")

    async def run(self):
        """Main execution method"""
        try:
            # Try to load existing progress
            await self.load_progress()

            # If we have existing data, ask user if they want to continue or restart
            if self.all_data:
                logging.info(
                    f"Found existing progress with {len(self.all_data)} entries"
                )
                # In a real implementation, you might want to add user input here
                # For now, we'll continue from where we left off

            # Get division links - no need to setup agent here since we create agents per task
            division_links = await self.extract_division_links()
            if not division_links:
                logging.error("No division links found. Exiting.")
                return False

            # Process each division
            processed_urls = set(entry.source_url for entry in self.all_data)

            for i, division_url in enumerate(division_links, 1):
                if division_url in processed_urls:
                    logging.info(f"Skipping already processed division: {division_url}")
                    continue

                logging.info(f"Processing division {i}/{len(division_links)}")

                division_data = await self.extract_sic_data_from_division(division_url)

                if division_data:
                    self.all_data.extend(division_data)
                    await self.save_progress()
                else:
                    logging.warning(f"No data extracted from {division_url}")

                # Respectful delay between requests
                await asyncio.sleep(3)

            # Validate and save final results
            if self.all_data:
                await self.validate_data()
                await self.save_final_output()
                logging.info("Scraping completed successfully")
                return True
            else:
                logging.warning("No data was extracted")
                return False

        except Exception as e:
            logging.error(f"Error in main execution: {e}")
            return False


async def main():
    """Main function to run the scraper"""
    try:
        scraper = OSHABrowserUseScraper()
        success = await scraper.run()

        if success:
            logging.info("🎉 OSHA SIC data scraping completed successfully!")
        else:
            logging.error("❌ Scraping failed")

    except Exception as e:
        logging.error(f"Critical error in main: {e}")


if __name__ == "__main__":
    # Run the async main function
    asyncio.run(main())
