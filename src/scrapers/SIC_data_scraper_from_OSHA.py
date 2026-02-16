import json
import logging
import random
import signal
import time
from contextlib import contextmanager
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Dict, List, Optional

import pandas as pd
from selenium import webdriver
from selenium.common.exceptions import (
    ElementNotInteractableException,
    NoSuchElementException,
    SessionNotCreatedException,
    TimeoutException,
    WebDriverException,
)
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait
from webdriver_manager.chrome import ChromeDriverManager

# Configure logging with enhanced format and rotation
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - [%(funcName)s:%(lineno)d] - %(message)s",
    handlers=[
        logging.FileHandler("scraper_detailed.log", mode="a"),
        logging.StreamHandler(),
    ],
)
logger = logging.getLogger(__name__)


@dataclass
class SICData:
    """Data class for SIC code entries with validation"""

    sic_code: str
    description: str
    source_url: str
    timestamp: str = None

    def __post_init__(self):
        """Validate and clean SIC data"""
        if not self.timestamp:
            self.timestamp = time.strftime("%Y-%m-%d %H:%M:%S")

        # Clean and validate SIC code
        self.sic_code = str(self.sic_code).strip()
        if not self.sic_code:
            raise ValueError("SIC code cannot be empty")

        # Clean description
        self.description = str(self.description).strip()
        if not self.description:
            raise ValueError("Description cannot be empty")

        # Validate URL format
        if not self.source_url or not isinstance(self.source_url, str):
            raise ValueError("Source URL must be a valid string")

    def to_dict(self) -> Dict[str, str]:
        """Convert to dictionary for serialization"""
        return asdict(self)


class RateLimiter:
    """Enhanced rate limiter with burst protection"""

    def __init__(
        self,
        min_delay: float = 2.0,
        max_delay: float = 8.0,
        burst_protection: bool = True,
    ):
        self.min_delay = min_delay
        self.max_delay = max_delay
        self.burst_protection = burst_protection
        self.last_request_time = 0.0
        self.request_count = 0
        self.burst_threshold = 5  # Reset after 5 requests

    def wait(self):
        """Apply rate limiting with optional burst protection"""
        current_time = time.time()

        # Calculate delay
        if self.burst_protection and self.request_count >= self.burst_threshold:
            delay = self.max_delay
            self.request_count = 0  # Reset counter
            logger.debug(f"Burst protection activated: waiting {delay:.2f}s")
        else:
            delay = random.uniform(
                self.min_delay, self.max_delay
            )  # nosec B311 -- not used for security

        # Ensure minimum time between requests
        elapsed = current_time - self.last_request_time
        if elapsed < delay:
            sleep_time = delay - elapsed
            logger.debug(f"Rate limiting: sleeping for {sleep_time:.2f}s")
            time.sleep(sleep_time)

        self.last_request_time = time.time()
        self.request_count += 1


@contextmanager
def selenium_timeout_handler(timeout_seconds: int):
    """Context manager for handling Selenium timeouts"""

    def timeout_handler_func(_signum, _frame):
        raise TimeoutException(
            f"Selenium operation timed out after {timeout_seconds} seconds"
        )

    # Set the signal handler and timeout
    old_handler = signal.signal(signal.SIGALRM, timeout_handler_func)
    signal.alarm(timeout_seconds)

    try:
        yield
    finally:
        # Restore the old signal handler and cancel the alarm
        signal.alarm(0)
        signal.signal(signal.SIGALRM, old_handler)


class OSHASeleniumScraper:
    """Enhanced OSHA SIC data scraper with comprehensive error handling and validation"""

    def __init__(
        self,
        headless: bool = True,
        timeout: int = 20,
        max_retries: int = 3,
        rate_limiter: Optional[RateLimiter] = None,
    ):
        """Initialize the scraper with configuration options"""
        self.base_url = "https://www.osha.gov/data/sic-manual"
        self.all_data: List[SICData] = []
        self.driver: Optional[webdriver.Chrome] = None
        self.wait: Optional[WebDriverWait] = None

        # Configuration
        self.headless = headless
        self.timeout = timeout
        self.max_retries = max_retries
        self.rate_limiter = rate_limiter or RateLimiter()

        # Progress tracking
        self.progress_file = "sic_data_progress.json"
        self.error_count = 0
        self.max_errors = 10

        # Performance metrics
        self.start_time = None
        self.pages_processed = 0
        self.items_extracted = 0

        logger.info(
            f"Initializing OSHA scraper with timeout={timeout}s, retries={max_retries}"
        )

        try:
            self.setup_driver()
        except Exception as e:
            logger.error(f"Failed to initialize scraper: {e}")
            raise RuntimeError(f"Scraper initialization failed: {e}") from e

    def setup_driver(self) -> None:
        """Setup Chrome driver with comprehensive options and error handling"""
        try:
            logger.info("Setting up Chrome WebDriver...")

            chrome_options = Options()

            # Anti-detection options
            chrome_options.add_experimental_option(
                "excludeSwitches", ["enable-automation"]
            )
            chrome_options.add_experimental_option("useAutomationExtension", False)
            chrome_options.add_argument("--disable-blink-features=AutomationControlled")

            # Performance and stability options
            chrome_options.add_argument("--no-sandbox")
            chrome_options.add_argument("--disable-dev-shm-usage")
            chrome_options.add_argument("--disable-gpu")
            chrome_options.add_argument("--disable-extensions")
            chrome_options.add_argument("--disable-infobars")
            chrome_options.add_argument("--disable-plugins")
            chrome_options.add_argument("--disable-images")  # Speed up loading

            # Memory management
            chrome_options.add_argument("--memory-pressure-off")
            chrome_options.add_argument("--max_old_space_size=4096")

            # Headless mode configuration
            if self.headless:
                chrome_options.add_argument("--headless=new")
                chrome_options.add_argument("--window-size=1920,1080")
            else:
                chrome_options.add_argument("--start-maximized")

            # User agent with rotation capability
            user_agents = [
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            ]
            selected_user_agent = random.choice(
                user_agents
            )  # nosec B311 -- not used for security
            chrome_options.add_argument(f"--user-agent={selected_user_agent}")

            # Timeout configurations
            chrome_options.add_argument("--page-load-strategy=normal")

            # Create service with error handling
            try:
                service = Service(ChromeDriverManager().install())
            except Exception as e:
                logger.error(f"Failed to install/setup ChromeDriver: {e}")
                # Fallback to system ChromeDriver
                service = Service()

            # Initialize driver with timeout
            with selenium_timeout_handler(30):
                self.driver = webdriver.Chrome(service=service, options=chrome_options)

            # Configure driver settings
            self.driver.implicitly_wait(10)
            self.driver.set_page_load_timeout(self.timeout)
            self.driver.set_script_timeout(self.timeout)

            # Additional anti-detection measures
            try:
                self.driver.execute_cdp_cmd(
                    "Network.setUserAgentOverride", {"userAgent": selected_user_agent}
                )

                # Remove automation indicators
                self.driver.execute_script(
                    "Object.defineProperty(navigator, 'webdriver', {get: () => undefined})"
                )

            except Exception as e:
                logger.warning(f"Could not apply anti-detection measures: {e}")

            # Setup WebDriverWait
            self.wait = WebDriverWait(self.driver, self.timeout)

            logger.info(
                f"WebDriver setup completed successfully (headless={self.headless})"
            )

        except SessionNotCreatedException as e:
            logger.error(f"Could not create Chrome session: {e}")
            raise RuntimeError(f"Chrome session creation failed: {e}") from e
        except Exception as e:
            logger.error(f"WebDriver setup failed: {e}")
            raise RuntimeError(f"WebDriver setup failed: {e}") from e

    def apply_rate_limiting(self) -> None:
        """Apply rate limiting using the configured rate limiter"""
        try:
            self.rate_limiter.wait()
        except Exception as e:
            logger.warning(f"Rate limiting error: {e}")
            # Fallback to simple delay
            time.sleep(random.uniform(2, 5))  # nosec B311 -- not used for security

    def _find_division_links_primary(self) -> list:
        """Find division links using primary CSS selector.

        Returns:
            List of division link URLs
        """
        division_links = []
        elements = self.driver.find_elements(By.CSS_SELECTOR, ".view-content a")

        for element in elements:
            href = element.get_attribute("href")
            if href and "/sic/" in href:
                division_links.append(href)
                logger.debug(f"Found division link: {href}")

        return division_links

    def _find_division_links_alternative(self) -> list:
        """Find division links using alternative CSS selector.

        Returns:
            List of division link URLs
        """
        division_links = []
        elements = self.driver.find_elements(By.CSS_SELECTOR, "table.views-table a")

        for element in elements:
            href = element.get_attribute("href")
            if href and "/sic/" in href:
                division_links.append(href)
                logger.debug(f"Found division link (alternative method): {href}")

        return division_links

    def _log_division_links_result(self, division_links: list):
        """Log the result of division link search.

        Args:
            division_links: List of found division links
        """
        if division_links:
            logger.info(f"Found {len(division_links)} division links")
        else:
            logger.error("No division links found in the page")
            logger.debug(f"Page source: {self.driver.page_source[:1000]}...")

    def _handle_get_links_error(self, error: Exception) -> list:
        """Handle errors during division link retrieval.

        Args:
            error: The exception that occurred

        Returns:
            Empty list
        """
        if isinstance(error, TimeoutException):
            logger.error(f"Timeout while loading main page: {error}")
            self.error_count += 1
            if self.error_count >= self.max_errors:
                logger.error(
                    f"Maximum error count ({self.max_errors}) reached. Stopping scraper."
                )
                raise RuntimeError("Too many errors encountered")
        elif isinstance(error, WebDriverException):
            logger.error(f"WebDriver error accessing main page: {error}")
            self.error_count += 1
        else:
            logger.error(f"Unexpected error accessing main page: {error}")
            self.error_count += 1

        return []

    def get_division_links(self):
        """Get all division links from the main page using the new structure"""
        try:
            logger.info(f"Accessing main page: {self.base_url}")
            self.driver.get(self.base_url)
            self.apply_rate_limiting()

            logger.debug(f"Current URL: {self.driver.current_url}")

            # Wait for the main content to load
            self.wait.until(
                EC.presence_of_element_located((By.CLASS_NAME, "view-content"))
            )

            # Find all division links in the view-content area
            division_links = self._find_division_links_primary()

            # Try alternative selector if the first attempt fails
            if not division_links:
                division_links = self._find_division_links_alternative()

            self._log_division_links_result(division_links)
            return division_links

        except Exception as e:
            return self._handle_get_links_error(e)

    def _process_table_row(self, row, url: str) -> Optional[SICData]:
        """Process a single table row and extract SIC data.

        Args:
            row: Selenium WebElement for table row
            url: Source URL

        Returns:
            SICData object or None if invalid
        """
        try:
            cells = row.find_elements(By.TAG_NAME, "td")
            if len(cells) < 2:
                return None

            code = cells[0].text.strip()
            description = cells[1].text.strip()

            if code and description:
                try:
                    sic_entry = SICData(
                        sic_code=code,
                        description=description,
                        source_url=url,
                    )
                    self.items_extracted += 1
                    return sic_entry
                except ValueError as e:
                    logger.debug(f"Invalid SIC data from {url}: {e}")
                    return None

        except (NoSuchElementException, ElementNotInteractableException) as e:
            logger.debug(f"Element interaction error in row processing: {e}")
            return None

        return None

    def _handle_extract_error(self, error: Exception, url: str) -> None:
        """Handle extraction errors and update error count.

        Args:
            error: The exception that occurred
            url: URL being processed
        """
        if isinstance(error, TimeoutException):
            logger.error(f"Timeout extracting data from {url}: {error}")
        elif isinstance(error, NoSuchElementException):
            logger.error(f"Element not found when extracting data from {url}: {error}")
        elif isinstance(error, WebDriverException):
            logger.error(f"WebDriver error extracting data from {url}: {error}")
        else:
            logger.error(f"Unexpected error extracting data from {url}: {error}")

        self.error_count += 1

    def extract_sic_data(self, url):
        """Extract SIC data from a specific division page"""
        try:
            logger.info(f"Accessing division page: {url}")
            self.driver.get(url)
            self.apply_rate_limiting()

            # Wait for the table to be present
            table = self.wait.until(
                EC.presence_of_element_located((By.CLASS_NAME, "views-table"))
            )

            # Extract data from the table
            rows = table.find_elements(By.TAG_NAME, "tr")
            data = []

            for row in rows[1:]:  # Skip header row
                sic_entry = self._process_table_row(row, url)
                if sic_entry:
                    data.append(sic_entry)

            logger.info(f"Extracted {len(data)} valid entries from {url}")
            return data

        except Exception as e:
            self._handle_extract_error(e, url)
            return None

    def save_progress(
        self, data: Optional[List[SICData]] = None, filename: Optional[str] = None
    ) -> bool:
        """Save current progress to avoid losing data with enhanced error handling"""
        if data is None:
            data = self.all_data

        if filename is None:
            filename = self.progress_file

        try:
            # Ensure directory exists
            progress_path = Path(filename)
            progress_path.parent.mkdir(parents=True, exist_ok=True)

            # Convert data to serializable format
            serializable_data = [
                item.to_dict() if hasattr(item, "to_dict") else item for item in data
            ]

            # Create backup of existing file
            if progress_path.exists():
                backup_path = progress_path.with_suffix(".bak")
                try:
                    progress_path.rename(backup_path)
                except Exception as e:
                    logger.warning(f"Could not create backup: {e}")

            # Write new progress file
            with open(filename, "w", encoding="utf-8") as f:
                json.dump(
                    {
                        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
                        "total_items": len(serializable_data),
                        "pages_processed": self.pages_processed,
                        "error_count": self.error_count,
                        "data": serializable_data,
                    },
                    f,
                    ensure_ascii=False,
                    indent=2,
                )

            logger.info(f"Progress saved to {filename} ({len(data)} items)")
            return True

        except PermissionError as e:
            logger.error(f"Permission denied saving progress to {filename}: {e}")
            return False
        except Exception as e:
            logger.error(f"Error saving progress: {e}")
            return False

    def load_progress(self, filename: Optional[str] = None) -> bool:
        """Load existing progress if available"""
        if filename is None:
            filename = self.progress_file

        try:
            progress_path = Path(filename)
            if not progress_path.exists():
                logger.info("No progress file found, starting fresh")
                return False

            with open(filename, "r", encoding="utf-8") as f:
                progress_data = json.load(f)

            # Load data with validation
            if "data" in progress_data:
                loaded_data = []
                for item in progress_data["data"]:
                    try:
                        if isinstance(item, dict):
                            sic_data = SICData(**item)
                            loaded_data.append(sic_data)
                        else:
                            # Handle old format
                            loaded_data.append(item)
                    except Exception as e:
                        logger.debug(f"Skipping invalid progress item: {e}")
                        continue

                self.all_data = loaded_data
                self.pages_processed = progress_data.get("pages_processed", 0)
                self.error_count = progress_data.get("error_count", 0)

                logger.info(f"Loaded {len(self.all_data)} items from progress file")
                logger.info(
                    f"Previous session: {self.pages_processed} pages, {self.error_count} errors"
                )
                return True

            return False

        except Exception as e:
            logger.error(f"Error loading progress: {e}")
            return False

    def _should_stop_processing(self) -> bool:
        """Check if processing should stop due to error limit.

        Returns:
            True if error limit reached
        """
        if self.error_count >= self.max_errors:
            logger.error("Maximum error limit reached. Stopping.")
            return True
        return False

    def _extract_division_data_with_retry(self, link: str):
        """Extract division data with retry logic.

        Args:
            link: Division URL to process

        Returns:
            Extracted data or None if all attempts failed
        """
        for attempt in range(self.max_retries):
            try:
                return self.extract_sic_data(link)
            except Exception as e:
                logger.warning(f"Attempt {attempt + 1} failed for {link}: {e}")
                if attempt < self.max_retries - 1:
                    wait_time = 2**attempt  # Exponential backoff
                    logger.info(f"Waiting {wait_time}s before retry...")
                    time.sleep(wait_time)
                else:
                    logger.error(f"All attempts failed for {link}")
        return None

    def _process_division_data(self, division_data):
        """Process and store division data.

        Args:
            division_data: Extracted division data
        """
        if division_data:
            self.all_data.extend(division_data)
            self.pages_processed += 1

            # Save progress periodically
            if self.pages_processed % 5 == 0:
                self.save_progress()

    def _log_progress_report(self, current_index: int, total_divisions: int):
        """Log progress report.

        Args:
            current_index: Current division index
            total_divisions: Total number of divisions
        """
        if current_index % 10 == 0:
            elapsed = time.time() - self.start_time
            rate = current_index / elapsed * 60  # pages per minute
            logger.info(
                f"Progress: {current_index}/{total_divisions} pages, "
                f"{len(self.all_data)} items, "
                f"{rate:.1f} pages/min, "
                f"{self.error_count} errors"
            )

    def _finalize_scraping(self) -> bool:
        """Finalize scraping and save results.

        Returns:
            True if successful, False otherwise
        """
        if self.all_data:
            logger.info(f"Scraping completed. Total items: {len(self.all_data)}")
            success = self.save_final_results()
            if success:
                logger.info("Data extraction completed and saved successfully")
                return True
            else:
                logger.error("Failed to save final results")
                return False
        else:
            logger.warning("No data collected.")
            return False

    def run(self) -> bool:
        """Main execution method with comprehensive error handling and recovery"""
        self.start_time = time.time()

        try:
            logger.info("Starting OSHA SIC data scraping...")

            # Load existing progress
            self.load_progress()

            # Get division links
            division_links = self.get_division_links()
            if not division_links:
                logger.error("No division links found. Exiting.")
                return False

            logger.info(f"Found {len(division_links)} division links")

            # Process each division with error recovery
            for i, link in enumerate(division_links, 1):
                try:
                    logger.info(
                        f"Processing division {i}/{len(division_links)}: {link}"
                    )

                    if self._should_stop_processing():
                        break

                    # Apply rate limiting
                    self.apply_rate_limiting()

                    # Extract data with retry logic
                    division_data = self._extract_division_data_with_retry(link)
                    self._process_division_data(division_data)

                    # Progress reporting
                    self._log_progress_report(i, len(division_links))

                except KeyboardInterrupt:
                    logger.info("Received keyboard interrupt. Saving progress...")
                    self.save_progress()
                    return False
                except Exception as e:
                    logger.error(f"Error processing division {i}: {e}")
                    self.error_count += 1
                    continue

            # Final processing and validation
            return self._finalize_scraping()

        except Exception as e:
            logger.error(f"Critical error in main execution: {e}")
            # Try to save whatever we have
            if self.all_data:
                logger.info("Attempting to save partial data...")
                self.save_progress()
            return False
        finally:
            self.cleanup()

    def save_final_results(self) -> bool:
        """Save final results with validation and multiple formats"""
        try:
            if not self.all_data:
                logger.warning("No data to save")
                return False

            # Convert to DataFrame with validation
            data_dicts = []
            valid_items = 0

            for item in self.all_data:
                try:
                    if hasattr(item, "to_dict"):
                        data_dicts.append(item.to_dict())
                    else:
                        # Handle legacy format
                        data_dicts.append(item)
                    valid_items += 1
                except Exception as e:
                    logger.debug(f"Skipping invalid item: {e}")
                    continue

            if not data_dicts:
                logger.error("No valid data to save")
                return False

            # Save as CSV
            df = pd.DataFrame(data_dicts)
            csv_file = "sic_manual_data.csv"
            df.to_csv(csv_file, index=False, encoding="utf-8")
            logger.info(f"CSV saved to {csv_file} ({valid_items} valid items)")

            # Save as JSON for backup
            json_file = "sic_manual_data.json"
            with open(json_file, "w", encoding="utf-8") as f:
                json.dump(data_dicts, f, ensure_ascii=False, indent=2)
            logger.info(f"JSON saved to {json_file}")

            # Generate summary report
            self.generate_summary_report(valid_items)

            return True

        except Exception as e:
            logger.error(f"Error saving final results: {e}")
            return False

    def generate_summary_report(self, item_count: int) -> None:
        """Generate a summary report of the scraping session"""
        try:
            elapsed = time.time() - self.start_time if self.start_time else 0

            report = f"""
OSHA SIC Data Scraping Summary Report
====================================
Completed: {time.strftime('%Y-%m-%d %H:%M:%S')}
Duration: {elapsed:.1f} seconds ({elapsed/60:.1f} minutes)

Results:
- Total valid items extracted: {item_count}
- Pages processed: {self.pages_processed}
- Errors encountered: {self.error_count}
- Average extraction rate: {item_count/elapsed*60:.1f} items/minute
- Success rate: {(self.pages_processed-self.error_count)/max(self.pages_processed,1)*100:.1f}%

Output Files:
- sic_manual_data.csv
- sic_manual_data.json
- {self.progress_file}
"""

            report_file = "scraping_summary.txt"
            with open(report_file, "w", encoding="utf-8") as f:
                f.write(report)

            logger.info(f"Summary report saved to {report_file}")
            print(report)

        except Exception as e:
            logger.error(f"Error generating summary report: {e}")

    def cleanup(self) -> None:
        """Clean up resources safely"""
        try:
            if self.driver:
                logger.info("Closing WebDriver...")
                self.driver.quit()
                self.driver = None
            logger.info("Cleanup completed successfully")
        except Exception as e:
            logger.warning(f"Error during cleanup: {e}")

    def __enter__(self):
        """Context manager entry"""
        return self

    def __exit__(self, exc_type, exc_val, _exc_tb):
        """Context manager exit"""
        self.cleanup()
        if exc_type:
            logger.error(
                f"Exception in context manager: {exc_type.__name__}: {exc_val}"
            )
        return False


def main():
    """Main function with enhanced error handling and configuration"""
    import argparse

    parser = argparse.ArgumentParser(
        description="OSHA SIC Data Scraper with Selenium",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )

    parser.add_argument(
        "--headless",
        action="store_true",
        default=True,
        help="Run browser in headless mode (default: True)",
    )
    parser.add_argument(
        "--timeout",
        type=int,
        default=20,
        help="Page load timeout in seconds (default: 20)",
    )
    parser.add_argument(
        "--retries", type=int, default=3, help="Max retries per page (default: 3)"
    )
    parser.add_argument(
        "--min-delay",
        type=float,
        default=2.0,
        help="Minimum delay between requests (default: 2.0)",
    )
    parser.add_argument(
        "--max-delay",
        type=float,
        default=8.0,
        help="Maximum delay between requests (default: 8.0)",
    )
    parser.add_argument(
        "--verbose", "-v", action="store_true", help="Enable verbose logging"
    )
    parser.add_argument(
        "--progress-file",
        default="sic_data_progress.json",
        help="Progress file path (default: sic_data_progress.json)",
    )

    args = parser.parse_args()

    # Configure logging level
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
        logger.debug("Verbose logging enabled")

    try:
        logger.info("Starting OSHA SIC data scraper...")

        # Create rate limiter
        rate_limiter = RateLimiter(
            min_delay=args.min_delay, max_delay=args.max_delay, burst_protection=True
        )

        # Use context manager for proper cleanup
        with OSHASeleniumScraper(
            headless=args.headless,
            timeout=args.timeout,
            max_retries=args.retries,
            rate_limiter=rate_limiter,
        ) as scraper:

            scraper.progress_file = args.progress_file
            success = scraper.run()

            if success:
                logger.info("✅ Scraping completed successfully")
                print("✅ OSHA SIC data scraping completed successfully!")
            else:
                logger.error("❌ Scraping failed")
                print("❌ Scraping failed - check logs for details")
                return 1

        return 0

    except KeyboardInterrupt:
        logger.info("Scraping interrupted by user")
        print("\n⚠️  Scraping interrupted by user")
        return 130
    except Exception as e:
        logger.error(f"Critical error in main: {e}")
        print(f"💥 Critical error: {e}")
        return 1


if __name__ == "__main__":
    import sys

    sys.exit(main())
