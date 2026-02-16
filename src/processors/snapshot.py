"""Advanced stock market analysis tool using Alpaca API.

This module provides comprehensive market analysis including volatility analysis,
volume pattern detection, price velocity tracking, and momentum exhaustion indicators.
"""

import argparse
import asyncio
import os
from datetime import datetime, timedelta

import aiohttp
import numpy as np
import pandas as pd
import pandas_market_calendars as mcal
import requests

# Load Alpaca API credentials from the environment variables
API_KEY_ID = os.environ.get("APCA_API_KEY_ID")
SECRET_KEY_ID = os.environ.get("APCA_API_SECRET_KEY")
BASE_URL = "https://data.alpaca.markets"


class DictWrapper:
    """Wrapper for dictionary data with attribute-style access."""

    def __init__(self, data):
        """Initialize with data dictionary."""
        self.data = data or {}

    def __getattr__(self, name):
        """Map attribute names to dictionary keys."""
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
    """Accessor for snapshot data with attribute-style access."""

    def __init__(self, data):
        """Initialize with snapshot data dictionary."""
        self.data = data or {}

    def __getattr__(self, name):
        """Map attribute names to snapshot keys."""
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
    """Wrap snapshot data in accessor object."""
    if isinstance(snapshot, dict):
        return SnapshotAccessor(snapshot)
    return snapshot


class PatternAnalyzer:
    """Analyzer for detecting chart patterns."""

    def __init__(self):
        """Initialize pattern analyzer."""
        pass

    def detect_consolidation(self, high, low, volume, avg_volume):
        """Detect consolidation pattern based on range and volume."""
        range_percent = (high - low) / low if low > 0 else 0
        return range_percent < 0.02 and volume < avg_volume * 0.8

    def detect_breakout_pattern(self, price, resistance, support, volume, avg_volume):
        """Detect breakout patterns above resistance or below support."""
        if price > resistance and volume > avg_volume * 1.5:
            return "BREAKOUT_UP"
        elif price < support and volume > avg_volume * 1.5:
            return "BREAKOUT_DOWN"
        return None


class StockAnalyzer:
    """Comprehensive stock market analyzer."""

    def __init__(self):
        """Initialize stock analyzer with pattern analyzer."""
        self.pattern_analyzer = PatternAnalyzer()

    def calculate_zscore(self, value, values):
        """Calculate Z-score for a value given historical values."""
        if not values or len(values) == 0:
            return 0
        mean = np.mean(values)
        std = np.std(values)
        if std == 0:
            return 0
        return (value - mean) / std

    def calculate_volatility(self, snapshot):
        """Calculate volatility metrics including true range and price velocity."""
        try:
            daily_high = float(snapshot.daily_bar.high or 0)
            daily_low = float(snapshot.daily_bar.low or 0)
            daily_open = float(snapshot.daily_bar.open or 0)
            daily_close = float(snapshot.daily_bar.close or 0)

            prev_close = float(snapshot.prev_daily_bar.close or 0)

            true_range = max(
                daily_high - daily_low,
                abs(daily_high - prev_close),
                abs(daily_low - prev_close),
            )

            volatility = true_range / max(prev_close, 0.01) * 100
            intraday_volatility = (daily_high - daily_low) / max(daily_open, 0.01) * 100
            price_velocity = abs(daily_close - daily_open) / max(
                daily_high - daily_low, 0.01
            )

            return {
                "volatility": volatility,
                "intraday_volatility": intraday_volatility,
                "price_velocity": price_velocity,
            }
        except Exception:
            return {"volatility": 0, "intraday_volatility": 0, "price_velocity": 0}

    def analyze_volume_pattern(self, snapshot, historical_volumes, historical_trades):
        """Analyze volume patterns and calculate volume-based metrics."""
        try:
            # Get raw values
            minute_vol = float(snapshot.minute_bar.volume or 0)
            daily_vol = float(snapshot.daily_bar.volume or 0)
            trades = int(snapshot.daily_bar.trades or 0)

            # Filter out zero volumes from historical data
            historical_volumes = [v for v in historical_volumes if v > 0]
            if not historical_volumes:
                historical_volumes = [daily_vol]

            # Calculate metrics
            avg_minute_vol = max(daily_vol / 390, 1)  # Prevent division by zero
            vol_acceleration = minute_vol / avg_minute_vol

            # Calculate z-scores
            trades_zscore = self.calculate_zscore(trades, historical_trades)
            avg_historical_volume = np.mean(historical_volumes)
            if avg_historical_volume < 1:
                avg_historical_volume = (
                    1  # Prevent division by zero or very small numbers
                )
            vol_ratio = daily_vol / avg_historical_volume
            vol_zscore = self.calculate_zscore(daily_vol, historical_volumes)

            return {
                "vol_acceleration": vol_acceleration,
                "vol_ratio": vol_ratio,
                "trades": trades,
                "trades_zscore": trades_zscore,
                "volume_zscore": vol_zscore,
            }
        except Exception:
            return {
                "vol_acceleration": 0,
                "vol_ratio": 0,
                "trades": 0,
                "trades_zscore": 0,
                "volume_zscore": 0,
            }

    def analyze_price_velocity(self, snapshot):
        """Analyze price velocity relative to VWAP over multiple timeframes."""
        try:
            current_price = float(snapshot.latest_trade.price or 0)
            minute_vwap = float(snapshot.minute_bar.vwap or 0)
            daily_vwap = float(snapshot.daily_bar.vwap or 0)
            prev_vwap = float(snapshot.prev_daily_bar.vwap or 0)

            minute_velocity = (current_price - minute_vwap) / max(minute_vwap, 0.01)
            daily_velocity = (current_price - daily_vwap) / max(daily_vwap, 0.01)
            multi_day_velocity = (current_price - prev_vwap) / max(prev_vwap, 0.01)

            return {
                "minute_velocity": minute_velocity,
                "daily_velocity": daily_velocity,
                "multi_day_velocity": multi_day_velocity,
            }
        except Exception:
            return {"minute_velocity": 0, "daily_velocity": 0, "multi_day_velocity": 0}

    def analyze_breakout_potential(self, snapshot):
        """Analyze potential for price breakout based on support/resistance."""
        try:
            price = float(snapshot.latest_trade.price or 0)
            daily_high = float(snapshot.daily_bar.high or 0)
            daily_low = float(snapshot.daily_bar.low or 0)
            prev_high = float(snapshot.prev_daily_bar.high or 0)
            prev_low = float(snapshot.prev_daily_bar.low or 0)

            resistance = max(daily_high, prev_high)
            support = min(daily_low, prev_low)
            range_size = resistance - support

            dist_to_resistance = (resistance - price) / max(price, 0.01)
            dist_to_support = (price - support) / max(price, 0.01)

            minute_trades = int(snapshot.minute_bar.trades or 0)
            daily_trades = int(snapshot.daily_bar.trades or 0)

            trade_acceleration = (
                minute_trades / (max(daily_trades / 390, 1)) if daily_trades else 0
            )

            return {
                "range_size": range_size,
                "dist_to_resistance": dist_to_resistance,
                "dist_to_support": dist_to_support,
                "trade_acceleration": trade_acceleration,
            }
        except Exception:
            return {
                "range_size": 0,
                "dist_to_resistance": 0,
                "dist_to_support": 0,
                "trade_acceleration": 0,
            }

    def analyze_momentum_exhaustion(self, snapshot):
        """Analyze momentum exhaustion indicators.

        Args:
            snapshot: Market snapshot data

        Returns:
            dict: Momentum exhaustion metrics
        """
        try:
            price_metrics = self._extract_price_metrics(snapshot)
            position = self._calculate_price_position(
                price_metrics["price"],
                price_metrics["daily_high"],
                price_metrics["daily_low"],
            )
            divergences = self._calculate_vwap_divergences(
                price_metrics["price"],
                price_metrics["minute_vwap"],
                price_metrics["daily_vwap"],
            )
            exhaustion = self._calculate_volume_exhaustion(snapshot)

            return {
                "price_position": position,
                "minute_vwap_divergence": divergences["minute"],
                "daily_vwap_divergence": divergences["daily"],
                "volume_exhaustion": exhaustion,
            }
        except Exception:
            return {
                "price_position": 0,
                "minute_vwap_divergence": 0,
                "daily_vwap_divergence": 0,
                "volume_exhaustion": 0,
            }

    def _extract_price_metrics(self, snapshot):
        """Extract price and VWAP metrics from snapshot.

        Args:
            snapshot: Market snapshot data

        Returns:
            dict: Price metrics
        """
        return {
            "price": float(snapshot.latest_trade.price or 0),
            "minute_vwap": float(snapshot.minute_bar.vwap or 0),
            "daily_vwap": float(snapshot.daily_bar.vwap or 0),
            "daily_high": float(snapshot.daily_bar.high or 0),
            "daily_low": float(snapshot.daily_bar.low or 0),
        }

    def _calculate_price_position(self, price, daily_high, daily_low):
        """Calculate price position within daily range.

        Args:
            price: Current price
            daily_high: Daily high price
            daily_low: Daily low price

        Returns:
            float: Price position (0-1)
        """
        range_size = daily_high - daily_low
        if range_size > 0:
            return (price - daily_low) / range_size
        return 0.5

    def _calculate_vwap_divergences(self, price, minute_vwap, daily_vwap):
        """Calculate VWAP divergences.

        Args:
            price: Current price
            minute_vwap: Minute VWAP
            daily_vwap: Daily VWAP

        Returns:
            dict: VWAP divergences
        """
        return {
            "minute": (price - minute_vwap) / max(minute_vwap, 0.01),
            "daily": (price - daily_vwap) / max(daily_vwap, 0.01),
        }

    def _calculate_volume_exhaustion(self, snapshot):
        """Calculate volume exhaustion metric.

        Args:
            snapshot: Market snapshot data

        Returns:
            float: Volume exhaustion ratio
        """
        minute_vol = float(snapshot.minute_bar.volume or 0)
        daily_vol = float(snapshot.daily_bar.volume or 0)
        if daily_vol > 0:
            return minute_vol / max(daily_vol / 390, 1)
        return 0

    def generate_signals(
        self,
        snapshot,
        breakout_data,
        momentum_data,
        volume_data,
        velocity_data,
        volatility_data,
    ):
        """Generate trading signals from market data.

        Args:
            snapshot: Market snapshot data
            breakout_data: Breakout analysis results
            momentum_data: Momentum analysis results
            volume_data: Volume analysis results
            velocity_data: Price velocity results
            volatility_data: Volatility analysis results

        Returns:
            tuple: (signals list, signal_strength int)
        """
        signals = []
        signal_strength = 0

        try:
            # Price position signals
            self._add_price_position_signals(signals, momentum_data)

            # Momentum signals
            strength_delta = self._add_momentum_signals(
                signals, velocity_data, volume_data
            )
            signal_strength += strength_delta

            # Volatility signals
            strength_delta = self._add_volatility_signals(
                signals, volatility_data, volume_data, velocity_data
            )
            signal_strength += strength_delta

            # Pattern signals
            strength_delta = self._add_pattern_signals(signals, snapshot, volume_data)
            signal_strength += strength_delta

            return signals, signal_strength

        except Exception:
            return [], 0

    def _add_price_position_signals(self, signals, momentum_data):
        """Add price position signals to the signals list.

        Args:
            signals: List to append signals to
            momentum_data: Momentum analysis results
        """
        if not momentum_data:
            return

        if momentum_data["price_position"] > 0.9:
            signals.append("NEAR_DAY_HIGH")
        elif momentum_data["price_position"] < 0.1:
            signals.append("NEAR_DAY_LOW")

    def _add_momentum_signals(self, signals, velocity_data, volume_data):
        """Add momentum signals and return strength delta.

        Args:
            signals: List to append signals to
            velocity_data: Price velocity results
            volume_data: Volume analysis results

        Returns:
            int: Signal strength delta
        """
        if not velocity_data or not volume_data:
            return 0

        strength_delta = 0
        minute_vel = velocity_data["minute_velocity"]
        vol_ratio = volume_data["vol_ratio"]

        if minute_vel > 0.01 and vol_ratio > 1.5:
            signals.append("STRONG_UPWARD_MOMENTUM")
            strength_delta += 2
        elif minute_vel < -0.01 and vol_ratio > 1.5:
            signals.append("STRONG_DOWNWARD_MOMENTUM")
            strength_delta -= 2

        return strength_delta

    def _add_volatility_signals(
        self, signals, volatility_data, volume_data, velocity_data
    ):
        """Add volatility signals and return strength delta.

        Args:
            signals: List to append signals to
            volatility_data: Volatility analysis results
            volume_data: Volume analysis results
            velocity_data: Price velocity results

        Returns:
            int: Signal strength delta
        """
        if not volatility_data or volatility_data["volatility"] <= 3.0:
            return 0

        if not volume_data or volume_data["trades_zscore"] <= 2.0:
            return 0

        signals.append("HIGH_VOLATILITY_WITH_VOLUME")
        if velocity_data:
            return abs(velocity_data["minute_velocity"] * 2)
        return 1

    def _add_pattern_signals(self, signals, snapshot, volume_data):
        """Add pattern signals and return strength delta.

        Args:
            signals: List to append signals to
            snapshot: Market snapshot data
            volume_data: Volume analysis results

        Returns:
            int: Signal strength delta
        """
        strength_delta = 0
        price = float(snapshot.latest_trade.price or 0)
        daily_high = float(snapshot.daily_bar.high or 0)
        daily_low = float(snapshot.daily_bar.low or 0)
        daily_volume = float(snapshot.daily_bar.volume or 0)

        avg_volume = self._get_avg_volume(volume_data)

        if self.pattern_analyzer.detect_consolidation(
            daily_high, daily_low, daily_volume, avg_volume
        ):
            signals.append("CONSOLIDATION")

        pattern = self.pattern_analyzer.detect_breakout_pattern(
            price, daily_high, daily_low, daily_volume, avg_volume
        )
        if pattern:
            signals.append(pattern)
            strength_delta += 2 if pattern == "BREAKOUT_UP" else -2

        return strength_delta

    def _get_avg_volume(self, volume_data):
        """Get average volume from volume data.

        Args:
            volume_data: Volume analysis results

        Returns:
            float: Average volume
        """
        vol_ratio = volume_data["vol_ratio"]
        if isinstance(vol_ratio, list):
            return np.mean(vol_ratio)
        return vol_ratio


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


def run(args):
    """Run the stock analysis with the given arguments.

    Args:
        args: Command line arguments
    """
    config = _parse_run_config(args)
    print("\nInitializing analysis...")

    universe = _load_symbols(config["symbol_list"])
    if not universe:
        return

    snapshots = _fetch_snapshots(universe)
    if not snapshots:
        return

    historical_data = _fetch_historical(
        universe, config["timeframe"], config["trading_days"]
    )

    analysis_results = _analyze_symbols(
        universe, snapshots, historical_data, config["min_price"], config["min_volume"]
    )

    _print_results(analysis_results, config["sort_column"])


def _parse_run_config(args):
    """Parse and normalize run configuration from args.

    Args:
        args: Command line arguments

    Returns:
        dict: Normalized configuration
    """
    return {
        "symbol_list": os.path.expanduser(str(args.list)),
        "min_price": float(args.min_price) if args.min_price else 0.0,
        "min_volume": int(args.min_volume) if args.min_volume else 0,
        "sort_column": args.sort if args.sort else "percent_change",
        "timeframe": args.timeframe,
        "trading_days": int(args.trading_days),
    }


def _load_symbols(symbol_list):
    """Load symbols from file.

    Args:
        symbol_list: Path to symbol list file

    Returns:
        list: List of symbols or empty list on error
    """
    if not symbol_list:
        print("No symbol list provided.")
        return []

    try:
        with open(symbol_list, "r") as file:
            universe = [
                row.strip().split()[0].upper() for row in file if row.strip() != ""
            ]
        print(f"Read {len(universe)} symbols from {symbol_list}")
        return universe
    except Exception as e:
        print(f"Error reading {symbol_list}: {e}")
        print("No symbols to process.")
        return []


def _fetch_snapshots(universe):
    """Fetch market snapshots for symbols.

    Args:
        universe: List of symbols

    Returns:
        dict: Snapshot data or empty dict on error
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
        return {}


def _fetch_historical(universe, timeframe, trading_days):
    """Fetch historical data for Z-Score calculation.

    Args:
        universe: List of symbols
        timeframe: Bar timeframe
        trading_days: Number of trading days

    Returns:
        dict: Historical data
    """
    print("Fetching historical data for Z-Score calculation...")
    return asyncio.run(
        fetch_historical_data(universe, timeframe=timeframe, trading_days=trading_days)
    )


def _analyze_symbols(universe, snapshots, historical_data, min_price, min_volume):
    """Analyze symbols and generate results.

    Args:
        universe: List of symbols
        snapshots: Market snapshot data
        historical_data: Historical bar data
        min_price: Minimum price filter
        min_volume: Minimum volume filter

    Returns:
        list: Analysis results
    """
    analyzer = StockAnalyzer()
    counters = {"filtered": 0, "price_filtered": 0, "volume_filtered": 0, "error": 0}
    analysis_results = []

    print(f"\nApplying filters (min_price: ${min_price}, min_volume: {min_volume:,})")

    for symbol in universe:
        result = _analyze_single_symbol(
            symbol,
            snapshots,
            historical_data,
            analyzer,
            min_price,
            min_volume,
            counters,
        )
        if result:
            analysis_results.append(result)

    _print_filter_summary(counters, len(analysis_results))
    return analysis_results


def _analyze_single_symbol(
    symbol, snapshots, historical_data, analyzer, min_price, min_volume, counters
):
    """Analyze a single symbol.

    Args:
        symbol: Stock symbol
        snapshots: Market snapshot data
        historical_data: Historical bar data
        analyzer: StockAnalyzer instance
        min_price: Minimum price filter
        min_volume: Minimum volume filter
        counters: Filter counters dict

    Returns:
        dict: Analysis result or None if filtered
    """
    try:
        snapshot = _get_valid_snapshot(symbol, snapshots, counters)
        if not snapshot:
            return None

        if not _passes_price_filter(snapshot, min_price, counters):
            return None

        if not _passes_volume_filter(snapshot, min_volume, counters):
            return None

        historical_volumes, historical_trades = _prepare_historical_data(
            symbol, historical_data, snapshot
        )

        metrics = _calculate_all_metrics(
            analyzer, snapshot, historical_volumes, historical_trades
        )

        return _build_result(symbol, snapshot, metrics)

    except Exception:
        counters["error"] += 1
        return None


def _get_valid_snapshot(symbol, snapshots, counters):
    """Get and validate snapshot for symbol.

    Args:
        symbol: Stock symbol
        snapshots: Market snapshot data
        counters: Filter counters dict

    Returns:
        SnapshotAccessor: Wrapped snapshot or None
    """
    raw_snapshot = snapshots.get(symbol)
    if not raw_snapshot:
        counters["filtered"] += 1
        return None

    snapshot = wrap_snapshot(raw_snapshot)
    if not snapshot or not snapshot.latest_trade:
        counters["filtered"] += 1
        return None

    return snapshot


def _passes_price_filter(snapshot, min_price, counters):
    """Check if snapshot passes price filter.

    Args:
        snapshot: Market snapshot
        min_price: Minimum price
        counters: Filter counters dict

    Returns:
        bool: True if passes filter
    """
    price = float(snapshot.latest_trade.price or 0)
    if price < min_price:
        counters["price_filtered"] += 1
        return False
    return True


def _passes_volume_filter(snapshot, min_volume, counters):
    """Check if snapshot passes volume filter.

    Args:
        snapshot: Market snapshot
        min_volume: Minimum volume
        counters: Filter counters dict

    Returns:
        bool: True if passes filter
    """
    daily_vol = float(snapshot.daily_bar.volume or 0)
    if daily_vol < min_volume:
        counters["volume_filtered"] += 1
        return False
    return True


def _prepare_historical_data(symbol, historical_data, snapshot):
    """Prepare historical volumes and trades for analysis.

    Args:
        symbol: Stock symbol
        historical_data: Historical bar data
        snapshot: Market snapshot

    Returns:
        tuple: (historical_volumes, historical_trades)
    """
    symbol_bars = historical_data.get(symbol, [])
    historical_volumes = [bar["v"] for bar in symbol_bars if "v" in bar]
    historical_trades = [bar.get("n", 0) for bar in symbol_bars]

    if len(historical_volumes) < 2:
        historical_volumes.append(float(snapshot.daily_bar.volume or 0))
    if len(historical_trades) < 2:
        historical_trades.append(int(snapshot.daily_bar.trades or 0))

    return historical_volumes, historical_trades


def _calculate_all_metrics(analyzer, snapshot, historical_volumes, historical_trades):
    """Calculate all analysis metrics.

    Args:
        analyzer: StockAnalyzer instance
        snapshot: Market snapshot
        historical_volumes: Historical volume data
        historical_trades: Historical trade counts

    Returns:
        dict: All calculated metrics
    """
    breakout_data = analyzer.analyze_breakout_potential(snapshot)
    momentum_data = analyzer.analyze_momentum_exhaustion(snapshot)
    volume_data = analyzer.analyze_volume_pattern(
        snapshot, historical_volumes, historical_trades
    )
    velocity_data = analyzer.analyze_price_velocity(snapshot)
    volatility_data = analyzer.calculate_volatility(snapshot)

    signals, signal_strength = analyzer.generate_signals(
        snapshot,
        breakout_data,
        momentum_data,
        volume_data,
        velocity_data,
        volatility_data,
    )

    return {
        "breakout": breakout_data,
        "momentum": momentum_data,
        "volume": volume_data,
        "velocity": velocity_data,
        "volatility": volatility_data,
        "signals": signals,
        "signal_strength": signal_strength,
    }


def _build_result(symbol, snapshot, metrics):
    """Build result dictionary for a symbol.

    Args:
        symbol: Stock symbol
        snapshot: Market snapshot
        metrics: Calculated metrics

    Returns:
        dict: Result dictionary
    """
    price = float(snapshot.latest_trade.price or 0)
    prev_close = float(snapshot.prev_daily_bar.close or 0)
    percent_change = ((price - prev_close) / max(prev_close, 0.01)) * 100

    return {
        "symbol": symbol,
        "price": price,
        "percent_change": percent_change,
        "signal_strength": metrics["signal_strength"],
        "volume_ratio": metrics["volume"].get("vol_ratio", 0),
        "volume_acceleration": metrics["volume"].get("vol_acceleration", 0),
        "volatility": metrics["volatility"].get("volatility", 0),
        "vwap_divergence": metrics["momentum"].get("daily_vwap_divergence", 0),
        "trades": metrics["volume"].get("trades", 0),
        "trades_zscore": metrics["volume"].get("trades_zscore", 0),
        "volume_zscore": metrics["volume"].get("volume_zscore", 0),
        "signals": metrics["signals"],
    }


def _print_filter_summary(counters, passing_count):
    """Print filtering summary.

    Args:
        counters: Filter counters dict
        passing_count: Number of passing symbols
    """
    print("\nFiltering results:")
    print(f"No data: {counters['filtered']}")
    print(f"Price < ${counters.get('min_price', 0)}: {counters['price_filtered']}")
    print(f"Volume < {counters.get('min_volume', 0):,}: {counters['volume_filtered']}")
    print(f"Errors: {counters['error']}")
    print(f"Passing symbols: {passing_count}")


def _print_results(analysis_results, sort_column):
    """Print analysis results.

    Args:
        analysis_results: List of analysis results
        sort_column: Column to sort by
    """
    analysis_results.sort(key=lambda x: x.get(sort_column, 0), reverse=False)

    print("\nAdvanced Market Analysis Report")
    print(f"Generated at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(
        "\nSymbol  Price     %Chg    Vol.Rat  Vol.Acc  Volat.  VWAP.Div  Trades  Z-Score  Vol-Z  Str  Signals"
    )
    print("-" * 140)

    for result in analysis_results:
        signal_str = ", ".join(result["signals"]) if result["signals"] else ""
        print(
            f"{result['symbol']:<6} {result['price']:8.3f} {result['percent_change']:8.2f} "
            f"{result['volume_ratio']:8.2f} {result['volume_acceleration']:8.2f} "
            f"{result['volatility']:8.2f} {result['vwap_divergence']:9.2f} "
            f"{int(result['trades']):7d} {result['trades_zscore']:8.2f} {result['volume_zscore']:6.2f} "
            f"{int(result['signal_strength']):4d}  {signal_str}"
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Advanced stock market analysis tool")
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
        default="percent_change",
        help="Sort column (percent_change, signal_strength, volume_ratio, etc.)",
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
    arguments = parser.parse_args()
    run(arguments)
