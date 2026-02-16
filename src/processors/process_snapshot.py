"""
SIC-based Stock Market Analysis Processor.

This module provides comprehensive stock data analysis capabilities based on
Standard Industrial Classification (SIC) codes. It processes SEC EDGAR data
to identify and analyze companies within specific industry sectors.

Key Features:
- Processes SEC company data filtered by SIC codes
- Generates market snapshots with fallback mechanisms
- Preserves market ranking order in output files
- Comprehensive error handling and logging
- Input validation and data sanitization

Usage:
    python process_snapshot.py -s 2834 -i data/raw -o pharma_analysis.lis

Author: JJ Oravetz (jjoravet@gmail.com)
Created: November 16, 2024
Updated: January 2025
"""

import argparse
import logging
import subprocess  # nosec B404
import sys
import time
from typing import Dict, List, Optional

import pandas as pd

# Configure logging
logging.basicConfig(
    format="[%(asctime)s] %(message)s", datefmt="%Y-%m-%d %H:%M:%S", level=logging.INFO
)
logger = logging.getLogger(__name__)


class SnapshotProcessor:
    """Class to handle stock data analysis based on SIC numbers."""

    def __init__(self, sic: str, input_dir: str, output_file: str) -> None:
        """
        Initialize the SnapshotProcessor.

        Args:
            sic: SIC number to filter companies by (4-digit string)
            input_dir: Directory containing input data files
            output_file: Path to output file for results

        Raises:
            ValueError: If SIC code format is invalid
            FileNotFoundError: If input directory doesn't exist
        """
        # Handle both direct execution and module import
        try:
            from ..core.logger import get_logger
            from ..core.validation import is_valid_sic_code
        except ImportError:
            # Fallback for direct execution
            import sys
            from pathlib import Path

            # Add project root to path
            project_root = Path(__file__).parent.parent.parent
            sys.path.insert(0, str(project_root))

            from src.core.logger import get_logger
            from src.core.validation import is_valid_sic_code

        self.logger = get_logger(__name__)

        # Validate SIC code
        if not is_valid_sic_code(sic):
            raise ValueError(f"Invalid SIC code format: {sic}")

        self.sic = sic
        self.input_dir = Path(input_dir)
        self.output_file = Path(output_file)
        self.snapshot_script = Path.home() / "autotrade" / "snapshot.py"

        # Validate input directory
        if not self.input_dir.exists():
            raise FileNotFoundError(f"Input directory not found: {input_dir}")

        # Ensure output directory exists
        self.output_file.parent.mkdir(parents=True, exist_ok=True)

        # Required input files
        self.sec_data_file = "sec_data_complete_20241116_101944.csv"
        self.sic_codes_file = "sic_code_list_from_sec.txt"

        # Data containers
        self.sic_metadata: Dict[str, str] = {}  # SIC -> SIC_Name
        self.raw_stock_data: Optional[pd.DataFrame] = None
        self.processed_data: Optional[pd.DataFrame] = None
        self.snapshot_symbols: List[str] = []

        self.logger.info(f"SnapshotProcessor initialized for SIC {sic}")

    def validate_environment(self) -> None:
        """
        Validate that all required files and directories exist.

        Raises:
            FileNotFoundError: If any required file or directory is missing
        """
        if not self.input_dir.is_dir():
            raise FileNotFoundError(f"Input directory not found: {self.input_dir}")

        required_files = [self.sec_data_file, self.sic_codes_file]
        for file in required_files:
            file_path = self.input_dir / file
            if not file_path.is_file():
                raise FileNotFoundError(f"Required input file not found: {file_path}")

        if not self.snapshot_script.is_file():
            self.logger.warning(f"Snapshot script not found: {self.snapshot_script}")
            # Don't raise error, use fallback method

        # Ensure output directory exists
        self.output_file.parent.mkdir(parents=True, exist_ok=True)

        self.logger.debug("Environment validation completed successfully")

    def load_sic_metadata(self) -> None:
        """
        Load SIC code metadata from the reference file.

        Parses the SIC codes file to build a mapping of SIC codes to descriptions.
        Expected format: SIC_Code\tOffice\tIndustry_Title (tab-separated)

        Raises:
            RuntimeError: If there's an error reading or parsing the SIC metadata file
        """
        sic_file = self.input_dir / self.sic_codes_file

        try:
            with open(sic_file, "r", encoding="utf-8") as f:
                for line_num, line in enumerate(f, 1):
                    self._parse_sic_line(line, line_num)

            self.logger.info(f"Loaded {len(self.sic_metadata)} SIC code definitions")

            if not self.sic_metadata:
                raise RuntimeError("No valid SIC codes found in metadata file")

        except Exception as e:
            raise RuntimeError(f"Error loading SIC metadata from {sic_file}: {e}")

    def _parse_sic_line(self, line: str, line_num: int) -> None:
        """
        Parse a single line from the SIC metadata file.

        Args:
            line: The line to parse
            line_num: The line number (for logging)
        """
        line = line.strip()
        if not line:
            return

        # Skip header line
        if line_num == 1 and "SIC Code" in line:
            return

        # Parse tab-separated values: SIC_Code\tOffice\tIndustry_Title
        parts = line.split("\t")

        if len(parts) >= 3:
            sic_code = parts[0].strip()
            industry_title = parts[2].strip()

            if self._is_valid_sic_entry(sic_code, industry_title):
                # Use industry title as the description
                self.sic_metadata[sic_code.zfill(4)] = industry_title
            else:
                self.logger.debug(f"Skipping invalid line {line_num}: {line}")
        else:
            self.logger.debug(f"Skipping malformed line {line_num}: {line}")

    def _is_valid_sic_entry(self, sic_code: str, industry_title: str) -> bool:
        """
        Validate SIC code entry format.

        Args:
            sic_code: The SIC code to validate
            industry_title: The industry title to validate

        Returns:
            True if the entry is valid, False otherwise
        """
        return sic_code.isdigit() and len(sic_code) >= 3 and industry_title

    def generate_snapshot(self) -> None:
        """
        Generate and process the initial market snapshot.

        Executes the snapshot script to get market data and extracts the top 500
        symbols sorted by volume or market activity. Falls back to a default
        symbol list if the snapshot script is not available.

        Raises:
            RuntimeError: If snapshot generation fails and no fallback is available
        """
        try:
            if self.snapshot_script.is_file():
                self._generate_snapshot_from_script()
            else:
                # Fallback: use a predefined list of common symbols
                self.logger.warning(
                    "Snapshot script not available, using fallback symbol list"
                )
                self._use_fallback_symbols()

        except subprocess.TimeoutExpired:
            self.logger.error("Snapshot generation timed out, using fallback")
            self._use_fallback_symbols()
        except subprocess.CalledProcessError as e:
            self.logger.error(
                f"Snapshot script failed with return code {e.returncode}: {e.stderr}"
            )
            self._use_fallback_symbols()
        except Exception as e:
            self.logger.error(f"Unexpected error during snapshot generation: {e}")
            self._use_fallback_symbols()

    def _generate_snapshot_from_script(self) -> None:
        """
        Execute snapshot script and process its output.

        Raises:
            subprocess.CalledProcessError: If the snapshot script fails
            subprocess.TimeoutExpired: If the snapshot script times out
            RuntimeError: If the script returns no data
        """
        self.logger.info("Generating market snapshot using external script...")
        result = subprocess.run(  # nosec B603 -- controlled input
            [sys.executable, str(self.snapshot_script)],
            capture_output=True,
            text=True,
            check=True,
            timeout=300,  # 5 minute timeout
        )

        # Process the output to get top 500 symbols
        lines = result.stdout.strip().splitlines()
        if not lines:
            raise RuntimeError("Snapshot script returned no data")

        self.snapshot_symbols = self._extract_top_symbols(lines)
        self.logger.info(
            f"Generated snapshot with {len(self.snapshot_symbols)} symbols"
        )

    def _extract_top_symbols(self, lines: List[str]) -> List[str]:
        """
        Extract and sort top 500 symbols from snapshot output.

        Args:
            lines: Lines of output from the snapshot script

        Returns:
            List of top 500 symbols sorted by volume/activity
        """
        # Sort by third column (volume/activity) and take top 500
        sorted_lines = sorted(
            [line for line in lines if line.strip()],
            key=lambda x: self._get_volume_value(x),
            reverse=True,
        )

        return [
            line.split()[0]
            for line in sorted_lines[:500]
            if self._is_valid_symbol_line(line)
        ]

    def _get_volume_value(self, line: str) -> float:
        """
        Extract volume value from a line for sorting.

        Args:
            line: The line to extract volume from

        Returns:
            The volume value as float, or 0 if not available
        """
        parts = line.split()
        if len(parts) > 2 and parts[2].replace(".", "").isdigit():
            return float(parts[2])
        return 0

    def _is_valid_symbol_line(self, line: str) -> bool:
        """
        Check if a line contains a valid symbol.

        Args:
            line: The line to check

        Returns:
            True if the line contains a valid symbol, False otherwise
        """
        parts = line.split()
        return parts and parts[0] != "-" and parts[0].isalpha()

    def _use_fallback_symbols(self) -> None:
        """Use a predefined list of symbols as fallback when snapshot generation fails."""
        # Load symbols from SEC data as more comprehensive fallback
        try:
            if self.raw_stock_data is not None:
                # Use most common symbols from SEC data, grouped by volume/frequency
                symbol_counts = self.raw_stock_data["symbol"].value_counts()
                self.snapshot_symbols = symbol_counts.head(500).index.tolist()
                self.logger.info(
                    f"Using SEC data fallback with {len(self.snapshot_symbols)} symbols"
                )
                return
        except Exception as e:
            self.logger.debug(f"Could not use SEC data for fallback: {e}")

        # Final fallback: common large-cap stocks across various sectors
        fallback_symbols = [
            "AAPL",
            "MSFT",
            "GOOGL",
            "AMZN",
            "TSLA",
            "META",
            "NVDA",
            "BRK.B",
            "UNH",
            "JNJ",
            "JPM",
            "V",
            "PG",
            "HD",
            "MA",
            "DIS",
            "PYPL",
            "BAC",
            "NFLX",
            "ADBE",
            "CRM",
            "CMCSA",
            "XOM",
            "TMO",
            "ABT",
            "CVX",
            "COST",
            "PFE",
            "WMT",
            "AVGO",
            "NKE",
            "ORCL",
            "ACN",
            "DHR",
            "VZ",
            "MCD",
            "LLY",
            "BMY",
            "QCOM",
            "WFC",
            "UPS",
            "NEE",
            "PM",
            "IBM",
            "AMD",
            "HON",
            "LOW",
            "SBUX",
            "T",
            "GS",
            "CAT",
        ]

        self.snapshot_symbols = fallback_symbols
        self.logger.info(
            f"Using predefined fallback symbol list with {len(self.snapshot_symbols)} symbols"
        )

    def load_stock_data(self) -> None:
        """
        Load and process SEC stock data from the input file.

        Reads the SEC company data, filters it by snapshot symbols, and creates
        aggregated statistics by SIC code. The data is cleaned and validated
        before processing.

        Raises:
            RuntimeError: If there's an error reading or processing the stock data
        """
        sec_data_path = self.input_dir / self.sec_data_file

        try:
            self.logger.info(f"Loading stock data from {sec_data_path}")

            # Read the raw data with error handling
            self.raw_stock_data = pd.read_csv(
                sec_data_path,
                delimiter="|",
                usecols=[2, 4],  # Symbol (column 3) and SIC (column 5) - 0-indexed
                names=["symbol", "sic"],
                dtype={"symbol": str, "sic": str},
                quoting=3,  # QUOTE_NONE
                on_bad_lines="skip",  # Skip malformed lines
                encoding="utf-8",
                low_memory=False,
            )

            if self.raw_stock_data.empty:
                raise RuntimeError("No data loaded from SEC file")

            self.logger.debug(
                f"Loaded {len(self.raw_stock_data)} records from SEC data"
            )

            # Clean the data - remove quotes and whitespace
            self.raw_stock_data["symbol"] = (
                self.raw_stock_data["symbol"]
                .astype(str)
                .str.strip('"')
                .str.strip()
                .str.upper()
            )

            self.raw_stock_data["sic"] = (
                self.raw_stock_data["sic"]
                .astype(str)
                .str.strip('"')
                .str.strip()
                .str.zfill(4)  # Pad with zeros to ensure 4 digits
            )

            # Remove invalid entries
            initial_count = len(self.raw_stock_data)
            self.raw_stock_data = self.raw_stock_data[
                (self.raw_stock_data["symbol"].str.len() > 0)
                & (self.raw_stock_data["sic"].str.len() == 4)
                & (self.raw_stock_data["sic"].str.isdigit())
            ]

            if len(self.raw_stock_data) < initial_count:
                removed_count = initial_count - len(self.raw_stock_data)
                self.logger.debug(f"Removed {removed_count} invalid records")

            # Filter to symbols in snapshot
            if not self.snapshot_symbols:
                self.logger.warning("No snapshot symbols available, using all symbols")
                filtered_data = self.raw_stock_data
            else:
                filtered_data = self.raw_stock_data[
                    self.raw_stock_data["symbol"].isin(self.snapshot_symbols)
                ]

                if filtered_data.empty:
                    self.logger.warning(
                        "No symbols from snapshot found in SEC data, using all symbols"
                    )
                    filtered_data = self.raw_stock_data  # Use all data as fallback

            # Create SIC count statistics
            sic_counts = filtered_data["sic"].value_counts().reset_index()
            sic_counts.columns = ["sic", "count"]

            # Add SIC metadata (descriptions)
            sic_counts["sic_name"] = sic_counts["sic"].map(self.sic_metadata)

            # Filter out SIC codes without metadata and sort by count
            self.processed_data = (
                sic_counts[sic_counts["sic_name"].notna()]
                .sort_values(["count", "sic"], ascending=[True, True])
                .reset_index(drop=True)
            )

            self.logger.info(
                f"Processed data: {len(self.processed_data)} SIC codes "
                f"from {len(filtered_data)} company records"
            )

        except pd.errors.EmptyDataError:
            raise RuntimeError(f"SEC data file is empty: {sec_data_path}")
        except pd.errors.ParserError as e:
            raise RuntimeError(f"Error parsing SEC data file: {e}")
        except Exception as e:
            raise RuntimeError(f"Error processing stock data from {sec_data_path}: {e}")

    def save_output(self) -> None:
        """
        Save the processed data to output files, preserving snapshot order.

        Creates two outputs:
        1. A .lis file containing symbols for the specified SIC code (ordered by snapshot ranking)
        2. Console output showing SIC code statistics and descriptions

        Raises:
            RuntimeError: If there's an error saving the output files
        """
        try:
            if self.raw_stock_data is None:
                raise RuntimeError("No stock data available to save")

            # Get symbols for the specified SIC code
            ordered_sic_symbols = self._get_ordered_sic_symbols()

            # Save symbols to file
            self._save_symbols_to_file(ordered_sic_symbols)

            # Display console output
            self._display_sic_analysis()

        except Exception as e:
            raise RuntimeError(f"Error saving output to {self.output_file}: {e}")

    def _get_ordered_sic_symbols(self) -> List[str]:
        """
        Get symbols for the specified SIC code, preserving snapshot order.

        Returns:
            List of symbols ordered by snapshot ranking or all symbols if no snapshot
        """
        # Filter symbols for the specified SIC code
        sic_mask = self.raw_stock_data["sic"] == self.sic
        sic_company_symbols = list(self.raw_stock_data.loc[sic_mask, "symbol"].values)

        # If we have snapshot symbols, try to preserve their order
        if self._has_snapshot_overlap(sic_company_symbols):
            # Preserve the order from snapshot_symbols
            return [
                symbol
                for symbol in self.snapshot_symbols
                if symbol in sic_company_symbols
            ]
        else:
            # Use all symbols for this SIC code (fallback when snapshot fails)
            self.logger.info(
                f"Using all {len(sic_company_symbols)} symbols for SIC {self.sic} (snapshot failed)"
            )
            return sic_company_symbols

    def _has_snapshot_overlap(self, sic_company_symbols: List[str]) -> bool:
        """
        Check if there's any overlap between snapshot symbols and SIC symbols.

        Args:
            sic_company_symbols: List of symbols for the specified SIC code

        Returns:
            True if there's overlap, False otherwise
        """
        return self.snapshot_symbols and any(
            symbol in sic_company_symbols for symbol in self.snapshot_symbols
        )

    def _save_symbols_to_file(self, symbols: List[str]) -> None:
        """
        Save symbols to the output file.

        Args:
            symbols: List of symbols to save
        """
        self.output_file.parent.mkdir(parents=True, exist_ok=True)

        with open(self.output_file, "w", encoding="utf-8") as f:
            for symbol in symbols:
                f.write(f"{symbol}\n")

        self.logger.info(
            f"Saved {len(symbols)} symbols for SIC {self.sic} to {self.output_file}"
        )

    def _display_sic_analysis(self) -> None:
        """Display detailed SIC analysis to console."""
        if self.processed_data is None or self.processed_data.empty:
            self.logger.warning("No processed data available for console output")
            return

        print("\nSIC Code Analysis Results:")
        print(f"{'Count':<8} {'SIC':<6} {'Description'}")
        print("-" * 80)

        for _, row in self.processed_data.iterrows():
            print(f"{row['count']:<8} {row['sic']:<6} {row['sic_name']}")

        # Highlight the requested SIC if found
        self._highlight_target_sic()

    def _highlight_target_sic(self) -> None:
        """Highlight the target SIC code in console output."""
        target_sic_row = self.processed_data[self.processed_data["sic"] == self.sic]

        if not target_sic_row.empty:
            row = target_sic_row.iloc[0]
            print(
                f"\nTarget SIC {self.sic}: {row['count']} companies - {row['sic_name']}"
            )
        else:
            print(f"\nWarning: SIC code {self.sic} not found in processed data")

    def process(self) -> None:
        """
        Main processing method that orchestrates the entire analysis workflow.

        Executes the complete pipeline:
        1. Validates environment and required files
        2. Loads SIC metadata definitions
        3. Generates market snapshot or uses fallback symbols
        4. Loads and processes SEC stock data
        5. Saves results to output file and displays analysis

        Raises:
            SystemExit: If any critical error occurs during processing
        """
        start_time = time.time()

        try:
            self.logger.info(f"Starting SIC {self.sic} analysis pipeline")

            # Execute processing steps
            self.validate_environment()
            self.load_sic_metadata()
            self.load_stock_data()  # Load data first so it's available for fallback
            self.generate_snapshot()
            self.save_output()

            # Calculate and log execution time
            execution_time = time.time() - start_time
            self.logger.info(
                f"Analysis completed successfully in {execution_time:.2f} seconds. "
                f"Output saved to: {self.output_file}"
            )

        except (FileNotFoundError, RuntimeError, ValueError) as e:
            self.logger.error(f"Processing failed: {e}")
            sys.exit(1)
        except KeyboardInterrupt:
            self.logger.warning("Processing interrupted by user")
            sys.exit(130)  # Standard exit code for SIGINT
        except Exception as e:
            self.logger.error(f"Unexpected error during processing: {e}", exc_info=True)
            sys.exit(1)


def parse_args() -> argparse.Namespace:
    """
    Parse and validate command line arguments.

    Returns:
        argparse.Namespace: Parsed arguments with validated values

    Raises:
        SystemExit: If invalid arguments are provided
    """
    # Handle both direct execution and module import
    try:
        from ..core.validation import is_valid_sic_code
    except ImportError:
        # Fallback for direct execution
        import sys
        from pathlib import Path

        # Add project root to path
        project_root = Path(__file__).parent.parent.parent
        if str(project_root) not in sys.path:
            sys.path.insert(0, str(project_root))

        from src.core.validation import is_valid_sic_code

    parser = argparse.ArgumentParser(
        description="Process stock data based on SIC (Standard Industrial Classification) numbers.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s -s 2834                           # Analyze pharmaceutical industry
  %(prog)s -s 7372 -i data/raw              # Analyze software industry
  %(prog)s -s 3571 -o tech_analysis.lis     # Save tech analysis to custom file
        """.strip(),
    )

    parser.add_argument(
        "-s",
        "--sic",
        default="2834",
        help="SIC number to filter companies by (4-digit code, default: 2834 - Pharmaceutical Preparations)",
    )

    parser.add_argument(
        "-i",
        "--input-dir",
        default="data/raw",
        help="Input directory containing SEC data files (default: data/raw)",
    )

    parser.add_argument(
        "-o",
        "--output",
        help="Output file path (default: data/processed/sic_<NUMBER>.lis)",
    )

    parser.add_argument(
        "-v", "--verbose", action="store_true", help="Enable verbose logging output"
    )

    parser.add_argument("--version", action="version", version="%(prog)s 1.0.0")

    args = parser.parse_args()

    # Validate SIC code
    if not is_valid_sic_code(args.sic):
        parser.error(
            f"Invalid SIC code: {args.sic}. Must be a 4-digit number between 1000-9999."
        )

    # Set default output file if not provided
    if not args.output:
        output_dir = Path("data/processed")
        args.output = str(output_dir / f"sic_{args.sic}.lis")

    # Validate input directory
    input_path = Path(args.input_dir)
    if not input_path.exists():
        parser.error(f"Input directory does not exist: {args.input_dir}")

    # Set logging level based on verbose flag
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)

    return args


def main() -> None:
    """
    Main entry point for the SIC-based stock analysis application.

    Parses command line arguments, initializes the SnapshotProcessor,
    and executes the complete analysis pipeline.
    """
    try:
        args = parse_args()

        # Create and run processor
        processor = SnapshotProcessor(
            sic=args.sic, input_dir=args.input_dir, output_file=args.output
        )

        processor.process()

    except KeyboardInterrupt:
        print("\nOperation cancelled by user.")
        sys.exit(130)
    except Exception as e:
        print(f"Fatal error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
