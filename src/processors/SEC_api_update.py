import asyncio
import csv
import json
import logging
import os
import sys
import time
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import List, Optional

import aiohttp
import pandas as pd
import requests


@dataclass
class CompanyData:
    """Data class for storing company information"""

    cik: str
    name: str
    ticker: str
    exchange: str
    sic: Optional[str] = None
    state_of_incorporation: Optional[str] = None
    business_country: Optional[str] = None
    error_message: Optional[str] = None


def setup_logging(log_file="sec_update.log"):
    """Setup logging configuration with rotation"""
    log_formatter = logging.Formatter("%(asctime)s - %(levelname)s - %(message)s")

    log_dir = Path("logs")
    log_dir.mkdir(exist_ok=True)
    log_path = log_dir / log_file

    logger = logging.getLogger(__name__)
    logger.setLevel(logging.INFO)
    logger.handlers.clear()

    file_handler = logging.FileHandler(log_path)
    file_handler.setFormatter(log_formatter)
    logger.addHandler(file_handler)

    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(log_formatter)
    logger.addHandler(console_handler)

    return logger


def load_checkpoint(checkpoint_file):
    """Load progress from checkpoint file if it exists"""
    try:
        if os.path.exists(checkpoint_file):
            df = pd.read_csv(checkpoint_file, sep="|", quoting=csv.QUOTE_ALL)
            return df
    except Exception as e:
        logging.warning(f"Failed to load checkpoint: {e}")
    return None


async def get_company_info(session, company: CompanyData, logger, retries=3, delay=1):
    """Get SIC code and validate company information"""
    company_info_url = (
        f"https://data.sec.gov/submissions/CIK{company.cik.zfill(10)}.json"
    )
    headers = {
        "User-Agent": "jjoravet@yahoo.com",
        "Connection": "keep-alive",
        "Host": "data.sec.gov",
        "Accept-Encoding": "gzip, deflate",
    }

    for attempt in range(retries):
        try:
            async with session.get(company_info_url, headers=headers) as response:
                if response.status == 200:
                    data = await response.json()
                    sic_code = data.get("sic")

                    # Extract SIC
                    if sic_code:
                        company.sic = str(sic_code)

                    # Extract state of incorporation
                    company.state_of_incorporation = data.get("stateOfIncorporation")

                    # Extract business address country
                    addresses = data.get("addresses", {})
                    business_addr = addresses.get("business", {})
                    company.business_country = business_addr.get("stateOrCountry")

                    logger.debug(
                        f"Retrieved SIC={sic_code}, State={company.state_of_incorporation}, "
                        f"Country={company.business_country} for {company.name}"
                    )

                    if sic_code:
                        return True
                    else:
                        company.error_message = "No SIC code available"
                        logger.warning(f"No SIC code found for {company.name}")
                        return False

                elif response.status == 429:  # Rate limit hit
                    if attempt < retries - 1:
                        await asyncio.sleep(delay * (attempt + 1))
                        continue
                    company.error_message = "Rate limit exceeded"
                else:
                    company.error_message = f"HTTP Status {response.status}"
                    logger.warning(
                        f"Failed to get data for {company.name} (Status: {response.status})"
                    )
                    return False

        except Exception as e:
            if attempt < retries - 1:
                await asyncio.sleep(delay * (attempt + 1))
                continue
            company.error_message = str(e)
            logger.error(f"Error processing {company.name}: {str(e)}")
            return False

    company.error_message = "Max retries exceeded"
    return False


async def process_batch(session, companies: List[CompanyData], logger):
    """Process a batch of companies concurrently"""
    tasks = []
    for company in companies:
        await asyncio.sleep(0.1)  # Rate limiting
        task = asyncio.create_task(get_company_info(session, company, logger))
        tasks.append((company, task))

    results = []
    for company, task in tasks:
        try:
            success = await task
            results.append((company, success))
        except Exception as e:
            company.error_message = str(e)
            logger.error(f"Task failed for {company.name}: {str(e)}")
            results.append((company, False))

    return results


class SECDataUpdater:
    """Class to manage SEC data updates with strict data completeness requirements"""

    def __init__(self, output_dir="output"):
        self.logger = setup_logging()
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)

        # Define required fields and their validators
        self.required_fields = {
            "CIK": lambda x: bool(x and str(x).strip()),
            "Company Name": lambda x: bool(x and str(x).strip()),
            "Ticker": lambda x: bool(x and str(x).strip()),
            "Exchange": lambda x: bool(x and str(x).strip()),
            "SIC": lambda x: bool(x and str(x).strip() and str(x).strip() != "N/A"),
        }

    def validate_company_data(self, company: CompanyData) -> bool:
        """Validate that all required fields are present and valid"""
        return all(
            [
                bool(company.cik and str(company.cik).strip()),
                bool(company.name and str(company.name).strip()),
                bool(company.ticker and str(company.ticker).strip()),
                bool(company.exchange and str(company.exchange).strip()),
                bool(company.sic and str(company.sic).strip()),
            ]
        )

    async def update_sec_data_async(
        self, companies: List[CompanyData], batch_size=50, checkpoint_interval=100
    ):
        """Fetches latest company information from SEC using async requests."""
        complete_companies = []
        incomplete_companies = []
        total_companies = len(companies)

        # Configure connection pooling
        conn = aiohttp.TCPConnector(limit=50)
        timeout = aiohttp.ClientTimeout(total=30)

        checkpoint_file = self.output_dir / "sec_data_checkpoint.json"

        async with aiohttp.ClientSession(connector=conn, timeout=timeout) as session:
            for start_idx in range(0, total_companies, batch_size):
                batch = companies[start_idx : start_idx + batch_size]
                progress = (start_idx + batch_size) / total_companies * 100

                self.logger.info(
                    f"Processing batch {start_idx//batch_size + 1} "
                    f"({start_idx + 1}-{min(start_idx + batch_size, total_companies)}/"
                    f"{total_companies}, {progress:.1f}%)"
                )

                results = await process_batch(session, batch, self.logger)

                # Separate complete and incomplete data
                for company, success in results:
                    if success and self.validate_company_data(company):
                        complete_companies.append(company)
                    else:
                        incomplete_companies.append(company)

                # Save checkpoint at regular intervals
                if (start_idx + batch_size) % checkpoint_interval == 0:
                    self._save_checkpoint(
                        complete_companies, incomplete_companies, checkpoint_file
                    )

        return complete_companies, incomplete_companies

    def _save_checkpoint(
        self, complete_companies, incomplete_companies, checkpoint_file
    ):
        """Save progress checkpoint"""
        checkpoint_data = {
            "complete": [vars(c) for c in complete_companies],
            "incomplete": [vars(c) for c in incomplete_companies],
            "timestamp": datetime.now().isoformat(),
        }

        with open(checkpoint_file, "w") as f:
            json.dump(checkpoint_data, f, indent=2)
        self.logger.info(f"Saved checkpoint to {checkpoint_file}")

    def save_results(self, complete_companies, incomplete_companies):
        """Save complete and incomplete results to separate files"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

        # Save complete data
        if complete_companies:
            complete_df = pd.DataFrame([vars(c) for c in complete_companies])
            complete_file = self.output_dir / f"sec_data_complete_{timestamp}.csv"
            complete_df.to_csv(
                complete_file, sep="|", index=False, quoting=csv.QUOTE_ALL
            )
            self.logger.info(
                f"Saved {len(complete_companies)} complete records to {complete_file}"
            )

        # Save incomplete data with error messages
        if incomplete_companies:
            incomplete_df = pd.DataFrame(
                [
                    {**vars(c), "error_message": c.error_message}
                    for c in incomplete_companies
                ]
            )
            incomplete_file = self.output_dir / f"sec_data_incomplete_{timestamp}.csv"
            incomplete_df.to_csv(
                incomplete_file, sep="|", index=False, quoting=csv.QUOTE_ALL
            )
            self.logger.info(
                f"Saved {len(incomplete_companies)} incomplete records to {incomplete_file}"
            )

        # Generate summary
        self._save_summary(complete_companies, incomplete_companies, timestamp)

        # Save foreign company list for blacklist generation
        if complete_companies:
            self.save_foreign_company_list(complete_companies, timestamp)

    def _save_summary(self, complete_companies, incomplete_companies, timestamp):
        """Save detailed summary report"""
        total = len(complete_companies) + len(incomplete_companies)
        complete_count = len(complete_companies)
        incomplete_count = len(incomplete_companies)

        summary_file = self.output_dir / f"update_summary_{timestamp}.txt"
        with open(summary_file, "w") as f:
            f.write("SEC Data Update Summary\n")
            f.write("======================\n")
            f.write(
                f"Update completed at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"
            )
            f.write(f"Total companies processed: {total}\n")
            f.write(
                f"Complete records: {complete_count} ({(complete_count/total)*100:.1f}%)\n"
            )
            f.write(
                f"Incomplete records: {incomplete_count} ({(incomplete_count/total)*100:.1f}%)\n\n"
            )

            if incomplete_count > 0:
                f.write("Common error types:\n")
                error_counts = {}
                for company in incomplete_companies:
                    error_counts[company.error_message] = (
                        error_counts.get(company.error_message, 0) + 1
                    )

                for error, count in sorted(
                    error_counts.items(), key=lambda x: x[1], reverse=True
                ):
                    f.write(f"- {error}: {count} occurrences\n")

    def get_foreign_companies(
        self, complete_companies: List[CompanyData]
    ) -> List[CompanyData]:
        """Return companies incorporated outside US states"""
        us_states = {
            "AL",
            "AK",
            "AZ",
            "AR",
            "CA",
            "CO",
            "CT",
            "DE",
            "FL",
            "GA",
            "HI",
            "ID",
            "IL",
            "IN",
            "IA",
            "KS",
            "KY",
            "LA",
            "ME",
            "MD",
            "MA",
            "MI",
            "MN",
            "MS",
            "MO",
            "MT",
            "NE",
            "NV",
            "NH",
            "NJ",
            "NM",
            "NY",
            "NC",
            "ND",
            "OH",
            "OK",
            "OR",
            "PA",
            "RI",
            "SC",
            "SD",
            "TN",
            "TX",
            "UT",
            "VT",
            "VA",
            "WA",
            "WV",
            "WI",
            "WY",
            "DC",
            "PR",
        }

        foreign = []
        for c in complete_companies:
            if c.state_of_incorporation and c.state_of_incorporation not in us_states:
                foreign.append(c)
        return foreign

    def save_foreign_company_list(
        self, complete_companies: List[CompanyData], timestamp: str
    ):
        """Save list of foreign-incorporated companies for blacklist generation"""
        foreign = self.get_foreign_companies(complete_companies)

        if foreign:
            # Save detailed foreign company data
            foreign_df = pd.DataFrame([vars(c) for c in foreign])
            foreign_file = self.output_dir / f"foreign_companies_{timestamp}.csv"
            foreign_df.to_csv(foreign_file, sep="|", index=False, quoting=csv.QUOTE_ALL)
            self.logger.info(
                f"Saved {len(foreign)} foreign companies to {foreign_file}"
            )

            # Save just tickers for easy blacklist use
            ticker_file = self.output_dir / f"foreign_tickers_{timestamp}.txt"
            with open(ticker_file, "w") as f:
                for c in foreign:
                    if c.ticker:
                        f.write(f"{c.ticker}\n")
            self.logger.info(f"Saved foreign ticker list to {ticker_file}")

            # Breakdown by state of incorporation
            state_counts = {}
            for c in foreign:
                state = c.state_of_incorporation or "Unknown"
                state_counts[state] = state_counts.get(state, 0) + 1

            self.logger.info("Foreign company breakdown by state of incorporation:")
            for state, count in sorted(
                state_counts.items(), key=lambda x: x[1], reverse=True
            ):
                self.logger.info(f"  {state}: {count} companies")

        return foreign

    def update_sec_data(self, checkpoint_file=None):
        """Main function to update SEC data with strict completeness requirements"""
        try:
            # Load companies from checkpoint or fetch from SEC
            companies = self._load_or_fetch_companies(checkpoint_file)

            # Process companies
            complete_companies, incomplete_companies = asyncio.run(
                self.update_sec_data_async(companies)
            )

            # Save results
            self.save_results(complete_companies, incomplete_companies)

            # Clean up checkpoint file
            self._cleanup_checkpoint(checkpoint_file)

            return True

        except Exception as e:
            self.logger.error(f"Unexpected error: {str(e)}", exc_info=True)
            return False

    def _load_or_fetch_companies(self, checkpoint_file=None) -> List[CompanyData]:
        """
        Load companies from checkpoint or fetch from SEC API.

        Args:
            checkpoint_file: Path to checkpoint file, if any

        Returns:
            List of CompanyData objects
        """
        # Initialize or load from checkpoint
        if checkpoint_file and os.path.exists(checkpoint_file):
            return self._load_from_checkpoint(checkpoint_file)
        else:
            return self._fetch_from_sec()

    def _load_from_checkpoint(self, checkpoint_file: str) -> List[CompanyData]:
        """
        Load companies from checkpoint file.

        Args:
            checkpoint_file: Path to checkpoint file

        Returns:
            List of CompanyData objects
        """
        with open(checkpoint_file, "r") as f:
            checkpoint_data = json.load(f)
            companies = [CompanyData(**c) for c in checkpoint_data["complete"]]
            incomplete = [CompanyData(**c) for c in checkpoint_data["incomplete"]]
            self.logger.info(
                f"Resumed from checkpoint with {len(companies)} complete and {len(incomplete)} incomplete records"
            )
            return companies

    def _fetch_from_sec(self) -> List[CompanyData]:
        """
        Fetch companies from SEC API.

        Returns:
            List of CompanyData objects
        """
        SEC_COMPANY_TICKERS_URL = (
            "https://www.sec.gov/files/company_tickers_exchange.json"
        )
        headers = {
            "User-Agent": "jjoravet@yahoo.com",
            "Connection": "keep-alive",
            "Host": "www.sec.gov",
            "Accept-Encoding": "gzip, deflate",
        }

        self.logger.info("Fetching company data from SEC")
        self.logger.info("No checkpoint file found, fetching fresh data from SEC API")

        response = requests.get(SEC_COMPANY_TICKERS_URL, headers=headers, timeout=30)
        response.raise_for_status()

        data = response.json()
        companies = [
            CompanyData(
                cik=str(entry[0]),
                name=entry[1],
                ticker=entry[2],
                exchange=entry[3],
            )
            for entry in data.get("data", [])
        ]

        self.logger.info(f"Retrieved {len(companies)} companies from SEC")
        self.logger.info(f"First 3 companies: {[c.name for c in companies[:3]]}")
        self.logger.info(f"Last 3 companies: {[c.name for c in companies[-3:]]}")

        return companies

    def _cleanup_checkpoint(self, checkpoint_file=None) -> None:
        """
        Clean up checkpoint file after successful processing.

        Args:
            checkpoint_file: Path to checkpoint file, if any
        """
        if checkpoint_file and os.path.exists(checkpoint_file):
            os.remove(checkpoint_file)


if __name__ == "__main__":
    start_time = time.time()

    updater = SECDataUpdater()
    checkpoint_file = Path("output/sec_data_checkpoint.json")

    success = updater.update_sec_data(
        checkpoint_file if checkpoint_file.exists() else None
    )

    execution_time = time.time() - start_time
    updater.logger.info(f"Total execution time: {execution_time:.2f} seconds")
