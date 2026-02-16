"""
Enhanced Market Snapshot Processor

An advanced stock market analysis tool with sophisticated pattern recognition,
industry-specific analysis, and configurable parameters.

Features:
- Enhanced pattern recognition with confidence scoring
- Industry-specific analysis using SIC classification
- Configurable thresholds and parameters
- Advanced breakout and momentum detection
- Multi-timeframe analysis
- Comprehensive signal generation

Author: Enhanced via Serena
Version: 2.0
"""

import argparse
import asyncio
import json
import logging
import os
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional

import aiohttp
import numpy as np
import pandas as pd
import pandas_market_calendars as mcal
import requests

# Load Alpaca API credentials from the environment variables
API_KEY_ID = os.environ.get("APCA_API_KEY_ID")
SECRET_KEY_ID = os.environ.get("APCA_API_SECRET_KEY")
BASE_URL = "https://data.alpaca.markets"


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


class EnhancedPatternAnalyzer:
    """Advanced pattern recognition with configurable parameters"""

    def __init__(self, config: AnalysisConfig):
        self.config = config

    def detect_consolidation(self, high, low, volume, avg_volume):
        """Enhanced consolidation detection with configurable thresholds"""
        range_percent = (high - low) / low if low > 0 else 0
        volume_ratio = volume / avg_volume if avg_volume > 0 else 1

        is_tight_range = range_percent < self.config.consolidation_range_threshold
        is_low_volume = volume_ratio < self.config.consolidation_volume_ratio

        return is_tight_range and is_low_volume

    def detect_breakout_pattern(self, price, resistance, support, volume, avg_volume):
        """Enhanced breakout detection with momentum confirmation"""
        volume_ratio = volume / avg_volume if avg_volume > 0 else 1
        breakout_volume_met = volume_ratio > self.config.breakout_volume_multiplier

        resistance_breakout = price > resistance * 1.001  # 0.1% buffer
        support_breakdown = price < support * 0.999  # 0.1% buffer

        if resistance_breakout and breakout_volume_met:
            strength = min(3, int(volume_ratio))  # Scale 1-3
            return f"BREAKOUT_UP_L{strength}"
        elif support_breakdown and breakout_volume_met:
            strength = min(3, int(volume_ratio))
            return f"BREAKOUT_DOWN_L{strength}"
        return None

    def _detect_exhaustion_patterns(self, price_position, volume_exhaustion, vol_ratio):
        """Detect exhaustion reversal patterns.

        Args:
            price_position: Price position in daily range
            volume_exhaustion: Volume exhaustion metric
            vol_ratio: Volume ratio

        Returns:
            list: Detected exhaustion patterns
        """
        patterns = []
        if volume_exhaustion < 0.5 and vol_ratio > 2:
            if price_position > 0.95:
                patterns.append("BULLISH_EXHAUSTION")
            elif price_position < 0.05:
                patterns.append("BEARISH_EXHAUSTION")
        return patterns

    def _detect_divergence_patterns(self, vwap_div, vol_ratio):
        """Detect volume divergence patterns.

        Args:
            vwap_div: VWAP divergence
            vol_ratio: Volume ratio

        Returns:
            list: Detected divergence patterns
        """
        patterns = []
        if abs(vwap_div) > 0.02 and vol_ratio < 0.7:
            if vwap_div > 0:
                patterns.append("BULLISH_DIVERGENCE")
            else:
                patterns.append("BEARISH_DIVERGENCE")
        return patterns

    def detect_reversal_patterns(self, snapshot, momentum_data, volume_data):
        """Detect potential reversal patterns"""
        patterns = []

        if not momentum_data or not volume_data:
            return patterns

        price_position = momentum_data.get("price_position", 0.5)
        volume_exhaustion = momentum_data.get("volume_exhaustion", 0)
        vol_ratio = volume_data.get("vol_ratio", 1)
        vwap_div = momentum_data.get("daily_vwap_divergence", 0)

        patterns.extend(
            self._detect_exhaustion_patterns(
                price_position, volume_exhaustion, vol_ratio
            )
        )
        patterns.extend(self._detect_divergence_patterns(vwap_div, vol_ratio))

        return patterns

    def detect_momentum_patterns(self, velocity_data, volume_data, volatility_data):
        """Advanced momentum pattern detection"""
        patterns = []

        if not all([velocity_data, volume_data, volatility_data]):
            return patterns

        minute_vel = velocity_data.get("minute_velocity", 0)
        daily_vel = velocity_data.get("daily_velocity", 0)
        vol_ratio = volume_data.get("vol_ratio", 1)

        # Strong momentum with volume confirmation
        if abs(minute_vel) > self.config.strong_momentum_threshold:
            if vol_ratio > self.config.high_volume_threshold:
                direction = "BULLISH" if minute_vel > 0 else "BEARISH"

                if abs(minute_vel) > self.config.extreme_momentum_threshold:
                    patterns.append(f"EXTREME_{direction}_MOMENTUM")
                else:
                    patterns.append(f"STRONG_{direction}_MOMENTUM")

        # Acceleration patterns
        if abs(daily_vel - minute_vel) > 0.01:  # Acceleration detected
            if minute_vel > daily_vel > 0:
                patterns.append("BULLISH_ACCELERATION")
            elif minute_vel < daily_vel < 0:
                patterns.append("BEARISH_ACCELERATION")

        return patterns


class IndustryAnalyzer:
    """Industry-specific analysis using SIC system"""

    def __init__(self, config: AnalysisConfig):
        self.config = config
        self.sic_mappings = self._load_sic_mappings()

    def _load_sic_mappings(self) -> Dict[str, Dict]:
        """Load SIC code mappings for symbols"""
        # Try to load from existing SIC data files
        sic_file = Path("data/sic_mappings.json")
        if sic_file.exists():
            try:
                with open(sic_file, "r") as f:
                    return json.load(f)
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
        """Get industry group for a symbol"""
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
        """Analyze momentum relative to sector peers"""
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


class EnhancedStockAnalyzer:
    """Enhanced stock analyzer with advanced pattern recognition and industry analysis"""

    def __init__(self, config: AnalysisConfig = None):
        self.config = config or AnalysisConfig()
        self.pattern_analyzer = EnhancedPatternAnalyzer(self.config)
        self.industry_analyzer = IndustryAnalyzer(self.config)

    def calculate_zscore(self, value, values):
        if not values or len(values) == 0:
            return 0
        mean = np.mean(values)
        std = np.std(values)
        if std == 0:
            return 0
        return (value - mean) / std

    def calculate_advanced_volatility(self, snapshot):
        """Enhanced volatility calculation with multiple metrics"""
        try:
            daily_high = float(snapshot.daily_bar.high or 0)
            daily_low = float(snapshot.daily_bar.low or 0)
            daily_open = float(snapshot.daily_bar.open or 0)
            daily_close = float(snapshot.daily_bar.close or 0)
            prev_close = float(snapshot.prev_daily_bar.close or 0)

            # True Range calculation
            true_range = max(
                daily_high - daily_low,
                abs(daily_high - prev_close),
                abs(daily_low - prev_close),
            )

            # Multiple volatility metrics
            atr_volatility = true_range / max(prev_close, 0.01) * 100
            intraday_volatility = (daily_high - daily_low) / max(daily_open, 0.01) * 100
            price_velocity = abs(daily_close - daily_open) / max(
                daily_high - daily_low, 0.01
            )

            # Gap analysis
            gap_percent = abs(daily_open - prev_close) / max(prev_close, 0.01) * 100

            # Volatility classification
            vol_class = "LOW"
            if atr_volatility > self.config.extreme_volatility_threshold:
                vol_class = "EXTREME"
            elif atr_volatility > self.config.high_volatility_threshold:
                vol_class = "HIGH"
            elif atr_volatility > 1.5:
                vol_class = "MODERATE"

            return {
                "volatility": atr_volatility,
                "intraday_volatility": intraday_volatility,
                "price_velocity": price_velocity,
                "gap_percent": gap_percent,
                "volatility_class": vol_class,
            }
        except Exception:
            return {
                "volatility": 0,
                "intraday_volatility": 0,
                "price_velocity": 0,
                "gap_percent": 0,
                "volatility_class": "LOW",
            }

    def _classify_volume(self, vol_ratio):
        """Classify volume level based on ratio.

        Args:
            vol_ratio: Volume ratio vs historical average

        Returns:
            str: Volume classification
        """
        if vol_ratio > self.config.extreme_volume_threshold:
            return "EXTREME"
        elif vol_ratio > self.config.high_volume_threshold:
            return "HIGH"
        elif vol_ratio < 0.5:
            return "LOW"
        return "NORMAL"

    def _prepare_historical_volumes(self, historical_volumes, daily_vol):
        """Prepare and validate historical volume data.

        Args:
            historical_volumes: Raw historical volumes
            daily_vol: Current daily volume

        Returns:
            list: Validated historical volumes
        """
        volumes = [v for v in historical_volumes if v > 0]
        if not volumes:
            volumes = [daily_vol]
        return volumes

    def analyze_volume_pattern(self, snapshot, historical_volumes, historical_trades):
        """Enhanced volume analysis with multiple metrics"""
        try:
            minute_vol = float(snapshot.minute_bar.volume or 0)
            daily_vol = float(snapshot.daily_bar.volume or 0)
            trades = int(snapshot.daily_bar.trades or 0)

            historical_volumes = self._prepare_historical_volumes(
                historical_volumes, daily_vol
            )

            # Enhanced volume metrics
            avg_minute_vol = max(daily_vol / 390, 1)
            vol_acceleration = minute_vol / avg_minute_vol

            # Z-scores and ratios
            trades_zscore = self.calculate_zscore(trades, historical_trades)
            avg_historical_volume = max(np.mean(historical_volumes), 1)

            vol_ratio = daily_vol / avg_historical_volume
            vol_zscore = self.calculate_zscore(daily_vol, historical_volumes)

            # Volume profile analysis
            avg_trade_size = daily_vol / max(trades, 1)
            volume_intensity = vol_ratio * vol_acceleration

            vol_class = self._classify_volume(vol_ratio)

            return {
                "vol_acceleration": vol_acceleration,
                "vol_ratio": vol_ratio,
                "trades": trades,
                "trades_zscore": trades_zscore,
                "volume_zscore": vol_zscore,
                "avg_trade_size": avg_trade_size,
                "volume_intensity": volume_intensity,
                "volume_class": vol_class,
            }
        except Exception:
            return {
                "vol_acceleration": 0,
                "vol_ratio": 0,
                "trades": 0,
                "trades_zscore": 0,
                "volume_zscore": 0,
                "avg_trade_size": 0,
                "volume_intensity": 0,
                "volume_class": "NORMAL",
            }

    def analyze_price_velocity(self, snapshot):
        """Enhanced price velocity analysis"""
        try:
            current_price = float(snapshot.latest_trade.price or 0)
            minute_vwap = float(snapshot.minute_bar.vwap or 0)
            daily_vwap = float(snapshot.daily_bar.vwap or 0)
            prev_vwap = float(snapshot.prev_daily_bar.vwap or 0)

            # Multiple velocity calculations
            minute_velocity = (current_price - minute_vwap) / max(minute_vwap, 0.01)
            daily_velocity = (current_price - daily_vwap) / max(daily_vwap, 0.01)
            multi_day_velocity = (current_price - prev_vwap) / max(prev_vwap, 0.01)

            # Momentum acceleration
            momentum_acceleration = minute_velocity - daily_velocity

            # Velocity classification
            max_velocity = max(abs(minute_velocity), abs(daily_velocity))
            velocity_class = "NEUTRAL"
            if max_velocity > self.config.extreme_momentum_threshold:
                velocity_class = "EXTREME"
            elif max_velocity > self.config.strong_momentum_threshold:
                velocity_class = "STRONG"
            elif max_velocity > 0.005:
                velocity_class = "MODERATE"

            return {
                "minute_velocity": minute_velocity,
                "daily_velocity": daily_velocity,
                "multi_day_velocity": multi_day_velocity,
                "momentum_acceleration": momentum_acceleration,
                "velocity_class": velocity_class,
            }
        except Exception:
            return {
                "minute_velocity": 0,
                "daily_velocity": 0,
                "multi_day_velocity": 0,
                "momentum_acceleration": 0,
                "velocity_class": "NEUTRAL",
            }

    def analyze_breakout_potential(self, snapshot):
        """Enhanced breakout analysis"""
        try:
            price = float(snapshot.latest_trade.price or 0)
            daily_high = float(snapshot.daily_bar.high or 0)
            daily_low = float(snapshot.daily_bar.low or 0)
            prev_high = float(snapshot.prev_daily_bar.high or 0)
            prev_low = float(snapshot.prev_daily_bar.low or 0)

            # Multiple timeframe resistance/support
            resistance = max(daily_high, prev_high)
            support = min(daily_low, prev_low)
            range_size = resistance - support

            # Distance calculations with percentage
            dist_to_resistance = (resistance - price) / max(price, 0.01)
            dist_to_support = (price - support) / max(price, 0.01)

            # Breakout proximity scoring
            resistance_proximity = 1 - min(dist_to_resistance / 0.02, 1)  # Within 2%
            support_proximity = 1 - min(dist_to_support / 0.02, 1)  # Within 2%

            # Trade activity analysis
            minute_trades = int(snapshot.minute_bar.trades or 0)
            daily_trades = int(snapshot.daily_bar.trades or 0)
            trade_acceleration = (
                minute_trades / max(daily_trades / 390, 1) if daily_trades else 0
            )

            return {
                "range_size": range_size,
                "dist_to_resistance": dist_to_resistance,
                "dist_to_support": dist_to_support,
                "resistance_proximity": resistance_proximity,
                "support_proximity": support_proximity,
                "trade_acceleration": trade_acceleration,
            }
        except Exception:
            return {
                "range_size": 0,
                "dist_to_resistance": 0,
                "dist_to_support": 0,
                "resistance_proximity": 0,
                "support_proximity": 0,
                "trade_acceleration": 0,
            }

    def _calculate_price_position(self, price, daily_high, daily_low):
        """Calculate price position within daily range.

        Args:
            price: Current price
            daily_high: Daily high
            daily_low: Daily low

        Returns:
            float: Price position (0 to 1)
        """
        if (daily_high - daily_low) > 0:
            return (price - daily_low) / (daily_high - daily_low)
        return 0.5

    def _calculate_vwap_divergences(self, price, minute_vwap, daily_vwap):
        """Calculate VWAP divergences.

        Args:
            price: Current price
            minute_vwap: Minute VWAP
            daily_vwap: Daily VWAP

        Returns:
            tuple: (minute_vwap_divergence, daily_vwap_divergence)
        """
        minute_div = (price - minute_vwap) / max(minute_vwap, 0.01)
        daily_div = (price - daily_vwap) / max(daily_vwap, 0.01)
        return minute_div, daily_div

    def _calculate_momentum_sustainability(self, volume_exhaustion, price_position):
        """Calculate momentum sustainability score.

        Args:
            volume_exhaustion: Volume exhaustion metric
            price_position: Price position in range

        Returns:
            float: Momentum sustainability score
        """
        sustainability = min(volume_exhaustion, 3.0) / 3.0
        if price_position > 0.9 or price_position < 0.1:
            sustainability *= 0.7
        return sustainability

    def analyze_momentum_exhaustion(self, snapshot):
        """Enhanced momentum exhaustion analysis"""
        try:
            price = float(snapshot.latest_trade.price or 0)
            minute_vwap = float(snapshot.minute_bar.vwap or 0)
            daily_vwap = float(snapshot.daily_bar.vwap or 0)
            daily_high = float(snapshot.daily_bar.high or 0)
            daily_low = float(snapshot.daily_bar.low or 0)

            price_position = self._calculate_price_position(
                price, daily_high, daily_low
            )

            minute_vwap_divergence, daily_vwap_divergence = (
                self._calculate_vwap_divergences(price, minute_vwap, daily_vwap)
            )

            # Volume exhaustion indicators
            minute_vol = float(snapshot.minute_bar.volume or 0)
            daily_vol = float(snapshot.daily_bar.volume or 0)
            expected_minute_vol = daily_vol / 390
            volume_exhaustion = minute_vol / max(expected_minute_vol, 1)

            momentum_sustainability = self._calculate_momentum_sustainability(
                volume_exhaustion, price_position
            )

            return {
                "price_position": price_position,
                "minute_vwap_divergence": minute_vwap_divergence,
                "daily_vwap_divergence": daily_vwap_divergence,
                "volume_exhaustion": volume_exhaustion,
                "momentum_sustainability": momentum_sustainability,
            }
        except Exception:
            return {
                "price_position": 0,
                "minute_vwap_divergence": 0,
                "daily_vwap_divergence": 0,
                "volume_exhaustion": 0,
                "momentum_sustainability": 0,
            }

    def _generate_position_signals(self, momentum_data, signals, signal_strength):
        """Generate position-based signals from momentum data.

        Args:
            momentum_data: Momentum analysis results
            signals: List to append signals to
            signal_strength: Current signal strength

        Returns:
            int: Updated signal strength
        """
        if not momentum_data:
            return signal_strength

        price_pos = momentum_data["price_position"]
        sustainability = momentum_data.get("momentum_sustainability", 0)

        if price_pos > 0.95 and sustainability < 0.3:
            signals.append("EXTREME_HIGH_EXHAUSTION")
            signal_strength -= 3
        elif price_pos < 0.05 and sustainability < 0.3:
            signals.append("EXTREME_LOW_EXHAUSTION")
            signal_strength += 3
        elif price_pos > 0.9:
            signals.append("NEAR_DAY_HIGH")
        elif price_pos < 0.1:
            signals.append("NEAR_DAY_LOW")

        return signal_strength

    def _generate_momentum_confirmed_signals(
        self, velocity_data, volume_data, signals, signal_strength, confidence_score
    ):
        """Generate volume-confirmed momentum signals.

        Args:
            velocity_data: Velocity analysis results
            volume_data: Volume analysis results
            signals: List to append signals to
            signal_strength: Current signal strength
            confidence_score: Current confidence score

        Returns:
            tuple: (updated signal_strength, updated confidence_score)
        """
        if not velocity_data or not volume_data:
            return signal_strength, confidence_score

        minute_vel = velocity_data["minute_velocity"]
        vol_class = volume_data.get("volume_class", "NORMAL")

        if abs(minute_vel) > self.config.strong_momentum_threshold:
            if vol_class in ["HIGH", "EXTREME"]:
                direction = "UPWARD" if minute_vel > 0 else "DOWNWARD"
                strength_multiplier = 3 if vol_class == "EXTREME" else 2
                signals.append(f"STRONG_{direction}_MOMENTUM_CONFIRMED")
                signal_strength += strength_multiplier * (1 if minute_vel > 0 else -1)
                confidence_score += 0.3

        return signal_strength, confidence_score

    def _generate_volatility_signals(
        self,
        volatility_data,
        volume_data,
        velocity_data,
        signals,
        signal_strength,
        confidence_score,
    ):
        """Generate volatility breakout signals.

        Args:
            volatility_data: Volatility analysis results
            volume_data: Volume analysis results
            velocity_data: Velocity analysis results
            signals: List to append signals to
            signal_strength: Current signal strength
            confidence_score: Current confidence score

        Returns:
            tuple: (updated signal_strength, updated confidence_score)
        """
        if not volatility_data or not volume_data:
            return signal_strength, confidence_score

        vol_class = volatility_data.get("volatility_class", "LOW")
        trades_zscore = volume_data.get("trades_zscore", 0)

        if (
            vol_class in ["HIGH", "EXTREME"]
            and abs(trades_zscore) > self.config.significant_zscore
        ):
            signals.append(f"{vol_class}_VOLATILITY_BREAKOUT")
            signal_strength += (
                abs(velocity_data["minute_velocity"] * 3) if velocity_data else 2
            )
            confidence_score += 0.4

        return signal_strength, confidence_score

    def _generate_pattern_signals(
        self, snapshot, volume_data, signals, signal_strength, confidence_score
    ):
        """Generate consolidation and breakout pattern signals.

        Args:
            snapshot: Market snapshot
            volume_data: Volume analysis results
            signals: List to append signals to
            signal_strength: Current signal strength
            confidence_score: Current confidence score

        Returns:
            tuple: (updated signal_strength, updated confidence_score)
        """
        price = float(snapshot.latest_trade.price or 0)
        daily_high = float(snapshot.daily_bar.high or 0)
        daily_low = float(snapshot.daily_bar.low or 0)
        daily_volume = float(snapshot.daily_bar.volume or 0)
        vol_ratio = volume_data.get("vol_ratio", 1)

        # Consolidation detection
        if self.pattern_analyzer.detect_consolidation(
            daily_high, daily_low, daily_volume, daily_volume
        ):
            signals.append("CONSOLIDATION")
            confidence_score += 0.2

        # Enhanced breakout detection
        avg_volume = daily_volume / max(vol_ratio, 0.1)
        pattern = self.pattern_analyzer.detect_breakout_pattern(
            price, daily_high, daily_low, daily_volume, avg_volume
        )
        if pattern:
            signals.append(pattern)
            strength_mod = 3 if "L3" in pattern else 2 if "L2" in pattern else 1
            signal_strength += strength_mod * (1 if "UP" in pattern else -1)
            confidence_score += 0.5

        return signal_strength, confidence_score

    def generate_enhanced_signals(
        self,
        snapshot,
        breakout_data,
        momentum_data,
        volume_data,
        velocity_data,
        volatility_data,
    ):
        """Enhanced signal generation with pattern recognition"""
        signals = []
        signal_strength = 0
        confidence_score = 0

        try:
            # Advanced pattern detection
            reversal_patterns = self.pattern_analyzer.detect_reversal_patterns(
                snapshot, momentum_data, volume_data
            )
            momentum_patterns = self.pattern_analyzer.detect_momentum_patterns(
                velocity_data, volume_data, volatility_data
            )

            signals.extend(reversal_patterns)
            signals.extend(momentum_patterns)

            # Generate various signal types
            signal_strength = self._generate_position_signals(
                momentum_data, signals, signal_strength
            )

            signal_strength, confidence_score = (
                self._generate_momentum_confirmed_signals(
                    velocity_data,
                    volume_data,
                    signals,
                    signal_strength,
                    confidence_score,
                )
            )

            signal_strength, confidence_score = self._generate_volatility_signals(
                volatility_data,
                volume_data,
                velocity_data,
                signals,
                signal_strength,
                confidence_score,
            )

            signal_strength, confidence_score = self._generate_pattern_signals(
                snapshot, volume_data, signals, signal_strength, confidence_score
            )

            # Normalize confidence score
            confidence_score = min(confidence_score, 1.0)

            return signals, signal_strength, confidence_score

        except Exception as e:
            logging.error(f"Error generating signals: {e}")
            return [], 0, 0


# Keep existing async functions unchanged
async def fetch_historical_data(symbols, timeframe="1Day", trading_days=15):
    """Fetch historical data for symbols asynchronously."""
    try:
        config = {
            "APCA_API_KEY_ID": API_KEY_ID,
            "APCA_API_SECRET_KEY": SECRET_KEY_ID,
        }

        base_url = f"{BASE_URL}/v2/stocks/bars"
        headers = {
            "accept": "application/json",
            "APCA-API-KEY-ID": config["APCA_API_KEY_ID"],
            "APCA-API-SECRET-KEY": config["APCA_API_SECRET_KEY"],
        }

        nyse = mcal.get_calendar("NYSE")
        today = pd.Timestamp(datetime.now().date())
        schedule = nyse.valid_days(
            start_date=today - timedelta(days=5000), end_date=today
        )
        end_date = schedule[-1] if today in schedule else schedule[-1]
        start_date = schedule[-trading_days]

        params = {
            "timeframe": timeframe,
            "start": start_date.strftime("%Y-%m-%d"),
            "end": end_date.strftime("%Y-%m-%d"),
            "limit": 10000,
            "adjustment": "split",
            "feed": "sip",
            "sort": "asc",
        }

        chunk_size = max(1, 200 // trading_days)
        symbol_chunks = [
            symbols[i : i + chunk_size] for i in range(0, len(symbols), chunk_size)
        ]

        async with aiohttp.ClientSession() as session:
            tasks = []
            for chunk in symbol_chunks:
                params["symbols"] = ",".join(chunk)
                tasks.append(
                    fetch_symbol_data(session, base_url, params.copy(), headers)
                )

            results = await asyncio.gather(*tasks)

        all_data = {}
        for result in results:
            all_data.update(result)

        return all_data

    except Exception as e:
        print(f"Error fetching historical data: {e}")
        return {}


async def fetch_symbol_data(session, url, params, headers):
    """Fetch historical data for a group of symbols."""
    all_data = {}
    try:
        while True:
            async with session.get(url, headers=headers, params=params) as response:
                if response.status == 200:
                    data = await response.json()
                    for symbol, bars in data.get("bars", {}).items():
                        if symbol not in all_data:
                            all_data[symbol] = []
                        all_data[symbol].extend(bars)

                    next_page_token = data.get("next_page_token")
                    if next_page_token:
                        params["page_token"] = next_page_token
                    else:
                        break
                else:
                    error_text = await response.text()
                    print(f"Error fetching data: {error_text}")
                    break

        return all_data

    except Exception as e:
        print(f"Error in fetch_symbol_data: {e}")
        return {}


def _apply_config_file(config, config_file):
    """Apply configuration from JSON file.

    Args:
        config: AnalysisConfig instance
        config_file: Path to config file
    """
    try:
        with open(config_file, "r") as f:
            config_data = json.load(f)
            for key, value in config_data.items():
                if hasattr(config, key):
                    setattr(config, key, value)
    except Exception as e:
        print(f"Warning: Could not load config file {config_file}: {e}")


def _apply_cli_overrides(config, args):
    """Apply command line configuration overrides.

    Args:
        config: AnalysisConfig instance
        args: Command line arguments
    """
    if hasattr(args, "volume_threshold") and args.volume_threshold:
        config.high_volume_threshold = args.volume_threshold
    if hasattr(args, "volatility_threshold") and args.volatility_threshold:
        config.high_volatility_threshold = args.volatility_threshold


def _load_config(args):
    """Load and apply configuration from file and command line arguments.

    Args:
        args: Command line arguments

    Returns:
        AnalysisConfig: Configured analysis parameters
    """
    config = AnalysisConfig()
    if hasattr(args, "config_file") and args.config_file:
        _apply_config_file(config, args.config_file)
    _apply_cli_overrides(config, args)
    return config


def _load_symbols(symbol_list):
    """Load symbols from file.

    Args:
        symbol_list: Path to symbol list file

    Returns:
        list: List of symbols or None on error
    """
    if not symbol_list:
        print("No symbol list provided.")
        return None

    try:
        with open(symbol_list, "r") as file:
            universe = [
                row.strip().split()[0].upper() for row in file if row.strip() != ""
            ]
        print(f"Read {len(universe)} symbols from {symbol_list}")
        return universe
    except Exception as e:
        print(f"Error reading {symbol_list}: {e}")
        return None


def _fetch_market_snapshots(universe):
    """Fetch market snapshots for symbols.

    Args:
        universe: List of symbols

    Returns:
        dict: Snapshot data or None on error
    """
    print("Fetching market data...")
    try:
        symbols = ",".join(universe)
        url = f"{BASE_URL}/v2/stocks/snapshots?symbols={symbols}&feed=sip"
        headers = {
            "accept": "application/json",
            "APCA-API-KEY-ID": API_KEY_ID,
            "APCA-API-SECRET-KEY": SECRET_KEY_ID,
        }
        response = requests.get(url, headers=headers, timeout=30)
        snapshots = response.json()
        print(f"Retrieved data for {len(snapshots)} symbols")
        return snapshots
    except Exception as e:
        print(f"Error fetching snapshots: {e}")
        return None


def _prepare_historical_data(snapshot, historical_data, symbol):
    """Prepare historical data for analysis.

    Args:
        snapshot: Market snapshot
        historical_data: Historical bars data
        symbol: Symbol being analyzed

    Returns:
        tuple: (historical_volumes, historical_trades)
    """
    symbol_bars = historical_data.get(symbol, [])
    historical_volumes = [bar["v"] for bar in symbol_bars if "v" in bar]
    historical_trades = [bar.get("n", 0) for bar in symbol_bars]

    daily_vol = float(snapshot.daily_bar.volume or 0)
    if len(historical_volumes) < 2:
        historical_volumes.append(daily_vol)
    if len(historical_trades) < 2:
        historical_trades.append(int(snapshot.daily_bar.trades or 0))

    return historical_volumes, historical_trades


def _perform_symbol_analysis(snapshot, analyzer, historical_volumes, historical_trades):
    """Perform comprehensive analysis on a symbol.

    Args:
        snapshot: Market snapshot
        analyzer: EnhancedStockAnalyzer instance
        historical_volumes: Historical volume data
        historical_trades: Historical trade counts

    Returns:
        tuple: (breakout_data, momentum_data, volume_data, velocity_data,
                volatility_data, signals, signal_strength, confidence_score)
    """
    breakout_data = analyzer.analyze_breakout_potential(snapshot)
    momentum_data = analyzer.analyze_momentum_exhaustion(snapshot)
    volume_data = analyzer.analyze_volume_pattern(
        snapshot, historical_volumes, historical_trades
    )
    velocity_data = analyzer.analyze_price_velocity(snapshot)
    volatility_data = analyzer.calculate_advanced_volatility(snapshot)

    signals, signal_strength, confidence_score = analyzer.generate_enhanced_signals(
        snapshot,
        breakout_data,
        momentum_data,
        volume_data,
        velocity_data,
        volatility_data,
    )

    return (
        breakout_data,
        momentum_data,
        volume_data,
        velocity_data,
        volatility_data,
        signals,
        signal_strength,
        confidence_score,
    )


def _create_analysis_result(
    symbol,
    snapshot,
    momentum_data,
    volume_data,
    velocity_data,
    volatility_data,
    signals,
    signal_strength,
    confidence_score,
):
    """Create analysis result dictionary.

    Args:
        symbol: Stock symbol
        snapshot: Market snapshot
        momentum_data: Momentum analysis results
        volume_data: Volume analysis results
        velocity_data: Velocity analysis results
        volatility_data: Volatility analysis results
        signals: Generated signals
        signal_strength: Signal strength score
        confidence_score: Confidence score

    Returns:
        dict: Analysis result
    """
    price = float(snapshot.latest_trade.price or 0)
    prev_close = float(snapshot.prev_daily_bar.close or 0)
    percent_change = ((price - prev_close) / max(prev_close, 0.01)) * 100

    return {
        "symbol": symbol,
        "price": price,
        "percent_change": percent_change,
        "signal_strength": signal_strength,
        "confidence_score": confidence_score,
        "volume_ratio": volume_data.get("vol_ratio", 0),
        "volume_acceleration": volume_data.get("vol_acceleration", 0),
        "volume_class": volume_data.get("volume_class", "NORMAL"),
        "volatility": volatility_data.get("volatility", 0),
        "volatility_class": volatility_data.get("volatility_class", "LOW"),
        "velocity_class": velocity_data.get("velocity_class", "NEUTRAL"),
        "vwap_divergence": momentum_data.get("daily_vwap_divergence", 0),
        "trades": volume_data.get("trades", 0),
        "trades_zscore": volume_data.get("trades_zscore", 0),
        "volume_zscore": volume_data.get("volume_zscore", 0),
        "momentum_sustainability": momentum_data.get("momentum_sustainability", 0),
        "signals": signals,
    }


def _print_filtering_summary(
    filtered_count,
    price_filtered,
    volume_filtered,
    error_count,
    analysis_results,
    min_price,
    min_volume,
):
    """Print filtering summary statistics.

    Args:
        filtered_count: Count of filtered symbols (no data)
        price_filtered: Count filtered by price
        volume_filtered: Count filtered by volume
        error_count: Count of errors
        analysis_results: Analysis results list
        min_price: Minimum price filter
        min_volume: Minimum volume filter
    """
    print("\nFiltering results:")
    print(f"No data: {filtered_count}")
    print(f"Price < ${min_price}: {price_filtered}")
    print(f"Volume < {min_volume:,}: {volume_filtered}")
    print(f"Errors: {error_count}")
    print(f"Passing symbols: {len(analysis_results)}")


def _print_report_header(config):
    """Print analysis report header.

    Args:
        config: AnalysisConfig instance
    """
    print("\n" + "=" * 120)
    print("ENHANCED MARKET ANALYSIS REPORT")
    print(f"Generated at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(
        f"Analysis Configuration: Vol={config.high_volume_threshold}, Volatility={config.high_volatility_threshold}"
    )
    print("=" * 120)
    print(
        "Symbol  Price     %Chg    Conf   V-Cls   Vol-Cls  Vel-Cls  VWAP.Div  Trades  Rel.Str  Signals"
    )
    print("-" * 120)


def _print_analysis_results(analysis_results):
    """Print individual analysis results.

    Args:
        analysis_results: List of analysis result dictionaries
    """
    for result in analysis_results:
        signal_str = ", ".join(result["signals"][:3]) if result["signals"] else ""
        rel_strength = result.get("relative_strength", 0)

        print(
            f"{result['symbol']:<6} {result['price']:8.3f} {result['percent_change']:8.2f} "
            f"{result['confidence_score']:6.2f} {result['volume_class']:<7} {result['volatility_class']:<8} "
            f"{result['velocity_class']:<8} {result['vwap_divergence']:9.2f} "
            f"{int(result['trades']):7d} {rel_strength:8.2f}  {signal_str}"
        )


def _calculate_summary_groups(analysis_results):
    """Calculate summary groups from analysis results.

    Args:
        analysis_results: List of analysis result dictionaries

    Returns:
        tuple: (high_conf_results, extreme_vol_results, strong_signals)
    """
    high_conf_results = [r for r in analysis_results if r["confidence_score"] > 0.5]
    extreme_vol_results = [
        r for r in analysis_results if r["volume_class"] == "EXTREME"
    ]
    strong_signals = [r for r in analysis_results if abs(r["signal_strength"]) > 2]
    return high_conf_results, extreme_vol_results, strong_signals


def _print_top_symbols(high_conf_results):
    """Print top high-confidence symbols.

    Args:
        high_conf_results: List of high confidence results
    """
    if not high_conf_results:
        return

    print("\nTop High-Confidence Symbols:")
    high_conf_sorted = sorted(
        high_conf_results, key=lambda x: x["confidence_score"], reverse=True
    )
    for result in high_conf_sorted[:5]:
        print(
            f"  {result['symbol']}: {result['confidence_score']:.2f} confidence, {', '.join(result['signals'][:2])}"
        )


def _print_summary_statistics(analysis_results):
    """Print summary statistics section.

    Args:
        analysis_results: List of analysis result dictionaries
    """
    if not analysis_results:
        return

    print("\n" + "=" * 60)
    print("SUMMARY STATISTICS")
    print("=" * 60)

    high_conf_results, extreme_vol_results, strong_signals = _calculate_summary_groups(
        analysis_results
    )

    print(f"High Confidence (>0.5): {len(high_conf_results)} symbols")
    print(f"Extreme Volume: {len(extreme_vol_results)} symbols")
    print(f"Strong Signals (|strength| > 2): {len(strong_signals)} symbols")

    _print_top_symbols(high_conf_results)


def _validate_snapshot(snapshot, min_price, min_volume):
    """Validate snapshot meets filtering criteria.

    Args:
        snapshot: Wrapped snapshot data
        min_price: Minimum price filter
        min_volume: Minimum volume filter

    Returns:
        tuple: (is_valid, filter_reason) where filter_reason is:
               None if valid, 'price' or 'volume' if filtered
    """
    if not snapshot or not snapshot.latest_trade:
        return False, "no_data"

    price = float(snapshot.latest_trade.price or 0)
    if price < min_price:
        return False, "price"

    daily_vol = float(snapshot.daily_bar.volume or 0)
    if daily_vol < min_volume:
        return False, "volume"

    return True, None


def _analyze_single_symbol(
    symbol, raw_snapshot, analyzer, historical_data, min_price, min_volume
):
    """Analyze a single symbol.

    Args:
        symbol: Stock symbol
        raw_snapshot: Raw snapshot data
        analyzer: EnhancedStockAnalyzer instance
        historical_data: Historical bars data
        min_price: Minimum price filter
        min_volume: Minimum volume filter

    Returns:
        tuple: (result_dict, filter_reason) where result_dict is None if filtered
    """
    if not raw_snapshot:
        return None, "no_data"

    snapshot = wrap_snapshot(raw_snapshot)
    is_valid, filter_reason = _validate_snapshot(snapshot, min_price, min_volume)
    if not is_valid:
        return None, filter_reason

    historical_volumes, historical_trades = _prepare_historical_data(
        snapshot, historical_data, symbol
    )

    (
        breakout_data,
        momentum_data,
        volume_data,
        velocity_data,
        volatility_data,
        signals,
        signal_strength,
        confidence_score,
    ) = _perform_symbol_analysis(
        snapshot, analyzer, historical_volumes, historical_trades
    )

    result = _create_analysis_result(
        symbol,
        snapshot,
        momentum_data,
        volume_data,
        velocity_data,
        volatility_data,
        signals,
        signal_strength,
        confidence_score,
    )

    return result, None


def _analyze_all_symbols(
    universe, snapshots, analyzer, historical_data, min_price, min_volume
):
    """Analyze all symbols and collect results.

    Args:
        universe: List of symbols
        snapshots: Snapshot data dict
        analyzer: EnhancedStockAnalyzer instance
        historical_data: Historical bars data
        min_price: Minimum price filter
        min_volume: Minimum volume filter

    Returns:
        tuple: (analysis_results, filtered_count, price_filtered,
                volume_filtered, error_count)
    """
    filtered_count = 0
    price_filtered = 0
    volume_filtered = 0
    error_count = 0
    analysis_results = []

    print(f"\nApplying filters (min_price: ${min_price}, min_volume: {min_volume:,})")

    for symbol in universe:
        try:
            raw_snapshot = snapshots.get(symbol)
            result, filter_reason = _analyze_single_symbol(
                symbol, raw_snapshot, analyzer, historical_data, min_price, min_volume
            )

            if result is None:
                if filter_reason == "price":
                    price_filtered += 1
                elif filter_reason == "volume":
                    volume_filtered += 1
                else:
                    filtered_count += 1
            else:
                analysis_results.append(result)

        except Exception:
            error_count += 1
            continue

    return (
        analysis_results,
        filtered_count,
        price_filtered,
        volume_filtered,
        error_count,
    )


def _add_industry_analysis(analysis_results, analyzer):
    """Add industry analysis to results.

    Args:
        analysis_results: List of analysis results
        analyzer: EnhancedStockAnalyzer instance
    """
    for result in analysis_results:
        industry_data = analyzer.industry_analyzer.analyze_sector_momentum(
            analysis_results, result["symbol"]
        )
        result.update(industry_data)


def run(args):
    """Enhanced run function with configurable parameters"""
    config = _load_config(args)

    symbol_list = os.path.expanduser(str(args.list))
    min_price = float(args.min_price) if args.min_price else 0.0
    min_volume = int(args.min_volume) if args.min_volume else 0
    sort_column = args.sort if args.sort else "confidence_score"
    timeframe = args.timeframe
    trading_days = int(args.trading_days)

    print("\nInitializing Enhanced Market Analysis...")
    print(
        f"Configuration: Volume threshold: {config.high_volume_threshold}, Volatility threshold: {config.high_volatility_threshold}"
    )

    universe = _load_symbols(symbol_list)
    if not universe:
        return

    snapshots = _fetch_market_snapshots(universe)
    if not snapshots:
        return

    print("Fetching historical data for enhanced analysis...")
    historical_data = asyncio.run(
        fetch_historical_data(universe, timeframe=timeframe, trading_days=trading_days)
    )

    analyzer = EnhancedStockAnalyzer(config)

    (analysis_results, filtered_count, price_filtered, volume_filtered, error_count) = (
        _analyze_all_symbols(
            universe, snapshots, analyzer, historical_data, min_price, min_volume
        )
    )

    _add_industry_analysis(analysis_results, analyzer)

    _print_filtering_summary(
        filtered_count,
        price_filtered,
        volume_filtered,
        error_count,
        analysis_results,
        min_price,
        min_volume,
    )

    analysis_results.sort(key=lambda x: x.get(sort_column, 0), reverse=False)

    _print_report_header(config)
    _print_analysis_results(analysis_results)
    _print_summary_statistics(analysis_results)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Enhanced stock market analysis tool with configurable parameters"
    )
    parser.add_argument(
        "--list",
        type=str,
        default="~/autotrade/combined.lis",
        help="Symbol list (default: ~/autotrade/combined.lis)",
    )
    parser.add_argument(
        "--min-price",
        type=float,
        default=0.0,
        help="Minimum price filter (default=0.0)",
    )
    parser.add_argument(
        "--min-volume", type=int, default=0, help="Minimum volume filter (default=0)"
    )
    parser.add_argument(
        "--sort",
        type=str,
        default="confidence_score",
        help="Sort column (confidence_score, signal_strength, volume_ratio, etc.)",
    )
    parser.add_argument(
        "--timeframe",
        type=str,
        default="1Day",
        help="Timeframe for historical data (default: 1Day)",
    )
    parser.add_argument(
        "--trading-days",
        type=int,
        default=15,
        help="Number of trading days for baseline computations (default: 15)",
    )
    parser.add_argument(
        "--config-file",
        type=str,
        help="JSON configuration file for analysis parameters",
    )
    parser.add_argument(
        "--volume-threshold", type=float, help="High volume threshold override"
    )
    parser.add_argument(
        "--volatility-threshold", type=float, help="High volatility threshold override"
    )

    arguments = parser.parse_args()
    run(arguments)
