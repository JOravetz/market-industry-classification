#!/usr/bin/env python3
"""
SIC Code HTML to CSV Parser
Downloads and extracts SIC Code, Office, and Industry Title from SEC HTML table

Features:
- Comprehensive error handling with graceful degradation
- Exponential backoff retry mechanism
- Input validation and sanitization
- Rate limiting and timeout handling
- Detailed logging for troubleshooting
- Data validation and integrity checks
"""

import csv
import logging
import re
import sys
import time
from contextlib import contextmanager
from dataclasses import dataclass
from enum import Enum
from html import unescape
from pathlib import Path
from typing import Any, Dict, Optional, Tuple
from urllib.parse import urlparse

import requests

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[logging.FileHandler("edgar_sic_parser.log"), logging.StreamHandler()],
)
logger = logging.getLogger(__name__)


class ParseMode(Enum):
    """Available parsing modes for HTML content"""

    BEAUTIFUL_SOUP = "beautiful_soup"
    REGEX = "regex"
    HYBRID = "hybrid"


@dataclass
class SICEntry:
    """Data class for SIC code entries with validation"""

    sic_code: str
    office: str
    industry_title: str

    def __post_init__(self):
        """Validate SIC entry data"""
        self.sic_code = self._validate_sic_code(self.sic_code)
        self.office = self._sanitize_text(self.office)
        self.industry_title = self._sanitize_text(self.industry_title)

    def _validate_sic_code(self, code: str) -> str:
        """Validate and sanitize SIC code"""
        if not code:
            raise ValueError("SIC code cannot be empty")

        # Remove whitespace and ensure it's a valid SIC code format
        code = str(code).strip()
        if not re.match(r"^\d{4}$", code):
            raise ValueError(f"Invalid SIC code format: {code}")

        return code

    def _sanitize_text(self, text: str) -> str:
        """Sanitize text content"""
        if not text:
            return ""

        # Remove excessive whitespace and normalize
        text = re.sub(r"\s+", " ", str(text).strip())
        # Remove potentially harmful characters
        text = re.sub(r"[\x00-\x08\x0B\x0C\x0E-\x1F\x7F]", "", text)

        return text

    def to_dict(self) -> Dict[str, str]:
        """Convert to dictionary for CSV writing"""
        return {
            "SIC_Code": self.sic_code,
            "Office": self.office,
            "Industry_Title": self.industry_title,
        }


class RateLimiter:
    """Simple rate limiter to avoid overwhelming servers"""

    def __init__(self, calls_per_second: float = 1.0):
        self.calls_per_second = calls_per_second
        self.last_call_time = 0.0

    def wait_if_needed(self):
        """Wait if necessary to maintain rate limit"""
        current_time = time.time()
        elapsed = current_time - self.last_call_time
        min_interval = 1.0 / self.calls_per_second

        if elapsed < min_interval:
            sleep_time = min_interval - elapsed
            logger.debug(f"Rate limiting: sleeping for {sleep_time:.2f} seconds")
            time.sleep(sleep_time)

        self.last_call_time = time.time()


@contextmanager
def timeout_handler(timeout_seconds: int):
    """Context manager for handling timeouts"""
    import signal

    def timeout_handler_func(_signum, _frame):
        raise TimeoutError(f"Operation timed out after {timeout_seconds} seconds")

    # Set the signal handler and timeout
    old_handler = signal.signal(signal.SIGALRM, timeout_handler_func)
    signal.alarm(timeout_seconds)

    try:
        yield
    finally:
        # Restore the old signal handler and cancel the alarm
        signal.alarm(0)
        signal.signal(signal.SIGALRM, old_handler)


def _validate_fetch_parameters(user_agent: str, timeout: int, retries: int) -> None:
    """
    Validate input parameters for fetch operation.

    Args:
        user_agent: User agent string
        timeout: Request timeout in seconds
        retries: Number of retry attempts

    Raises:
        ValueError: If parameters are invalid
    """
    if not user_agent or not isinstance(user_agent, str):
        raise ValueError("User agent must be a non-empty string")

    if timeout <= 0 or timeout > 300:
        raise ValueError("Timeout must be between 1 and 300 seconds")

    if retries < 1 or retries > 10:
        raise ValueError("Retries must be between 1 and 10")


def _validate_html_response(response_text: str) -> None:
    """
    Validate HTML response content.

    Args:
        response_text: HTML response text

    Raises:
        ValueError: If response is invalid
    """
    if not response_text or len(response_text) < 100:
        raise ValueError("Response content is empty or too short")

    # Basic HTML validation
    if not any(tag in response_text.lower() for tag in ["<html", "<table", "<tbody"]):
        raise ValueError("Response does not appear to contain valid HTML")


def _handle_http_error_status(
    response: requests.Response, attempt: int, retries: int
) -> Optional[Exception]:
    """
    Handle non-200 HTTP status codes.

    Args:
        response: HTTP response object
        attempt: Current attempt number
        retries: Total retry attempts

    Returns:
        Exception to be stored or None if success
    """
    status_code = response.status_code

    if status_code == 403:
        logger.warning(f"Access forbidden (403) - attempt {attempt + 1}")
        if attempt < retries - 1:
            wait_time = min(30 * (2**attempt), 300)
            logger.info(f"Waiting {wait_time} seconds due to access restriction")
            time.sleep(wait_time)
        return requests.exceptions.HTTPError(f"403 Forbidden: {response.text[:200]}")

    elif status_code == 429:
        logger.warning(f"Rate limited (429) - attempt {attempt + 1}")
        retry_after = response.headers.get("Retry-After", "60")
        try:
            wait_time = min(int(retry_after), 300)
        except ValueError:
            wait_time = 60

        if attempt < retries - 1:
            logger.info(f"Waiting {wait_time} seconds due to rate limiting")
            time.sleep(wait_time)
        return requests.exceptions.HTTPError("429 Rate Limited")

    elif status_code >= 500:
        logger.warning(f"Server error ({status_code}) - attempt {attempt + 1}")
        return requests.exceptions.HTTPError(f"Server error: {status_code}")

    else:
        logger.warning(f"Unexpected status code: {status_code}")
        return requests.exceptions.HTTPError(
            f"HTTP {status_code}: {response.text[:200]}"
        )


def _handle_request_exception(e: Exception, attempt: int) -> Exception:
    """
    Handle request exceptions and log appropriately.

    Args:
        e: Exception that occurred
        attempt: Current attempt number

    Returns:
        Exception to be stored
    """
    if isinstance(e, TimeoutError):
        logger.warning(f"Timeout error on attempt {attempt + 1}: {e}")
    elif isinstance(e, requests.exceptions.Timeout):
        logger.warning(f"Request timeout on attempt {attempt + 1}: {e}")
    elif isinstance(e, requests.exceptions.ConnectionError):
        logger.warning(f"Connection error on attempt {attempt + 1}: {e}")
    elif isinstance(e, requests.exceptions.RequestException):
        logger.warning(f"Request error on attempt {attempt + 1}: {e}")
    elif isinstance(e, ValueError):
        logger.error(f"Validation error on attempt {attempt + 1}: {e}")
    else:
        logger.error(f"Unexpected error on attempt {attempt + 1}: {e}")

    return e


def fetch_sec_sic_html(
    user_agent: str = "ProcessSnapshotBot/1.0 (+mailto:jjoravet@gmail.com)",
    timeout: int = 30,
    retries: int = 3,
    rate_limiter: Optional[RateLimiter] = None,
) -> Optional[str]:
    """
    Fetch SIC codes HTML from SEC.gov with comprehensive error handling and validation

    Args:
        user_agent (str): User agent string (include your contact info)
        timeout (int): Request timeout in seconds
        retries (int): Number of retry attempts
        rate_limiter (RateLimiter): Optional rate limiter instance

    Returns:
        str: HTML content or None if failed

    Raises:
        ValueError: If invalid parameters are provided
        ConnectionError: If unable to connect after all retries
    """
    # Input validation
    _validate_fetch_parameters(user_agent, timeout, retries)

    # Validate and sanitize URL
    url = "https://www.sec.gov/search-filings/standard-industrial-classification-sic-code-list"
    parsed_url = urlparse(url)
    if not parsed_url.scheme or not parsed_url.netloc:
        raise ValueError(f"Invalid URL: {url}")

    # Initialize rate limiter if not provided
    if rate_limiter is None:
        rate_limiter = RateLimiter(calls_per_second=0.5)

    headers = {
        "User-Agent": user_agent,
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.5",
        "Accept-Encoding": "gzip,deflate,br",
        "Connection": "keep-alive",
        "Upgrade-Insecure-Requests": "1",
        "Cache-Control": "no-cache",
        "Pragma": "no-cache",
        "DNT": "1",
        "Sec-Fetch-Dest": "document",
        "Sec-Fetch-Mode": "navigate",
        "Sec-Fetch-Site": "none",
        "Sec-Fetch-User": "?1",
    }

    # Create session for connection pooling and cookie handling
    session = requests.Session()
    session.headers.update(headers)

    last_exception = None

    for attempt in range(retries):
        try:
            # Apply rate limiting
            rate_limiter.wait_if_needed()

            logger.info(
                f"Fetching SIC codes from SEC.gov (attempt {attempt + 1}/{retries})"
            )

            # Calculate exponential backoff timeout
            attempt_timeout = min(timeout * (1.5**attempt), timeout * 3)

            with timeout_handler(int(attempt_timeout)):
                response = session.get(
                    url, timeout=attempt_timeout, allow_redirects=True
                )

            # Handle successful response
            if response.status_code == 200:
                logger.info("Successfully downloaded SIC codes HTML")
                _validate_html_response(response.text)
                logger.info(
                    f"Downloaded {len(response.text)} characters of HTML content"
                )
                return response.text

            # Handle error status codes
            last_exception = _handle_http_error_status(response, attempt, retries)

        except Exception as e:
            last_exception = _handle_request_exception(e, attempt)

        # Exponential backoff for retries (except for last attempt)
        if attempt < retries - 1:
            wait_time = min(2**attempt, 60)  # Cap at 60 seconds
            logger.info(f"Waiting {wait_time} seconds before retry...")
            time.sleep(wait_time)

    # Clean up session
    session.close()

    logger.error(f"Failed to fetch SIC codes after {retries} attempts")
    if last_exception:
        raise ConnectionError(
            f"Unable to fetch data: {last_exception}"
        ) from last_exception

    return None


def _validate_html_file_path(html_file: str) -> Path:
    """
    Validate HTML file path exists and is readable.

    Args:
        html_file: Path to HTML file

    Returns:
        Path object

    Raises:
        ValueError: If file is invalid
        FileNotFoundError: If file doesn't exist
    """
    if not html_file or not isinstance(html_file, str):
        raise ValueError("HTML file path must be a non-empty string")

    html_path = Path(html_file)

    if not html_path.exists():
        raise FileNotFoundError(f"HTML file not found: {html_file}")

    if not html_path.is_file():
        raise ValueError(f"Path is not a file: {html_file}")

    # Check file size
    file_size = html_path.stat().st_size
    if file_size == 0:
        raise ValueError(f"HTML file is empty: {html_file}")

    if file_size > 50 * 1024 * 1024:  # 50MB limit
        raise ValueError(
            f"HTML file too large ({file_size / 1024 / 1024:.1f}MB): {html_file}"
        )

    return html_path


def _read_html_file_with_encoding(html_file: str) -> str:
    """
    Read HTML file with multiple encoding attempts.

    Args:
        html_file: Path to HTML file

    Returns:
        HTML content as string

    Raises:
        ValueError: If unable to read with any encoding
    """
    encodings = ["utf-8", "utf-8-sig", "latin-1", "cp1252"]

    for encoding in encodings:
        try:
            with open(html_file, "r", encoding=encoding) as f:
                html_content = f.read()
            logger.debug(f"Successfully read file with {encoding} encoding")
            return html_content
        except UnicodeDecodeError:
            logger.debug(f"Failed to read with {encoding} encoding")
            continue

    raise ValueError(
        f"Unable to read HTML file with any supported encoding: {html_file}"
    )


def parse_sic_html_file_to_csv(
    html_file: str, csv_file: str, parse_mode: ParseMode = ParseMode.HYBRID
) -> int:
    """
    Parse HTML file containing SIC codes table and convert to CSV
    (Legacy function for backward compatibility with enhanced error handling)

    Args:
        html_file (str): Path to input HTML file
        csv_file (str): Path to output CSV file
        parse_mode (ParseMode): Parsing mode to use

    Returns:
        int: Number of SIC codes parsed

    Raises:
        FileNotFoundError: If HTML file doesn't exist
        ValueError: If file content is invalid
        PermissionError: If unable to read/write files
    """
    # Validate CSV output path
    if not csv_file or not isinstance(csv_file, str):
        raise ValueError("CSV file path must be a non-empty string")

    csv_path = Path(csv_file)

    # Validate output directory
    csv_dir = csv_path.parent
    if not csv_dir.exists():
        logger.info(f"Creating output directory: {csv_dir}")
        csv_dir.mkdir(parents=True, exist_ok=True)

    try:
        # Validate HTML file
        _validate_html_file_path(html_file)

        logger.info(f"Reading HTML file: {html_file}")

        # Read with encoding handling
        html_content = _read_html_file_with_encoding(html_file)

        # Validate HTML content
        if len(html_content.strip()) < 10:
            raise ValueError("HTML content is too short to be valid")

        return parse_sic_html_to_csv(html_content, csv_file, parse_mode)

    except FileNotFoundError:
        raise
    except PermissionError as e:
        logger.error(f"Permission denied accessing file: {e}")
        raise
    except UnicodeDecodeError as e:
        logger.error(f"Unicode decode error: {e}")
        raise ValueError(f"Unable to decode HTML file: {e}")
    except Exception as e:
        logger.error(f"Unexpected error reading HTML file: {e}")
        raise ValueError(f"Error reading HTML file: {e}") from e


def parse_sic_html_to_csv(
    html_content: str, csv_file: str, parse_mode: ParseMode = ParseMode.HYBRID
) -> int:
    """
    Parse HTML content containing SIC codes and convert to CSV with fallback strategies

    Args:
        html_content (str): HTML content as string
        csv_file (str): Path to output CSV file
        parse_mode (ParseMode): Parsing strategy to use

    Returns:
        int: Number of SIC codes parsed

    Raises:
        ValueError: If HTML content is invalid or parsing fails
    """
    if not html_content or not isinstance(html_content, str):
        raise ValueError("HTML content must be a non-empty string")

    if len(html_content.strip()) < 10:
        raise ValueError("HTML content is too short to contain valid data")

    logger.info(f"Parsing HTML content using {parse_mode.value} mode")

    try:
        if parse_mode == ParseMode.BEAUTIFUL_SOUP:
            return parse_sic_html_beautiful_soup(html_content, csv_file)
        elif parse_mode == ParseMode.REGEX:
            return parse_sic_html_regex(html_content, csv_file)
        elif parse_mode == ParseMode.HYBRID:
            # Try BeautifulSoup first, fall back to regex
            try:
                count = parse_sic_html_beautiful_soup(html_content, csv_file)
                if count > 0:
                    return count
                logger.warning("BeautifulSoup parsing returned 0 results, trying regex")
            except Exception as e:
                logger.warning(f"BeautifulSoup parsing failed: {e}, trying regex")

            return parse_sic_html_regex(html_content, csv_file)
        else:
            raise ValueError(f"Unknown parse mode: {parse_mode}")

    except Exception as e:
        logger.error(f"HTML parsing failed: {e}")
        raise ValueError(f"Failed to parse HTML content: {e}") from e


def _parse_html_with_beautiful_soup(html_content: str):
    """
    Parse HTML content using BeautifulSoup with fallback parsers.

    Args:
        html_content: HTML content to parse

    Returns:
        BeautifulSoup object

    Raises:
        ImportError: If BeautifulSoup not available
    """
    from bs4 import BeautifulSoup, FeatureNotFound

    parsers = ["lxml", "html.parser", "html5lib"]
    soup = None

    for parser in parsers:
        try:
            soup = BeautifulSoup(html_content, parser)
            logger.debug(f"Successfully parsed HTML with {parser}")
            break
        except FeatureNotFound:
            logger.debug(f"Parser {parser} not available")
            continue
        except Exception as e:
            logger.debug(f"Parser {parser} failed: {e}")
            continue

    if soup is None:
        soup = BeautifulSoup(html_content, "html.parser")  # Fallback

    return soup


def _find_data_table(soup):
    """
    Find the main data table in parsed HTML.

    Args:
        soup: BeautifulSoup object

    Returns:
        Table element or None

    Raises:
        ValueError: If no table found
    """
    table_selectors = [
        "table",
        ".table",
        "#sic-table",
        "table.data",
        'table[class*="sic"]',
    ]

    for selector in table_selectors:
        tables = soup.select(selector)
        if tables:
            # Find the largest table (likely the data table)
            table = max(tables, key=lambda t: len(t.find_all("tr")))
            logger.debug(f"Found table using selector: {selector}")
            return table

    logger.warning("No table found in HTML content")
    raise ValueError("No table found in HTML content")


def _extract_cell_data(cells: list) -> list:
    """
    Extract and clean cell data from table cells.

    Args:
        cells: List of table cell elements

    Returns:
        List of cleaned cell text
    """
    cell_data = []
    for cell in cells[:3]:  # Only take first 3 cells
        text = cell.get_text(strip=True)
        # Clean up text
        text = re.sub(r"\s+", " ", text)
        text = text.replace("\u00a0", " ")  # Replace non-breaking spaces
        cell_data.append(text)
    return cell_data


def _is_valid_sic_row(cell_data: list, row_num: int) -> bool:
    """
    Validate if a row contains valid SIC data.

    Args:
        cell_data: List of cell text
        row_num: Row number for logging

    Returns:
        bool: True if valid, False otherwise
    """
    sic_code = cell_data[0]

    # Skip header row
    if sic_code.upper() in ["SIC CODE", "SIC", "CODE"]:
        logger.debug(f"Skipping header row {row_num}")
        return False

    # Validate SIC code format (4 digits)
    if not re.match(r"^\d{4}$", sic_code):
        logger.debug(f"Skipping row {row_num}: invalid SIC code format '{sic_code}'")
        return False

    # Validate description is not empty
    if not cell_data[2] or len(cell_data[2].strip()) < 3:
        logger.debug(f"Skipping row {row_num}: empty or too short description")
        return False

    return True


def parse_sic_html_beautiful_soup(html_content: str, csv_file: str) -> int:
    """
    Parse HTML using BeautifulSoup with comprehensive error handling and validation

    Args:
        html_content (str): HTML content as string
        csv_file (str): Path to output CSV file

    Returns:
        int: Number of SIC codes parsed

    Raises:
        ImportError: If BeautifulSoup is not available
        ValueError: If parsing fails or no valid data found
    """
    try:
        logger.debug("Parsing HTML with BeautifulSoup")

        # Parse HTML with BeautifulSoup
        soup = _parse_html_with_beautiful_soup(html_content)

        # Find the data table
        table = _find_data_table(soup)

        # Extract all rows
        rows = table.find_all("tr")
        logger.debug(f"Found {len(rows)} rows in table")

        if len(rows) < 2:  # Must have at least header + 1 data row
            raise ValueError(f"Table has insufficient data: {len(rows)} rows")

        sic_entries = []

        # Process rows with validation
        for i, row in enumerate(rows):
            try:
                cells = row.find_all(["td", "th"])

                # Skip header row and insufficient data
                if len(cells) < 3:
                    logger.debug(f"Skipping row {i}: insufficient cells ({len(cells)})")
                    continue

                # Extract cell data with cleaning
                cell_data = _extract_cell_data(cells)

                # Validate row data
                if not _is_valid_sic_row(cell_data, i):
                    continue

                # Create validated SIC entry
                try:
                    sic_entry = SICEntry(
                        sic_code=cell_data[0],
                        office=cell_data[1],
                        industry_title=cell_data[2],
                    )
                    sic_entries.append(sic_entry)

                except ValueError as e:
                    logger.debug(f"Skipping row {i}: validation failed - {e}")
                    continue

            except Exception as e:
                logger.debug(f"Error processing row {i}: {e}")
                continue

        if not sic_entries:
            raise ValueError("No valid SIC codes found in HTML content")

        # Write to CSV with validation
        write_sic_entries_to_csv(sic_entries, csv_file)

        logger.info(
            f"Successfully parsed {len(sic_entries)} SIC codes with BeautifulSoup"
        )
        return len(sic_entries)

    except ImportError as e:
        logger.error(
            "BeautifulSoup not available. Install with: pip install beautifulsoup4"
        )
        raise ImportError(
            "BeautifulSoup library required. Install with: pip install beautifulsoup4"
        ) from e

    except Exception as e:
        logger.error(f"Error parsing HTML with BeautifulSoup: {e}")
        raise ValueError(f"BeautifulSoup parsing failed: {e}") from e


def _clean_html_content(html_content: str) -> str:
    """
    Remove comments and script/style tags from HTML.

    Args:
        html_content: Raw HTML content

    Returns:
        Cleaned HTML content
    """
    # Remove HTML comments
    cleaned = re.sub(r"<!--.*?-->", "", html_content, flags=re.DOTALL)
    # Remove script/style tags and content
    cleaned = re.sub(
        r"<(script|style).*?</\1>",
        "",
        cleaned,
        flags=re.DOTALL | re.IGNORECASE,
    )
    return cleaned


def _extract_regex_cell_data(row_html: str) -> Optional[list]:
    """
    Extract cell data from table row HTML using regex.

    Args:
        row_html: HTML content of a single row

    Returns:
        List of cell data or None if insufficient cells
    """
    # Extract cell content
    cell_pattern = r"<t[dh][^>]*>(.*?)</t[dh]>"
    cells = re.findall(cell_pattern, row_html, re.DOTALL | re.IGNORECASE)

    if len(cells) < 3:
        return None

    # Clean cell content
    cell_data = []
    for cell in cells[:3]:
        # Remove HTML tags
        text = re.sub(r"<[^>]+>", "", cell)
        # Decode HTML entities
        text = unescape(text)
        # Clean whitespace
        text = re.sub(r"\s+", " ", text.strip())
        cell_data.append(text)

    return cell_data


def _is_valid_regex_sic_row(cell_data: list) -> bool:
    """
    Validate SIC row data extracted via regex.

    Args:
        cell_data: List of cell text

    Returns:
        bool: True if valid, False otherwise
    """
    sic_code = cell_data[0]

    # Skip header row
    if sic_code.upper() in ["SIC CODE", "SIC", "CODE"]:
        return False

    # Validate SIC code
    if not re.match(r"^\d{4}$", sic_code):
        return False

    # Validate description
    if not cell_data[2] or len(cell_data[2].strip()) < 3:
        return False

    return True


def parse_sic_html_regex(html_content: str, csv_file: str) -> int:
    """
    Parse HTML using regex patterns as fallback method

    Args:
        html_content (str): HTML content as string
        csv_file (str): Path to output CSV file

    Returns:
        int: Number of SIC codes parsed

    Raises:
        ValueError: If parsing fails or no valid data found
    """
    logger.debug("Parsing HTML with regex patterns")

    try:
        # Clean HTML content
        cleaned_html = _clean_html_content(html_content)

        # Extract table rows using regex
        row_pattern = r"<tr[^>]*>(.*?)</tr>"
        rows = re.findall(row_pattern, cleaned_html, re.DOTALL | re.IGNORECASE)

        if len(rows) < 2:
            raise ValueError(f"Insufficient table rows found: {len(rows)}")

        sic_entries = []

        for i, row_html in enumerate(rows):
            try:
                # Extract cell data
                cell_data = _extract_regex_cell_data(row_html)

                if cell_data is None:
                    continue

                # Validate row data
                if not _is_valid_regex_sic_row(cell_data):
                    continue

                # Create validated entry
                try:
                    sic_entry = SICEntry(
                        sic_code=cell_data[0],
                        office=cell_data[1],
                        industry_title=cell_data[2],
                    )
                    sic_entries.append(sic_entry)

                except ValueError:
                    continue

            except Exception as e:
                logger.debug(f"Error processing regex row {i}: {e}")
                continue

        if not sic_entries:
            raise ValueError("No valid SIC codes found with regex parsing")

        # Write to CSV
        write_sic_entries_to_csv(sic_entries, csv_file)

        logger.info(f"Successfully parsed {len(sic_entries)} SIC codes with regex")
        return len(sic_entries)

    except Exception as e:
        logger.error(f"Regex parsing failed: {e}")
        raise ValueError(f"Regex parsing failed: {e}") from e


def write_sic_entries_to_csv(sic_entries: list, csv_file: str) -> None:
    """
    Write SIC entries to CSV file with validation and error handling

    Args:
        sic_entries (list): List of SICEntry objects
        csv_file (str): Path to output CSV file

    Raises:
        ValueError: If entries are invalid
        PermissionError: If unable to write to file
    """
    if not sic_entries:
        raise ValueError("No SIC entries to write")

    csv_path = Path(csv_file)

    # Ensure output directory exists
    csv_path.parent.mkdir(parents=True, exist_ok=True)

    try:
        # Write to temporary file first for atomic operation
        temp_file = csv_path.with_suffix(".tmp")

        with open(temp_file, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(
                f,
                fieldnames=["SIC_Code", "Office", "Industry_Title"],
                quoting=csv.QUOTE_ALL,
            )

            # Write header
            writer.writeheader()

            # Write data with validation
            for entry in sic_entries:
                if not isinstance(entry, SICEntry):
                    raise ValueError(f"Invalid entry type: {type(entry)}")

                writer.writerow(entry.to_dict())

        # Atomic move
        temp_file.replace(csv_path)
        logger.debug(f"Successfully wrote {len(sic_entries)} entries to {csv_file}")

    except PermissionError as e:
        logger.error(f"Permission denied writing to {csv_file}: {e}")
        raise
    except Exception as e:
        logger.error(f"Error writing CSV file: {e}")
        # Clean up temp file if it exists
        if "temp_file" in locals() and temp_file.exists():
            temp_file.unlink(missing_ok=True)
        raise ValueError(f"Failed to write CSV file: {e}") from e


def _save_html_source(html_content: str, csv_file: str) -> None:
    """
    Save HTML source to file for debugging.

    Args:
        html_content: HTML content to save
        csv_file: CSV file path (used to derive HTML filename)
    """
    html_file = csv_file.replace(".csv", "_source.html")
    try:
        logger.info(f"Saving HTML source to: {html_file}")

        # Ensure directory exists
        Path(html_file).parent.mkdir(parents=True, exist_ok=True)

        with open(html_file, "w", encoding="utf-8") as f:
            f.write(html_content)

        logger.info(f"HTML source saved to: {html_file}")

    except Exception as e:
        logger.warning(f"Could not save HTML file: {e}")
        # Don't fail the entire process for this


def download_and_parse_sic_codes(
    csv_file: str,
    user_agent: Optional[str] = None,
    save_html: bool = False,
    timeout: int = 30,
    retries: int = 3,
    parse_mode: ParseMode = ParseMode.HYBRID,
    rate_limiter: Optional[RateLimiter] = None,
) -> int:
    """
    Download SIC codes from SEC.gov and parse to CSV with comprehensive error handling

    Args:
        csv_file (str): Path to output CSV file
        user_agent (str): User agent string (optional)
        save_html (bool): Whether to save the downloaded HTML file
        timeout (int): Request timeout in seconds
        retries (int): Number of retry attempts
        parse_mode (ParseMode): HTML parsing strategy
        rate_limiter (RateLimiter): Optional rate limiter instance

    Returns:
        int: Number of SIC codes parsed

    Raises:
        ValueError: If invalid parameters provided
        ConnectionError: If unable to download data
        PermissionError: If unable to write files
    """
    # Input validation
    if not csv_file or not isinstance(csv_file, str):
        raise ValueError("CSV file path must be a non-empty string")

    if user_agent is None:
        user_agent = "ProcessSnapshotBot/1.0 (+mailto:jjoravet@gmail.com)"

    # Initialize rate limiter if not provided
    if rate_limiter is None:
        rate_limiter = RateLimiter(calls_per_second=0.5)

    logger.info(f"Starting download and parse process for {csv_file}")

    # Download HTML content with retries and error handling
    logger.info("Downloading HTML content from SEC.gov...")
    html_content = fetch_sec_sic_html(
        user_agent=user_agent,
        timeout=timeout,
        retries=retries,
        rate_limiter=rate_limiter,
    )

    if not html_content:
        raise ConnectionError("Failed to download HTML content")

    logger.info(f"Downloaded {len(html_content)} characters of HTML content")

    # Optionally save HTML file for debugging
    if save_html:
        _save_html_source(html_content, csv_file)

    # Parse HTML content to CSV
    logger.info(f"Parsing HTML content using {parse_mode.value} mode")
    count = parse_sic_html_to_csv(html_content, csv_file, parse_mode)

    if count == 0:
        raise ValueError("No SIC codes were successfully parsed")

    logger.info(f"Successfully processed {count} SIC codes")
    return count


def _validate_csv_file_exists(csv_path: Path, validation_stats: Dict[str, Any]) -> bool:
    """
    Validate CSV file exists and is readable.

    Args:
        csv_path: Path to CSV file
        validation_stats: Stats dictionary to update

    Returns:
        bool: True if file exists and is valid, False otherwise
    """
    if not csv_path.exists():
        raise FileNotFoundError(f"CSV file not found: {csv_path}")

    if not csv_path.is_file():
        raise ValueError(f"Path is not a file: {csv_path}")

    validation_stats["file_size_bytes"] = csv_path.stat().st_size

    if validation_stats["file_size_bytes"] == 0:
        validation_stats["errors"].append("CSV file is empty")
        return False

    return True


def _read_csv_with_encoding(
    csv_file: str, validation_stats: Dict[str, Any]
) -> Optional[list]:
    """
    Read CSV file trying multiple encodings.

    Args:
        csv_file: Path to CSV file
        validation_stats: Stats dictionary to update

    Returns:
        List of rows or None if unable to read
    """
    encodings = ["utf-8", "utf-8-sig", "latin-1", "cp1252"]

    for encoding in encodings:
        try:
            with open(csv_file, "r", encoding=encoding, newline="") as f:
                reader = csv.reader(f)
                rows = list(reader)
            return rows
        except UnicodeDecodeError:
            validation_stats["encoding_issues"] += 1
            continue

    return None


def _validate_csv_headers(rows: list, validation_stats: Dict[str, Any]) -> None:
    """
    Validate CSV headers match expected format.

    Args:
        rows: List of CSV rows
        validation_stats: Stats dictionary to update
    """
    if not rows[0]:
        return

    expected_headers = ["SIC_Code", "Office", "Industry_Title"]
    actual_headers = rows[0]

    if len(actual_headers) != len(expected_headers):
        validation_stats["errors"].append(
            f"Wrong number of columns: expected {len(expected_headers)}, got {len(actual_headers)}"
        )

    for i, expected in enumerate(expected_headers):
        if i < len(actual_headers) and actual_headers[i] != expected:
            validation_stats["errors"].append(
                f"Wrong header at column {i}: expected '{expected}', got '{actual_headers[i]}'"
            )


def _validate_sic_code_row(
    row: list, row_num: int, seen_sic_codes: set, validation_stats: Dict[str, Any]
) -> None:
    """
    Validate a single data row from CSV.

    Args:
        row: CSV row data
        row_num: Row number for error reporting
        seen_sic_codes: Set of already seen SIC codes
        validation_stats: Stats dictionary to update
    """
    if len(row) < 3:
        validation_stats["errors"].append(
            f"Row {row_num}: insufficient columns ({len(row)})"
        )
        return

    sic_code = row[0].strip()
    office = row[1].strip()
    description = row[2].strip()

    # Validate SIC code format
    if re.match(r"^\d{4}$", sic_code):
        validation_stats["valid_sic_codes"] += 1

        # Check for duplicates
        if sic_code in seen_sic_codes:
            validation_stats["duplicate_sic_codes"] += 1
            validation_stats["errors"].append(
                f"Row {row_num}: duplicate SIC code {sic_code}"
            )
        else:
            seen_sic_codes.add(sic_code)
    else:
        validation_stats["invalid_sic_codes"] += 1
        validation_stats["errors"].append(
            f"Row {row_num}: invalid SIC code format '{sic_code}'"
        )

    # Check for empty descriptions
    if not description or len(description) < 3:
        validation_stats["empty_descriptions"] += 1
        validation_stats["errors"].append(
            f"Row {row_num}: empty or too short description"
        )

    # Store sample rows
    if len(validation_stats["sample_rows"]) < 5:
        validation_stats["sample_rows"].append(
            {
                "row_number": row_num,
                "sic_code": sic_code,
                "office": office[:50] + "..." if len(office) > 50 else office,
                "description": (
                    description[:50] + "..." if len(description) > 50 else description
                ),
            }
        )


def _log_validation_results(validation_stats: Dict[str, Any], is_valid: bool) -> None:
    """
    Log and print validation results.

    Args:
        validation_stats: Validation statistics
        is_valid: Whether validation passed
    """
    # Log validation results
    logger.info("CSV Validation Results:")
    logger.info(f"  Total rows: {validation_stats['total_rows']}")
    logger.info(f"  Data rows: {validation_stats['data_rows']}")
    logger.info(f"  Valid SIC codes: {validation_stats['valid_sic_codes']}")
    logger.info(f"  Invalid SIC codes: {validation_stats['invalid_sic_codes']}")
    logger.info(f"  Empty descriptions: {validation_stats['empty_descriptions']}")
    logger.info(f"  Duplicate codes: {validation_stats['duplicate_sic_codes']}")
    logger.info(f"  File size: {validation_stats['file_size_bytes']} bytes")
    logger.info(f"  Validation passed: {is_valid}")

    if validation_stats["errors"]:
        logger.warning(f"Validation errors ({len(validation_stats['errors'])})")
        for error in validation_stats["errors"][:10]:  # Show first 10 errors
            logger.warning(f"    {error}")

    # Print summary to console
    print("\n📊 CSV Validation Results:")
    print(f"   Total rows: {validation_stats['total_rows']}")
    print(f"   Data rows: {validation_stats['data_rows']}")
    print(f"   Valid SIC codes: {validation_stats['valid_sic_codes']}")
    print(f"   File size: {validation_stats['file_size_bytes']:,} bytes")

    if validation_stats["sample_rows"]:
        print("\n📋 Sample data rows:")
        for sample in validation_stats["sample_rows"]:
            print(f"   {sample['sic_code']}: {sample['description']}")

    if validation_stats["errors"]:
        print(f"\n⚠️  Validation issues found ({len(validation_stats['errors'])})")
        for error in validation_stats["errors"][:5]:  # Show first 5 errors
            print(f"   {error}")

    if is_valid:
        print("✅ CSV validation passed")
    else:
        print("❌ CSV validation failed")


def _determine_validation_passed(validation_stats: Dict[str, Any]) -> bool:
    """
    Determine if CSV validation passed based on stats.

    Args:
        validation_stats: Validation statistics

    Returns:
        bool: True if validation passed
    """
    return (
        validation_stats["total_rows"] > 1
        and validation_stats["valid_sic_codes"] > 0
        and validation_stats["invalid_sic_codes"] == 0
        and validation_stats["empty_descriptions"] == 0
        and len(validation_stats["errors"]) == 0
    )


def validate_csv_output(csv_file: str) -> Tuple[bool, Dict[str, Any]]:
    """
    Comprehensive validation of the generated CSV file

    Args:
        csv_file (str): Path to CSV file to validate

    Returns:
        Tuple[bool, Dict[str, Any]]: (is_valid, validation_stats)

    Raises:
        FileNotFoundError: If CSV file doesn't exist
    """
    validation_stats = {
        "total_rows": 0,
        "data_rows": 0,
        "valid_sic_codes": 0,
        "invalid_sic_codes": 0,
        "empty_descriptions": 0,
        "duplicate_sic_codes": 0,
        "encoding_issues": 0,
        "file_size_bytes": 0,
        "sample_rows": [],
        "errors": [],
    }

    try:
        csv_path = Path(csv_file)

        # Validate file exists
        if not _validate_csv_file_exists(csv_path, validation_stats):
            return False, validation_stats

        logger.info(f"Validating CSV file: {csv_file}")

        # Read CSV with encoding handling
        rows = _read_csv_with_encoding(csv_file, validation_stats)

        if rows is None:
            validation_stats["errors"].append(
                "Unable to read CSV file with any encoding"
            )
            return False, validation_stats

        validation_stats["total_rows"] = len(rows)

        if validation_stats["total_rows"] == 0:
            validation_stats["errors"].append("CSV file contains no rows")
            return False, validation_stats

        # Validate headers
        _validate_csv_headers(rows, validation_stats)

        # Validate data rows
        seen_sic_codes = set()
        validation_stats["data_rows"] = max(0, validation_stats["total_rows"] - 1)

        for i, row in enumerate(rows[1:], 1):  # Skip header
            _validate_sic_code_row(row, i, seen_sic_codes, validation_stats)

        # Determine if validation passed
        is_valid = _determine_validation_passed(validation_stats)

        # Log and print results
        _log_validation_results(validation_stats, is_valid)

        return is_valid, validation_stats

    except FileNotFoundError:
        raise
    except Exception as e:
        logger.error(f"Error validating CSV: {e}")
        validation_stats["errors"].append(f"Validation error: {e}")
        return False, validation_stats


def _configure_logging(args) -> None:
    """
    Configure logging based on command-line arguments.

    Args:
        args: Parsed command-line arguments
    """
    # Configure logging level
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
        logger.debug("Verbose logging enabled")

    # Configure log file
    if args.log_file:
        # Remove existing file handler and add new one
        logger.handlers = [
            h for h in logger.handlers if not isinstance(h, logging.FileHandler)
        ]
        file_handler = logging.FileHandler(args.log_file)
        file_handler.setFormatter(
            logging.Formatter("%(asctime)s - %(name)s - %(levelname)s - %(message)s")
        )
        logger.addHandler(file_handler)


def _test_connection(args) -> None:
    """
    Test connection to SEC.gov.

    Args:
        args: Parsed command-line arguments

    Exits:
        System exit with code 1 on failure
    """
    logger.info("Testing connection to SEC.gov...")
    rate_limiter = RateLimiter(calls_per_second=args.rate_limit)

    try:
        html_content = fetch_sec_sic_html(
            user_agent=args.user_agent,
            timeout=args.timeout,
            retries=1,
            rate_limiter=rate_limiter,
        )
        if html_content:
            logger.info("✅ Connection test successful!")
            logger.info(f"Retrieved {len(html_content)} characters")
            print("✅ Connection to SEC.gov is working")
        else:
            logger.error("❌ Connection test failed")
            print("❌ Unable to connect to SEC.gov")
            sys.exit(1)
    except Exception as e:
        logger.error(f"Connection test failed: {e}")
        print(f"❌ Connection test failed: {e}")
        sys.exit(1)


def _parse_legacy_mode(args) -> None:
    """
    Parse existing HTML file (legacy mode).

    Args:
        args: Parsed command-line arguments

    Exits:
        System exit with code 1 on failure
    """
    logger.info(f"Legacy mode: parsing existing HTML file {args.input}")

    try:
        count = parse_sic_html_file_to_csv(
            args.input, args.output_file, args.parse_mode
        )

        if count > 0:
            validate_csv_output(args.output_file)
            logger.info(f"✅ Success! {count} SIC codes written to {args.output_file}")
            print(f"✅ Success! {count} SIC codes written to {args.output_file}")
        else:
            logger.error("❌ Failed to parse any SIC codes")
            print("❌ Failed to parse any SIC codes")
            sys.exit(1)

    except Exception as e:
        logger.error(f"Error in legacy mode: {e}")
        print(f"❌ Error: {e}")
        sys.exit(1)


def _download_and_parse_mode(args) -> None:
    """
    Download and parse mode (standard operation).

    Args:
        args: Parsed command-line arguments

    Exits:
        System exit with code 1 on failure
    """
    logger.info("Downloading and parsing SIC codes from SEC.gov...")

    try:
        rate_limiter = RateLimiter(calls_per_second=args.rate_limit)

        count = download_and_parse_sic_codes(
            csv_file=args.output_file,
            user_agent=args.user_agent,
            save_html=args.save_html,
            timeout=args.timeout,
            retries=args.retries,
            parse_mode=args.parse_mode,
            rate_limiter=rate_limiter,
        )

        if count > 0:
            validate_csv_output(args.output_file)
            logger.info(f"✅ Success! {count} SIC codes written to {args.output_file}")
            print(f"✅ Success! {count} SIC codes written to {args.output_file}")
        else:
            logger.error("❌ Failed to parse any SIC codes")
            print("❌ Failed to parse any SIC codes")
            sys.exit(1)

    except Exception as e:
        logger.error(f"Error downloading and parsing: {e}")
        print(f"❌ Error: {e}")
        sys.exit(1)


def main() -> None:
    """Main entry point with comprehensive error handling and validation"""
    import argparse

    parser = argparse.ArgumentParser(
        description="Download and parse SIC codes from SEC.gov",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s sic_codes.csv
  %(prog)s sic_codes.csv --user-agent 'MyCompany/1.0 (+mailto:me@company.com)'
  %(prog)s sic_codes.csv --save-html --retries 5
  %(prog)s --input downloaded.html sic_codes.csv  # Parse existing HTML file
  %(prog)s --test-connection  # Test SEC.gov connectivity
        """,
    )

    parser.add_argument("output_file", nargs="?", help="Output CSV file path")
    parser.add_argument("--input", help="Input HTML file to parse (legacy mode)")
    parser.add_argument(
        "--user-agent",
        default="ProcessSnapshotBot/1.0 (+mailto:jjoravet@gmail.com)",
        help="User agent string (include contact info)",
    )
    parser.add_argument(
        "--save-html", action="store_true", help="Save downloaded HTML for debugging"
    )
    parser.add_argument(
        "--retries",
        type=int,
        default=3,
        choices=range(1, 11),
        help="Number of retry attempts (1-10)",
    )
    parser.add_argument(
        "--timeout",
        type=int,
        default=30,
        choices=range(5, 301),
        help="Request timeout in seconds (5-300)",
    )
    parser.add_argument(
        "--parse-mode",
        type=ParseMode,
        choices=list(ParseMode),
        default=ParseMode.HYBRID,
        help="HTML parsing mode",
    )
    parser.add_argument(
        "--rate-limit", type=float, default=0.5, help="Rate limit in calls per second"
    )
    parser.add_argument(
        "--test-connection",
        action="store_true",
        help="Test connection to SEC.gov without scraping",
    )
    parser.add_argument(
        "--verbose", "-v", action="store_true", help="Enable verbose logging"
    )
    parser.add_argument(
        "--log-file", help="Log file path (default: edgar_sic_parser.log)"
    )

    args = parser.parse_args()

    # Configure logging
    _configure_logging(args)

    try:
        # Test connection mode
        if args.test_connection:
            _test_connection(args)
            return

        # Validate required arguments
        if not args.output_file:
            parser.print_help()
            sys.exit(1)

        # Legacy mode: parse existing HTML file
        if args.input:
            _parse_legacy_mode(args)
        # New mode: download and parse
        else:
            _download_and_parse_mode(args)

    except KeyboardInterrupt:
        logger.info("Operation cancelled by user")
        print("\n⚠️  Operation cancelled by user")
        sys.exit(130)  # Standard exit code for SIGINT

    except Exception as e:
        logger.error(f"Unexpected error in main: {e}")
        print(f"💥 Unexpected error: {e}")
        sys.exit(1)


# Command line usage
if __name__ == "__main__":
    main()
