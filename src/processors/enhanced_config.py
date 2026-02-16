"""
Enhanced Market Snapshot Configuration

Configuration classes and data wrapper utilities for the enhanced snapshot processor.

This module provides:
- Analysis configuration parameters
- Snapshot data access wrappers
- Helper utilities for data handling
"""

from dataclasses import dataclass


@dataclass
class AnalysisConfig:
    """Configuration parameters for enhanced analysis"""

    # Volume thresholds
    high_volume_threshold: float = 2.0
    extreme_volume_threshold: float = 5.0
    volume_acceleration_threshold: float = 1.5

    # Volatility thresholds
    high_volatility_threshold: float = 3.0
    extreme_volatility_threshold: float = 8.0

    # Price velocity thresholds
    strong_momentum_threshold: float = 0.01
    extreme_momentum_threshold: float = 0.03

    # Z-score thresholds
    significant_zscore: float = 2.0
    extreme_zscore: float = 3.0

    # Pattern detection sensitivity
    consolidation_range_threshold: float = 0.02
    consolidation_volume_ratio: float = 0.8
    breakout_volume_multiplier: float = 1.5

    # Industry analysis weights
    sector_momentum_weight: float = 0.3
    industry_correlation_weight: float = 0.2
    peer_comparison_weight: float = 0.25


class DictWrapper:
    def __init__(self, data):
        self.data = data or {}

    def __getattr__(self, name):
        mapping = {
            "price": "p",
            "close": "c",
            "high": "h",
            "low": "l",
            "open": "o",
            "volume": "v",
            "trades": "n",
            "vwap": "vw",
            "timestamp": "t",
            "exchange": "x",
            "conditions": "c",
            "size": "s",
            "ask_price": "ap",
            "ask_size": "as",
            "ask_exchange": "ax",
            "bid_price": "bp",
            "bid_size": "bs",
            "bid_exchange": "bx",
        }
        key = mapping.get(name, name)
        value = self.data.get(key)
        if isinstance(value, list) and len(value) == 1:
            return value[0]
        return value


class SnapshotAccessor:
    def __init__(self, data):
        self.data = data or {}

    def __getattr__(self, name):
        mapping = {
            "latest_trade": "latestTrade",
            "latest_quote": "latestQuote",
            "minute_bar": "minuteBar",
            "daily_bar": "dailyBar",
            "prev_daily_bar": "prevDailyBar",
        }
        key = mapping.get(name, name)
        value = self.data.get(key)
        if isinstance(value, dict):
            return DictWrapper(value)
        return value


def wrap_snapshot(snapshot):
    if isinstance(snapshot, dict):
        return SnapshotAccessor(snapshot)
    return snapshot
