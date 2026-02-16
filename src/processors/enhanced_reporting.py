"""
Reporting and Output Module

Analysis result formatting and display functionality.

This module provides:
- Report header formatting
- Analysis result printing
- Summary statistics generation
- Filtering statistics display
"""

from datetime import datetime


def print_filtering_summary(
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


def print_report_header(config):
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


def print_analysis_results(analysis_results):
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


def calculate_summary_groups(analysis_results):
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


def print_top_symbols(high_conf_results):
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


def print_summary_statistics(analysis_results):
    """Print summary statistics section.

    Args:
        analysis_results: List of analysis result dictionaries
    """
    if not analysis_results:
        return

    print("\n" + "=" * 60)
    print("SUMMARY STATISTICS")
    print("=" * 60)

    high_conf_results, extreme_vol_results, strong_signals = calculate_summary_groups(
        analysis_results
    )

    print(f"High Confidence (>0.5): {len(high_conf_results)} symbols")
    print(f"Extreme Volume: {len(extreme_vol_results)} symbols")
    print(f"Strong Signals (|strength| > 2): {len(strong_signals)} symbols")

    print_top_symbols(high_conf_results)
