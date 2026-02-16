"""Enhanced Market Snapshot Processor.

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
import os

import requests

from src.processors.enhanced_analysis import EnhancedStockAnalyzer
from src.processors.enhanced_config import AnalysisConfig, wrap_snapshot
from src.processors.enhanced_data import fetch_historical_data
from src.processors.enhanced_reporting import (
    print_analysis_results,
    print_filtering_summary,
    print_report_header,
    print_summary_statistics,
)

# Load Alpaca API credentials from the environment variables
API_KEY_ID = os.environ.get("APCA_API_KEY_ID")
SECRET_KEY_ID = os.environ.get("APCA_API_SECRET_KEY")
BASE_URL = "https://data.alpaca.markets"


def apply_config_file(config, config_file):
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


def apply_cli_overrides(config, args):
    """Apply command line configuration overrides.

    Args:
        config: AnalysisConfig instance
        args: Command line arguments
    """
    if hasattr(args, "volume_threshold") and args.volume_threshold:
        config.high_volume_threshold = args.volume_threshold
    if hasattr(args, "volatility_threshold") and args.volatility_threshold:
        config.high_volatility_threshold = args.volatility_threshold


def load_config(args):
    """Load and apply configuration from file and command line arguments.

    Args:
        args: Command line arguments

    Returns:
        AnalysisConfig: Configured analysis parameters
    """
    config = AnalysisConfig()
    if hasattr(args, "config_file") and args.config_file:
        apply_config_file(config, args.config_file)
    apply_cli_overrides(config, args)
    return config


def load_symbols(symbol_list):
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


def fetch_market_snapshots(universe):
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


def prepare_historical_data(snapshot, historical_data, symbol):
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


def perform_symbol_analysis(snapshot, analyzer, historical_volumes, historical_trades):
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


def create_analysis_result(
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


def validate_snapshot(snapshot, min_price, min_volume):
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


def analyze_single_symbol(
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
    is_valid, filter_reason = validate_snapshot(snapshot, min_price, min_volume)
    if not is_valid:
        return None, filter_reason

    historical_volumes, historical_trades = prepare_historical_data(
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
    ) = perform_symbol_analysis(
        snapshot, analyzer, historical_volumes, historical_trades
    )

    result = create_analysis_result(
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


def analyze_all_symbols(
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

    msg = f"\nApplying filters (min_price: ${min_price}, min_volume: {min_volume:,})"  # noqa: E231
    print(msg)

    for symbol in universe:
        try:
            raw_snapshot = snapshots.get(symbol)
            result, filter_reason = analyze_single_symbol(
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


def add_industry_analysis(analysis_results, analyzer):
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
    """Enhanced run function with configurable parameters."""
    config = load_config(args)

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

    universe = load_symbols(symbol_list)
    if not universe:
        return

    snapshots = fetch_market_snapshots(universe)
    if not snapshots:
        return

    print("Fetching historical data for enhanced analysis...")
    api_config = {
        "BASE_URL": BASE_URL,
        "APCA_API_KEY_ID": API_KEY_ID,
        "APCA_API_SECRET_KEY": SECRET_KEY_ID,
    }
    historical_data = asyncio.run(
        fetch_historical_data(
            universe, timeframe=timeframe, trading_days=trading_days, config=api_config
        )
    )

    analyzer = EnhancedStockAnalyzer(config)

    (
        analysis_results,
        filtered_count,
        price_filtered,
        volume_filtered,
        error_count,
    ) = analyze_all_symbols(
        universe, snapshots, analyzer, historical_data, min_price, min_volume
    )

    add_industry_analysis(analysis_results, analyzer)

    print_filtering_summary(
        filtered_count,
        price_filtered,
        volume_filtered,
        error_count,
        analysis_results,
        min_price,
        min_volume,
    )

    analysis_results.sort(key=lambda x: x.get(sort_column, 0), reverse=False)

    print_report_header(config)
    print_analysis_results(analysis_results)
    print_summary_statistics(analysis_results)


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
