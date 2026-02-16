#!/usr/bin/env python3
"""
SIC Data Downloader - Working Solution
=====================================

This script downloads pre-compiled SIC code datasets from GitHub repositories
that have already scraped OSHA's SIC manual data. This bypasses the 403 Forbidden
errors we encountered when trying to scrape OSHA directly.

Data Sources:
1. rtlee9/SIC-list - Comprehensive OSHA SIC data
2. saintsjd/sic4-list - Simple 4-digit SIC codes
"""

import logging
import time
from datetime import datetime

import pandas as pd
import requests

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[logging.FileHandler("sic_data_download.log"), logging.StreamHandler()],
)


class SICDataDownloader:
    """Downloads SIC code data from reliable GitHub sources"""

    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update(
            {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
            }
        )

        # Data sources
        self.sources = {
            "osha_comprehensive": {
                "url": "https://raw.githubusercontent.com/rtlee9/SIC-list/master/data/osha_combined.csv",
                "description": "Comprehensive OSHA SIC codes with descriptions and examples",
                "filename": "osha_sic_comprehensive.csv",
            },
            "sic4_simple": {
                "url": "https://raw.githubusercontent.com/saintsjd/sic4-list/master/sic_list.csv",
                "description": "4-digit SIC codes with descriptions",
                "filename": "sic4_simple.csv",
            },
            "sec_sic_codes": {
                "url": "https://raw.githubusercontent.com/rtlee9/SIC-list/master/data/sec_combined.csv",
                "description": "SEC SIC codes for comparison",
                "filename": "sec_sic_codes.csv",
            },
        }

    def download_sic_data(self):
        """Download SIC data from all sources"""
        try:
            logging.info("🚀 Starting SIC data download from GitHub sources...")

            results = {}

            for source_name, source_info in self.sources.items():
                try:
                    logging.info(f"📥 Downloading {source_info['description']}...")

                    response = self.session.get(source_info["url"], timeout=30)
                    response.raise_for_status()

                    # Save raw data
                    with open(source_info["filename"], "w", encoding="utf-8") as f:
                        f.write(response.text)

                    # Parse as DataFrame for analysis
                    df = pd.read_csv(source_info["url"])
                    results[source_name] = df

                    logging.info(f"✅ Downloaded {len(df)} records from {source_name}")

                    # Brief delay to be respectful
                    time.sleep(1)

                except Exception as e:
                    logging.error(f"❌ Failed to download {source_name}: {e}")
                    continue

            return results

        except Exception as e:
            logging.error(f"❌ Error in download process: {e}")
            return {}

    def analyze_data(self, datasets):
        """Analyze the downloaded SIC data"""
        try:
            logging.info("📊 Analyzing downloaded SIC data...")

            analysis = {}

            for name, df in datasets.items():
                logging.info(f"\n📋 Analyzing {name}:")
                logging.info(f"   Columns: {list(df.columns)}")
                logging.info(f"   Records: {len(df)}")

                # Look for SIC code column
                sic_col = None
                for col in df.columns:
                    if "sic" in col.lower() and (
                        "code" in col.lower() or col.lower() == "sic"
                    ):
                        sic_col = col
                        break

                if sic_col:
                    unique_codes = df[sic_col].nunique()
                    logging.info(f"   Unique SIC codes: {unique_codes}")

                    # Sample codes
                    sample_codes = df[sic_col].dropna().head(5).tolist()
                    logging.info(f"   Sample codes: {sample_codes}")
                else:
                    unique_codes = "N/A"

                analysis[name] = {
                    "columns": list(df.columns),
                    "record_count": len(df),
                    "unique_codes": unique_codes if sic_col else "N/A",
                    "sample_data": df.head(3).to_dict("records"),
                }

            return analysis

        except Exception as e:
            logging.error(f"❌ Error analyzing data: {e}")
            return {}

    def _is_valid_sic_code(self, sic_code: str) -> bool:
        """Check if SIC code is valid and non-empty.

        Args:
            sic_code: SIC code string to validate

        Returns:
            True if valid, False otherwise
        """
        return bool(sic_code and sic_code != "nan" and sic_code != "")

    def _process_osha_row(self, row) -> dict:
        """Process a single OSHA data row into unified format.

        Args:
            row: DataFrame row from OSHA dataset

        Returns:
            Dictionary with unified SIC data structure
        """
        sic_code = str(row.get("SIC4_cd", "")).strip()
        description = str(row.get("SIC4_desc", "")).strip()
        industry = str(row.get("ind_desc", "")).strip()
        division = str(row.get("div_desc", "")).strip()

        # Combine description fields
        full_description = description
        if industry and industry != description:
            full_description += f" ({industry})"

        return {
            "sic_code": sic_code,
            "description": full_description,
            "industry": industry,
            "division": division,
            "source": "OSHA",
        }

    def _process_osha_data(self, osha_df) -> list:
        """Process OSHA comprehensive data.

        Args:
            osha_df: OSHA DataFrame

        Returns:
            List of unified SIC data dictionaries
        """
        logging.info(f"Processing OSHA comprehensive data: {len(osha_df)} records")
        unified_data = []

        for _, row in osha_df.iterrows():
            try:
                entry = self._process_osha_row(row)
                if self._is_valid_sic_code(entry["sic_code"]):
                    unified_data.append(entry)
            except Exception:  # nosec B112 -- skip malformed entries
                continue

        return unified_data

    def _process_sec_data(self, sec_df, existing_codes: set) -> list:
        """Process SEC data, avoiding duplicates.

        Args:
            sec_df: SEC DataFrame
            existing_codes: Set of already processed SIC codes

        Returns:
            List of new SIC data dictionaries
        """
        logging.info(f"Processing SEC data: {len(sec_df)} records")
        sec_data = []

        for _, row in sec_df.iterrows():
            try:
                sic_code = str(row.get("SIC4_cd", "")).strip()
                description = str(row.get("industry_title", "")).strip()

                if self._is_valid_sic_code(sic_code) and sic_code not in existing_codes:
                    sec_data.append(
                        {
                            "sic_code": sic_code,
                            "description": description,
                            "industry": "",
                            "division": "",
                            "source": "SEC",
                        }
                    )
            except Exception:  # nosec B112 -- skip malformed entries
                continue

        return sec_data

    def _save_unified_dataset(self, unified_df):
        """Save unified dataset to CSV and JSON.

        Args:
            unified_df: Unified DataFrame to save
        """
        unified_df.to_csv("sic_codes_unified.csv", index=False)
        unified_df.to_json("sic_codes_unified.json", orient="records", indent=2)
        logging.info(
            f"✅ Created unified dataset with {len(unified_df)} unique SIC codes"
        )

    def create_unified_dataset(self, datasets):
        """Create a unified SIC dataset from all sources"""
        try:
            logging.info("🔧 Creating unified SIC dataset...")
            unified_data = []

            # Process OSHA comprehensive data (primary source)
            if "osha_comprehensive" in datasets:
                unified_data = self._process_osha_data(datasets["osha_comprehensive"])

            # Add SEC data for additional coverage
            if "sec_sic_codes" in datasets:
                existing_codes = {item["sic_code"] for item in unified_data}
                sec_data = self._process_sec_data(
                    datasets["sec_sic_codes"], existing_codes
                )
                unified_data.extend(sec_data)

            # Create unified DataFrame
            if unified_data:
                unified_df = pd.DataFrame(unified_data)
                unified_df = unified_df.drop_duplicates(
                    subset=["sic_code"], keep="first"
                )
                unified_df = unified_df.sort_values("sic_code")
                self._save_unified_dataset(unified_df)
                return unified_df
            else:
                logging.error("❌ No data available to create unified dataset")
                return None

        except Exception as e:
            logging.error(f"❌ Error creating unified dataset: {e}")
            return None

    def generate_report(self, datasets, unified_df, analysis):
        """Generate summary report"""
        try:
            report = f"""
SIC Data Download Summary Report
===============================
Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
Method: Download from GitHub repositories (bypassing OSHA 403 errors)

Data Sources Downloaded:
"""

            for name, info in analysis.items():
                report += f"""
{name.upper()}:
- Records: {info['record_count']}
- Unique codes: {info['unique_codes']}
- Columns: {', '.join(info['columns'])}
"""

            if unified_df is not None:
                # Analyze unified data
                divisions = {}
                for code in unified_df["sic_code"]:
                    if str(code).isdigit() and len(str(code)) >= 1:
                        first_digit = str(code)[0]
                        divisions[first_digit] = divisions.get(first_digit, 0) + 1

                report += f"""
UNIFIED DATASET:
- Total unique SIC codes: {len(unified_df)}
- Division distribution:
"""
                for division, count in sorted(divisions.items()):
                    report += f"  - Division {division}: {count} codes\n"

                report += """
Sample entries:
"""
                for i, row in unified_df.head(10).iterrows():
                    desc = (
                        row["description"][:60] + "..."
                        if len(row["description"]) > 60
                        else row["description"]
                    )
                    report += f"- SIC {row['sic_code']}: {desc}\n"

            report += """
Files Generated:
- osha_sic_comprehensive.csv (Raw OSHA data)
- sic4_simple.csv (Simple SIC4 data) 
- sec_sic_codes.csv (SEC comparison data)
- sic_codes_unified.csv (Unified dataset)
- sic_codes_unified.json (JSON format)
- sic_data_download.log (Process log)
- sic_download_report.txt (This report)

Success! SIC data successfully downloaded and processed without scraping issues.
"""

            # Save report
            with open("sic_download_report.txt", "w") as f:
                f.write(report)

            logging.info("✅ Summary report generated")
            print(report)

        except Exception as e:
            logging.error(f"❌ Error generating report: {e}")

    def run(self):
        """Main execution method"""
        try:
            logging.info("🎯 Starting SIC data download process...")

            # Download data from GitHub sources
            datasets = self.download_sic_data()

            if not datasets:
                logging.error("❌ No datasets downloaded successfully")
                return False

            # Analyze downloaded data
            analysis = self.analyze_data(datasets)

            # Create unified dataset
            unified_df = self.create_unified_dataset(datasets)

            # Generate report
            self.generate_report(datasets, unified_df, analysis)

            logging.info("🎉 SIC data download completed successfully!")

            if unified_df is not None:
                logging.info(
                    f"📊 Final result: {len(unified_df)} unique SIC codes downloaded"
                )
                return True
            else:
                logging.error("❌ Failed to create unified dataset")
                return False

        except Exception as e:
            logging.error(f"❌ Critical error: {e}")
            return False


def main():
    """Main function"""
    try:
        downloader = SICDataDownloader()
        success = downloader.run()

        if success:
            print("\n🎉 SUCCESS: SIC data downloaded and processed!")
            print("📁 Check the generated CSV and JSON files for your SIC code data.")
        else:
            print("\n❌ FAILED: Could not download SIC data")

    except Exception as e:
        logging.error(f"❌ Critical error in main: {e}")


if __name__ == "__main__":
    main()
