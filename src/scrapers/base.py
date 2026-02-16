"""
Abstract base classes for data scrapers in the JJO Industry Classification System.

This module provides base classes and interfaces for implementing consistent
scraping functionality across different data sources (SEC, OSHA, etc.).
"""

import csv
import json
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

import requests

from ..core.logger import get_logger, log_execution_time
from ..core.retry import CircuitBreaker, retry

logger = get_logger(__name__)


@dataclass
class ScrapingResult:
    """Container for scraping results with metadata."""

    data: List[Dict[str, Any]]
    source: str
    timestamp: datetime = field(default_factory=datetime.now)
    total_records: int = field(init=False)
    success: bool = True
    error_message: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        """Calculate total records after initialization."""
        self.total_records = len(self.data) if self.data else 0

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        return {
            "data": self.data,
            "source": self.source,
            "timestamp": self.timestamp.isoformat(),
            "total_records": self.total_records,
            "success": self.success,
            "error_message": self.error_message,
            "metadata": self.metadata,
        }

    def save_to_json(self, file_path: Path):
        """Save results to JSON file."""
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(self.to_dict(), f, indent=2, ensure_ascii=False)
        logger.info(f"Scraping results saved to {file_path}")

    def save_to_csv(self, file_path: Path, fieldnames: Optional[List[str]] = None):
        """Save data to CSV file."""
        if not self.data:
            logger.warning("No data to save to CSV")
            return

        if fieldnames is None:
            fieldnames = list(self.data[0].keys()) if self.data else []

        with open(file_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(self.data)

        logger.info(f"Scraping results saved to CSV: {file_path}")


@dataclass
class ScrapingConfig:
    """Configuration for scraping operations."""

    max_retries: int = 3
    retry_delay: float = 1.0
    rate_limit_delay: float = 1.0
    timeout: int = 30
    user_agent: str = "JJO Industry Classification (jjoravet@gmail.com)"
    output_format: str = "json"  # json, csv, or both
    save_raw_data: bool = True
    validate_data: bool = True
    chunk_size: int = 100


class BaseScraper(ABC):
    """
    Abstract base class for all data scrapers.

    This class provides common functionality for scraping operations including:
    - Rate limiting and retry logic
    - Data validation and cleaning
    - Progress tracking and logging
    - Result caching and persistence
    """

    def __init__(
        self, config: Optional[ScrapingConfig] = None, output_dir: Optional[Path] = None
    ):
        """
        Initialize the scraper.

        Args:
            config: Scraping configuration
            output_dir: Directory for saving results
        """
        self.config = config or ScrapingConfig()
        self.output_dir = output_dir or Path("data/raw")
        self.output_dir.mkdir(parents=True, exist_ok=True)

        self.logger = get_logger(self.__class__.__module__)
        self.session_id = datetime.now().strftime("%Y%m%d_%H%M%S")

        # Circuit breaker for external service calls
        self.circuit_breaker = CircuitBreaker(
            failure_threshold=5,
            recovery_timeout=60.0,
            name=f"{self.__class__.__name__}CircuitBreaker",
        )

        # Internal state
        self._progress = 0
        self._total_items = 0
        self._start_time = None

        self.logger.info(f"Initialized {self.__class__.__name__} scraper")

    @property
    @abstractmethod
    def source_name(self) -> str:
        """Name of the data source (e.g., 'SEC', 'OSHA')."""
        pass

    @abstractmethod
    def validate_input(self, *args, **kwargs) -> bool:
        """
        Validate input parameters before scraping.

        Returns:
            True if inputs are valid, False otherwise
        """
        pass

    @abstractmethod
    def extract_data(self, *args, **kwargs) -> List[Dict[str, Any]]:
        """
        Extract data from the source.

        This method should implement the core scraping logic.

        Returns:
            List of extracted data records
        """
        pass

    def clean_data(self, data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Clean and normalize extracted data.

        This method can be overridden to implement source-specific cleaning.

        Args:
            data: Raw extracted data

        Returns:
            Cleaned data
        """
        if not data:
            return data

        cleaned_data = []
        for record in data:
            cleaned_record = {}
            for key, value in record.items():
                # Basic cleaning: strip whitespace, normalize None values
                if isinstance(value, str):
                    value = value.strip()
                    if value.lower() in ("", "n/a", "null", "none"):
                        value = None

                cleaned_record[key] = value

            cleaned_data.append(cleaned_record)

        return cleaned_data

    def validate_data(self, data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Validate extracted data.

        This method can be overridden to implement source-specific validation.

        Args:
            data: Cleaned data

        Returns:
            Validated data (may filter out invalid records)
        """
        if not self.config.validate_data:
            return data

        valid_data = []
        for i, record in enumerate(data):
            if self._is_valid_record(record):
                valid_data.append(record)
            else:
                self.logger.warning(f"Invalid record at index {i}: {record}")

        if len(valid_data) != len(data):
            self.logger.info(
                f"Filtered {len(data) - len(valid_data)} invalid records "
                f"({len(valid_data)} valid records remaining)"
            )

        return valid_data

    def _is_valid_record(self, record: Dict[str, Any]) -> bool:
        """
        Check if a record is valid.

        This method can be overridden for source-specific validation.

        Args:
            record: Data record to validate

        Returns:
            True if record is valid
        """
        # Basic validation: ensure record is not empty
        return bool(record and any(v is not None for v in record.values()))

    @log_execution_time
    def scrape(self, *args, **kwargs) -> ScrapingResult:
        """
        Main scraping method that orchestrates the entire process.

        Returns:
            ScrapingResult containing extracted data and metadata
        """
        self._start_time = time.time()
        self.logger.info(f"Starting {self.source_name} scraping operation")

        try:
            # Validate inputs
            if not self.validate_input(*args, **kwargs):
                raise ValueError("Invalid input parameters")

            # Extract data
            raw_data = self.extract_data(*args, **kwargs)

            # Process data
            cleaned_data = self.clean_data(raw_data)
            validated_data = self.validate_data(cleaned_data)

            # Create result
            result = ScrapingResult(
                data=validated_data,
                source=self.source_name,
                metadata={
                    "session_id": self.session_id,
                    "scraper_class": self.__class__.__name__,
                    "total_raw_records": len(raw_data) if raw_data else 0,
                    "total_cleaned_records": len(cleaned_data) if cleaned_data else 0,
                    "execution_time": time.time() - self._start_time,
                    "config": self.config.__dict__,
                },
            )

            # Save results
            self._save_results(result)

            self.logger.info(
                f"Scraping completed successfully: {result.total_records} records extracted"
            )

            return result

        except Exception as e:
            self.logger.error(f"Scraping failed: {str(e)}")
            return ScrapingResult(
                data=[],
                source=self.source_name,
                success=False,
                error_message=str(e),
                metadata={
                    "session_id": self.session_id,
                    "scraper_class": self.__class__.__name__,
                    "execution_time": (
                        time.time() - self._start_time if self._start_time else 0
                    ),
                },
            )

    def _save_results(self, result: ScrapingResult):
        """Save scraping results based on configuration."""
        timestamp = result.timestamp.strftime("%Y%m%d_%H%M%S")
        base_filename = f"{self.source_name.lower()}_{timestamp}"

        if self.config.output_format in ("json", "both"):
            json_path = self.output_dir / f"{base_filename}.json"
            result.save_to_json(json_path)

        if self.config.output_format in ("csv", "both"):
            csv_path = self.output_dir / f"{base_filename}.csv"
            result.save_to_csv(csv_path)

    def _update_progress(self, current: int, total: int):
        """Update progress tracking."""
        self._progress = current
        self._total_items = total

        if total > 0:
            percentage = (current / total) * 100
            self.logger.debug(f"Progress: {current}/{total} ({percentage:.1f}%)")

    @retry(max_attempts=3, initial_delay=1.0)
    def _make_request(self, *args, **kwargs):
        """
        Make a request with retry logic and circuit breaker.

        This method should be implemented by subclasses for specific request types.
        """
        return self.circuit_breaker.call(self._do_request, *args, **kwargs)

    def _do_request(self, *args, **kwargs):
        """
        Actual request implementation.

        This method should be implemented by subclasses.
        """
        raise NotImplementedError("Subclasses must implement _do_request")

    def _respect_rate_limit(self):
        """Apply rate limiting delay."""
        if self.config.rate_limit_delay > 0:
            time.sleep(self.config.rate_limit_delay)


class WebScraper(BaseScraper):
    """
    Base class for web scrapers using HTTP requests.

    Provides common functionality for web-based scraping operations.
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # Initialize session for connection reuse
        import requests

        self.session = requests.Session()
        self.session.headers.update({"User-Agent": self.config.user_agent})

    def _do_request(self, url: str, **kwargs) -> requests.Response:
        """
        Make HTTP request with proper error handling.

        Args:
            url: URL to request
            **kwargs: Additional request parameters

        Returns:
            Response object
        """

        self.logger.debug(f"Making request to: {url}")

        response = self.session.get(url, timeout=self.config.timeout, **kwargs)
        response.raise_for_status()

        self._respect_rate_limit()
        return response

    def close(self):
        """Close the HTTP session."""
        if hasattr(self, "session"):
            self.session.close()

    def __del__(self):
        """Cleanup on object destruction."""
        self.close()


class BrowserScraper(BaseScraper):
    """
    Base class for browser-based scrapers using Selenium.

    Provides common functionality for JavaScript-heavy sites that require browser automation.
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.driver = None

    def _init_driver(self):
        """Initialize Selenium WebDriver."""
        from selenium import webdriver
        from selenium.webdriver.chrome.options import Options
        from webdriver_manager.chrome import ChromeDriverManager

        options = Options()
        options.add_argument("--headless")  # Run in background
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument(f"--user-agent={self.config.user_agent}")

        self.driver = webdriver.Chrome(ChromeDriverManager().install(), options=options)

        self.driver.set_page_load_timeout(self.config.timeout)

    def _do_request(self, url: str) -> str:
        """
        Load page using Selenium WebDriver.

        Args:
            url: URL to load

        Returns:
            Page source HTML
        """
        if not self.driver:
            self._init_driver()

        self.logger.debug(f"Loading page: {url}")

        self.driver.get(url)

        self._respect_rate_limit()
        return self.driver.page_source

    def close(self):
        """Close the WebDriver."""
        if self.driver:
            self.driver.quit()
            self.driver = None

    def __del__(self):
        """Cleanup on object destruction."""
        self.close()
