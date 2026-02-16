"""Industry Analysis Module.

SIC-based industry classification and sector momentum analysis.

This module provides:
- Industry grouping and classification
- Sector momentum analysis
- Peer comparison metrics
"""

import json
import logging
from pathlib import Path
from typing import Any, Dict, List, Optional

import numpy as np

from .enhanced_config import AnalysisConfig  # noqa: TC001


class IndustryAnalyzer:
    """Industry-specific analysis using SIC system."""

    def __init__(self, config: AnalysisConfig):
        """Initialize industry analyzer with SIC mappings."""
        self.config = config
        self.sic_mappings = self._load_sic_mappings()

    def _load_sic_mappings(self) -> Dict[str, Any]:
        """Load SIC code mappings for symbols."""
        # Try to load from existing SIC data files
        sic_file = Path("data/sic_mappings.json")
        if sic_file.exists():
            try:
                with open(sic_file, "r") as f:
                    result: Dict[str, Any] = json.load(f)
                return result
            except Exception as e:
                logging.warning(f"Could not load SIC mappings: {e}")

        # Default industry groupings if SIC data not available
        return {
            "tech": ["AAPL", "MSFT", "GOOGL", "META", "NVDA"],
            "finance": ["JPM", "BAC", "WFC", "GS", "MS"],
            "healthcare": ["JNJ", "UNH", "PFE", "ABBV", "TMO"],
            "energy": ["XOM", "CVX", "COP", "EOG", "PXD"],
            "retail": ["AMZN", "WMT", "HD", "TGT", "COST"],
        }

    def get_industry_group(self, symbol: str) -> Optional[str]:
        """Get industry group for a symbol."""
        for industry, symbols in self.sic_mappings.items():
            if symbol in symbols:
                return industry
        return None

    def _get_peer_results(self, results: List[Dict], industry: str) -> List[Dict]:
        """Get results for peers in same industry.

        Args:
            results: All analysis results
            industry: Industry group

        Returns:
            list: Peer results in same industry
        """
        return [r for r in results if self.get_industry_group(r["symbol"]) == industry]

    def _calculate_sector_averages(self, peer_results: List[Dict]) -> tuple:
        """Calculate sector average metrics.

        Args:
            peer_results: Results for peer companies

        Returns:
            tuple: (sector_avg_change, sector_avg_volume)
        """
        sector_changes = [r["percent_change"] for r in peer_results]
        sector_volumes = [r["volume_ratio"] for r in peer_results]
        return np.mean(sector_changes), np.mean(sector_volumes)

    def _calculate_sector_momentum_score(self, sector_changes: List[float]) -> float:
        """Calculate sector momentum score.

        Args:
            sector_changes: List of percent changes for sector

        Returns:
            float: Sector momentum score (-1 to 1)
        """
        return (len([c for c in sector_changes if c > 0]) / len(sector_changes)) * 2 - 1

    def analyze_sector_momentum(self, results: List[Dict], symbol: str) -> Dict:
        """Analyze momentum relative to sector peers."""
        industry = self.get_industry_group(symbol)
        if not industry:
            return {
                "sector_momentum": 0,
                "relative_strength": 0,
                "sector_avg_change": 0,
            }

        peer_results = self._get_peer_results(results, industry)
        if len(peer_results) < 2:
            return {
                "sector_momentum": 0,
                "relative_strength": 0,
                "sector_avg_change": 0,
            }

        sector_avg_change, sector_avg_volume = self._calculate_sector_averages(
            peer_results
        )

        current_result = next((r for r in peer_results if r["symbol"] == symbol), None)
        if not current_result:
            return {
                "sector_momentum": 0,
                "relative_strength": 0,
                "sector_avg_change": sector_avg_change,
            }

        relative_strength = current_result["percent_change"] - sector_avg_change
        volume_relative = current_result["volume_ratio"] / max(sector_avg_volume, 0.1)

        sector_changes = [r["percent_change"] for r in peer_results]
        sector_momentum = self._calculate_sector_momentum_score(sector_changes)

        return {
            "sector_momentum": sector_momentum,
            "relative_strength": relative_strength,
            "sector_avg_change": sector_avg_change,
            "volume_relative": volume_relative,
            "peer_count": len(peer_results),
        }
