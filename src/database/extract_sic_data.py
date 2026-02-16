"""SIC Data Extraction Module

Provides optimized data extraction and querying capabilities for SIC database.
Includes caching, connection management, and comprehensive query methods.
"""

import json
import logging
import sqlite3
import time
from dataclasses import asdict, dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, List, Optional

from .connection_manager import DatabaseManager, get_database_manager

logger = logging.getLogger(__name__)


@dataclass
class SICCode:
    """Data class representing a SIC code record."""

    sic_code: str
    sic_name: str
    group_code: str
    group_name: str
    division_code: str
    division_name: str
    url: Optional[str] = None
    sic_description: Optional[str] = None
    sic_examples: Optional[str] = None
    created_at: Optional[str] = None

    @classmethod
    def from_row(cls, row: sqlite3.Row) -> "SICCode":
        """Create SICCode from database row."""
        return cls(
            sic_code=row["sic_code"],
            sic_name=row["sic_name"],
            group_code=row["group_code"],
            group_name=row["group_name"],
            division_code=row["division_code"],
            division_name=row["division_name"],
            url=row.get("url"),
            sic_description=row.get("sic_description"),
            sic_examples=row.get("sic_examples"),
            created_at=row.get("created_at"),
        )

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return asdict(self)


@dataclass
class Company:
    """Data class representing a company record."""

    id: int
    cik: Optional[str]
    company_name: str
    ticker: Optional[str]
    sic_code: Optional[str]
    exchange: Optional[str]
    created_at: Optional[str] = None
    updated_at: Optional[str] = None

    @classmethod
    def from_row(cls, row: sqlite3.Row) -> "Company":
        """Create Company from database row."""
        return cls(
            id=row["id"],
            cik=row.get("cik"),
            company_name=row["company_name"],
            ticker=row.get("ticker"),
            sic_code=row.get("sic_code"),
            exchange=row.get("exchange"),
            created_at=row.get("created_at"),
            updated_at=row.get("updated_at"),
        )

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return asdict(self)


class SICDataExtractor:
    """High-performance SIC data extraction with caching and optimization."""

    def __init__(
        self,
        db_manager: Optional[DatabaseManager] = None,
        enable_cache: bool = True,
        cache_size: int = 128,
    ):
        self.db_manager = db_manager or get_database_manager()
        self.enable_cache = enable_cache
        if enable_cache:
            # Enable LRU cache for frequently accessed queries
            self._cached_get_sic_by_code = lru_cache(maxsize=cache_size)(
                self._get_sic_by_code_impl
            )
            self._cached_search_sic_by_name = lru_cache(maxsize=cache_size)(
                self._search_sic_by_name_impl
            )

    def get_sic_by_code(self, sic_code: str) -> Optional[SICCode]:
        """Get SIC record by code with caching."""
        if self.enable_cache:
            return self._cached_get_sic_by_code(sic_code)
        return self._get_sic_by_code_impl(sic_code)

    def _get_sic_by_code_impl(self, sic_code: str) -> Optional[SICCode]:
        """Implementation for getting SIC by code."""
        sql = """
            SELECT * FROM sic_codes 
            WHERE sic_code = ?
        """

        result = self.db_manager.execute_with_retry(sql, (sic_code,), fetch_one=True)
        return SICCode.from_row(result) if result else None

    def search_sic_by_name(self, name_pattern: str, limit: int = 10) -> List[SICCode]:
        """Search SIC codes by name pattern with caching."""
        cache_key = f"{name_pattern}_{limit}"
        if self.enable_cache:
            return self._cached_search_sic_by_name(cache_key, name_pattern, limit)
        return self._search_sic_by_name_impl(cache_key, name_pattern, limit)

    def _search_sic_by_name_impl(
        self, cache_key: str, name_pattern: str, limit: int
    ) -> List[SICCode]:
        """Implementation for searching SIC by name."""
        sql = """
            SELECT * FROM sic_codes 
            WHERE sic_name LIKE ? OR sic_description LIKE ?
            ORDER BY sic_code
            LIMIT ?
        """

        pattern = f"%{name_pattern}%"
        results = self.db_manager.execute_with_retry(
            sql, (pattern, pattern, limit), fetch_all=True
        )

        return [SICCode.from_row(row) for row in results]

    def get_sic_codes_by_division(self, division_code: str) -> List[SICCode]:
        """Get all SIC codes in a division."""
        sql = """
            SELECT * FROM sic_codes 
            WHERE division_code = ?
            ORDER BY sic_code
        """

        results = self.db_manager.execute_with_retry(
            sql, (division_code,), fetch_all=True
        )

        return [SICCode.from_row(row) for row in results]

    def get_sic_codes_by_group(self, group_code: str) -> List[SICCode]:
        """Get all SIC codes in a group."""
        sql = """
            SELECT * FROM sic_codes 
            WHERE group_code = ?
            ORDER BY sic_code
        """

        results = self.db_manager.execute_with_retry(sql, (group_code,), fetch_all=True)

        return [SICCode.from_row(row) for row in results]

    def get_division_summary(self) -> List[Dict[str, Any]]:
        """Get summary statistics by division."""
        sql = """
            SELECT 
                division_code,
                division_name,
                COUNT(*) as sic_count,
                COUNT(DISTINCT group_code) as group_count,
                MIN(sic_code) as min_sic,
                MAX(sic_code) as max_sic
            FROM sic_codes
            GROUP BY division_code, division_name
            ORDER BY division_code
        """

        results = self.db_manager.execute_with_retry(sql, fetch_all=True)
        return [dict(row) for row in results]

    def get_group_summary(
        self, division_code: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """Get summary statistics by group."""
        if division_code:
            sql = """
                SELECT 
                    group_code,
                    group_name,
                    division_code,
                    division_name,
                    COUNT(*) as sic_count,
                    MIN(sic_code) as min_sic,
                    MAX(sic_code) as max_sic
                FROM sic_codes
                WHERE division_code = ?
                GROUP BY group_code, group_name, division_code, division_name
                ORDER BY group_code
            """
            params = (division_code,)
        else:
            sql = """
                SELECT 
                    group_code,
                    group_name,
                    division_code,
                    division_name,
                    COUNT(*) as sic_count,
                    MIN(sic_code) as min_sic,
                    MAX(sic_code) as max_sic
                FROM sic_codes
                GROUP BY group_code, group_name, division_code, division_name
                ORDER BY division_code, group_code
            """
            params = None

        results = self.db_manager.execute_with_retry(sql, params, fetch_all=True)
        return [dict(row) for row in results]

    def get_companies_by_sic(self, sic_code: str, limit: int = 100) -> List[Company]:
        """Get companies by SIC code."""
        sql = """
            SELECT * FROM companies 
            WHERE sic_code = ?
            ORDER BY company_name
            LIMIT ?
        """

        results = self.db_manager.execute_with_retry(
            sql, (sic_code, limit), fetch_all=True
        )

        return [Company.from_row(row) for row in results]

    def search_companies(self, name_pattern: str, limit: int = 20) -> List[Company]:
        """Search companies by name pattern."""
        sql = """
            SELECT * FROM companies 
            WHERE company_name LIKE ? OR ticker LIKE ?
            ORDER BY company_name
            LIMIT ?
        """

        pattern = f"%{name_pattern}%"
        results = self.db_manager.execute_with_retry(
            sql, (pattern, pattern, limit), fetch_all=True
        )

        return [Company.from_row(row) for row in results]

    def get_company_with_sic_info(
        self, company_identifier: str
    ) -> Optional[Dict[str, Any]]:
        """Get company with full SIC information by CIK, ticker, or name."""
        sql = """
            SELECT 
                c.*,
                s.sic_name,
                s.group_code,
                s.group_name,
                s.division_code,
                s.division_name,
                s.sic_description
            FROM companies c
            LEFT JOIN sic_codes s ON c.sic_code = s.sic_code
            WHERE c.cik = ? OR c.ticker = ? OR c.company_name LIKE ?
            LIMIT 1
        """

        pattern = f"%{company_identifier}%"
        result = self.db_manager.execute_with_retry(
            sql, (company_identifier, company_identifier, pattern), fetch_one=True
        )

        return dict(result) if result else None

    def get_database_statistics(self) -> Dict[str, Any]:
        """Get comprehensive database statistics."""
        stats = {}

        # Basic counts
        sic_count_sql = "SELECT COUNT(*) as count FROM sic_codes"
        company_count_sql = "SELECT COUNT(*) as count FROM companies"

        sic_count = self.db_manager.execute_with_retry(sic_count_sql, fetch_one=True)[
            "count"
        ]
        company_count = self.db_manager.execute_with_retry(
            company_count_sql, fetch_one=True
        )["count"]

        stats.update({"sic_codes_total": sic_count, "companies_total": company_count})

        # Division and group counts
        division_count_sql = (
            "SELECT COUNT(DISTINCT division_code) as count FROM sic_codes"
        )
        group_count_sql = "SELECT COUNT(DISTINCT group_code) as count FROM sic_codes"

        division_count = self.db_manager.execute_with_retry(
            division_count_sql, fetch_one=True
        )["count"]
        group_count = self.db_manager.execute_with_retry(
            group_count_sql, fetch_one=True
        )["count"]

        stats.update({"divisions_total": division_count, "groups_total": group_count})

        # Companies with SIC codes
        companies_with_sic_sql = (
            "SELECT COUNT(*) as count FROM companies WHERE sic_code IS NOT NULL"
        )
        companies_with_sic = self.db_manager.execute_with_retry(
            companies_with_sic_sql, fetch_one=True
        )["count"]

        stats.update(
            {
                "companies_with_sic": companies_with_sic,
                "companies_without_sic": company_count - companies_with_sic,
            }
        )

        return stats

    def _get_sic_codes_for_export(
        self, division_filter: Optional[str]
    ) -> List[SICCode]:
        """Get SIC codes for export, optionally filtered by division.

        Args:
            division_filter: Optional division code filter

        Returns:
            List of SICCode objects
        """
        if division_filter:
            return self.get_sic_codes_by_division(division_filter)
        else:
            sql = "SELECT * FROM sic_codes ORDER BY sic_code"
            results = self.db_manager.execute_with_retry(sql, fetch_all=True)
            return [SICCode.from_row(row) for row in results]

    def _get_companies_for_division(
        self, sic_codes_in_division: List[str]
    ) -> List[Company]:
        """Get companies for specific SIC codes.

        Args:
            sic_codes_in_division: List of SIC codes to filter by

        Returns:
            List of Company objects
        """
        if not sic_codes_in_division:
            return []

        placeholders = ",".join("?" * len(sic_codes_in_division))
        company_sql = f"SELECT * FROM companies WHERE sic_code IN ({placeholders}) ORDER BY company_name"  # nosec B608 -- placeholders are ? params
        company_results = self.db_manager.execute_with_retry(
            company_sql, sic_codes_in_division, fetch_all=True
        )
        return [Company.from_row(row) for row in company_results]

    def _get_all_companies(self) -> List[Company]:
        """Get all companies.

        Returns:
            List of Company objects
        """
        company_sql = "SELECT * FROM companies ORDER BY company_name"
        company_results = self.db_manager.execute_with_retry(
            company_sql, fetch_all=True
        )
        return [Company.from_row(row) for row in company_results]

    def _export_companies(
        self, division_filter: Optional[str], sic_codes: List[SICCode]
    ) -> List[dict]:
        """Export companies based on filter.

        Args:
            division_filter: Optional division filter
            sic_codes: List of SIC codes for reference

        Returns:
            List of company dictionaries
        """
        if division_filter:
            sic_codes_in_division = [sic.sic_code for sic in sic_codes]
            companies = self._get_companies_for_division(sic_codes_in_division)
        else:
            companies = self._get_all_companies()

        return [company.to_dict() for company in companies]

    def export_to_json(
        self,
        output_file: str,
        include_companies: bool = False,
        division_filter: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Export SIC data to JSON file with optional filtering."""
        output_path = Path(output_file)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        # Get SIC codes
        sic_codes = self._get_sic_codes_for_export(division_filter)

        # Build export data
        export_data = {
            "metadata": {
                "export_timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
                "division_filter": division_filter,
                "include_companies": include_companies,
            },
            "statistics": self.get_database_statistics(),
            "sic_codes": [sic.to_dict() for sic in sic_codes],
            "companies": [] if include_companies else None,
        }

        # Export companies if requested
        if include_companies:
            export_data["companies"] = self._export_companies(
                division_filter, sic_codes
            )

        # Write to file
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(export_data, f, indent=2, ensure_ascii=False)

        export_stats = {
            "output_file": str(output_path),
            "sic_codes_exported": len(export_data["sic_codes"]),
            "companies_exported": (
                len(export_data["companies"]) if include_companies else 0
            ),
            "file_size_bytes": output_path.stat().st_size,
        }

        logger.info(
            f"Exported {export_stats['sic_codes_exported']} SIC codes to {output_file}"
        )
        return export_stats

    def clear_cache(self):
        """Clear the query cache."""
        if self.enable_cache and hasattr(self, "_cached_get_sic_by_code"):
            self._cached_get_sic_by_code.cache_clear()
            self._cached_search_sic_by_name.cache_clear()
            logger.info("Query cache cleared")

    def get_cache_info(self) -> Dict[str, Any]:
        """Get cache statistics."""
        if not self.enable_cache:
            return {"cache_enabled": False}

        info = {
            "cache_enabled": True,
            "get_sic_by_code_cache": self._cached_get_sic_by_code.cache_info()._asdict(),
            "search_sic_by_name_cache": self._cached_search_sic_by_name.cache_info()._asdict(),
        }

        return info


def extract_sic_summary(db_file: str = "data/cache/sic_database.db") -> None:
    """Extract and display SIC database summary (legacy function for backwards compatibility)."""
    logger.info("Extracting SIC database summary...")

    db_manager = get_database_manager(db_file)
    extractor = SICDataExtractor(db_manager)

    # Display division summary
    print("\n=== SIC Division Summary ===")
    division_summary = extractor.get_division_summary()

    for division in division_summary:
        print(f"Division {division['division_code']}: {division['division_name']}")
        print(f"  SIC Codes: {division['sic_count']}")
        print(f"  Groups: {division['group_count']}")
        print(f"  Range: {division['min_sic']}-{division['max_sic']}")
        print()

    # Display database statistics
    print("\n=== Database Statistics ===")
    stats = extractor.get_database_statistics()
    for key, value in stats.items():
        print(f"{key.replace('_', ' ').title()}: {value}")

    # Display performance info
    perf_stats = db_manager.get_performance_stats()
    if perf_stats:
        print("\n=== Performance Statistics ===")
        print(f"Total Queries: {perf_stats.get('total_queries', 0)}")
        print(f"Average Query Time: {perf_stats.get('average_execution_time', 0):.4f}s")
        print(f"Success Rate: {perf_stats.get('success_rate', 0):.1f}%")


if __name__ == "__main__":
    import argparse
    import sys

    parser = argparse.ArgumentParser(
        description="Extract and analyze SIC database data"
    )
    parser.add_argument(
        "--db-file",
        default="data/cache/sic_database.db",
        help="Path to SQLite database file",
    )
    parser.add_argument(
        "--summary", action="store_true", help="Display database summary"
    )
    parser.add_argument(
        "--search-sic", metavar="PATTERN", help="Search SIC codes by name pattern"
    )
    parser.add_argument(
        "--get-sic", metavar="CODE", help="Get specific SIC code details"
    )
    parser.add_argument(
        "--division", metavar="CODE", help="Show SIC codes for specific division"
    )
    parser.add_argument(
        "--export-json", metavar="FILE", help="Export data to JSON file"
    )
    parser.add_argument(
        "--include-companies",
        action="store_true",
        help="Include companies in JSON export",
    )
    parser.add_argument(
        "--cache-info", action="store_true", help="Show cache statistics"
    )

    args = parser.parse_args()

    # Setup logging
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")

    try:
        db_manager = get_database_manager(args.db_file)
        extractor = SICDataExtractor(db_manager)

        if args.summary:
            extract_sic_summary(args.db_file)

        elif args.search_sic:
            results = extractor.search_sic_by_name(args.search_sic, limit=20)
            print(f"\nFound {len(results)} SIC codes matching '{args.search_sic}':")
            for sic in results:
                print(f"{sic.sic_code}: {sic.sic_name}")

        elif args.get_sic:
            sic = extractor.get_sic_by_code(args.get_sic)
            if sic:
                print(f"\nSIC Code: {sic.sic_code}")
                print(f"Name: {sic.sic_name}")
                print(f"Group: {sic.group_code} - {sic.group_name}")
                print(f"Division: {sic.division_code} - {sic.division_name}")
                if sic.sic_description:
                    print(f"Description: {sic.sic_description}")
            else:
                print(f"SIC code '{args.get_sic}' not found")

        elif args.division:
            sic_codes = extractor.get_sic_codes_by_division(args.division)
            print(f"\nFound {len(sic_codes)} SIC codes in division {args.division}:")
            for sic in sic_codes[:10]:  # Show first 10
                print(f"{sic.sic_code}: {sic.sic_name}")
            if len(sic_codes) > 10:
                print(f"... and {len(sic_codes) - 10} more")

        elif args.export_json:
            stats = extractor.export_to_json(
                args.export_json,
                include_companies=args.include_companies,
                division_filter=args.division,
            )
            print(f"\nExported to {stats['output_file']}")
            print(f"SIC codes: {stats['sic_codes_exported']}")
            print(f"Companies: {stats['companies_exported']}")
            print(f"File size: {stats['file_size_bytes']:,} bytes")

        elif args.cache_info:
            cache_info = extractor.get_cache_info()
            print("\nCache Information:")
            print(json.dumps(cache_info, indent=2))

        else:
            # Default: show summary
            extract_sic_summary(args.db_file)

    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
