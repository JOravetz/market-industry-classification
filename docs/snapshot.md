# Advanced Stock Market Analyzer Documentation

A comprehensive Python tool for real-time stock market analysis using advanced technical indicators, pattern recognition, and statistical analysis. This analyzer leverages the Alpaca Markets API to provide institutional-grade market insights.

## Overview

The Advanced Stock Market Analyzer performs sophisticated technical analysis on stock data including:
- 📊 **Real-time market snapshots** with live pricing and volume data
- 🔍 **Pattern recognition** for breakouts, consolidations, and momentum shifts
- 📈 **Statistical analysis** with Z-scores and volatility measurements
- ⚡ **Volume analysis** with acceleration and ratio calculations
- 🎯 **Signal generation** for trading opportunities
- 📋 **Multi-metric sorting** for comprehensive stock screening

## Features

- 🚀 **Real-time Analysis**: Live market data from Alpaca Markets
- 🧠 **Pattern Detection**: Automated recognition of trading patterns
- 📊 **Statistical Metrics**: Z-scores, volatility, and momentum indicators
- ⚡ **Async Processing**: High-performance data fetching
- 🎯 **Signal Generation**: Actionable trading signals with strength scoring
- 📈 **Historical Context**: 15-day baseline for statistical comparisons
- 🔧 **Flexible Filtering**: Price, volume, and custom criteria
- 📋 **Multiple Sorting**: Sort by any calculated metric

## Prerequisites

### Required Dependencies

Install using UV (recommended):
```bash
# Install UV if not already installed
curl -LsSf https://astral.sh/uv/install.sh | sh

# Install dependencies
uv add requests numpy pandas-market-calendars pandas aiohttp argparse
```

Alternative installation:
```bash
pip install requests numpy pandas-market-calendars pandas aiohttp argparse
```

### API Configuration

**Alpaca Markets API Setup:**
1. Sign up for [Alpaca Markets](https://alpaca.markets/) (free tier available)
2. Get your API credentials from the dashboard
3. Set environment variables:

```bash
# Add to your shell profile (.bashrc, .zshrc, etc.)
export APCA_API_KEY_ID="your_api_key_here"
export APCA_API_SECRET_KEY="your_secret_key_here"

# Or create a .env file
echo "APCA_API_KEY_ID=your_api_key_here" >> .env
echo "APCA_API_SECRET_KEY=your_secret_key_here" >> .env
```

### Input Files

**Symbol List Format:**
Create a text file with stock symbols (one per line):
```
AAPL
MSFT
GOOGL
TSLA
NVDA
```

## Installation & Setup

### Quick Setup
```bash
# Clone or download the script
# Set up environment variables
export APCA_API_KEY_ID="your_key"
export APCA_API_SECRET_KEY="your_secret"

# Create symbol list
echo -e "AAPL\nMSFT\nGOOGL\nTSLA" > symbols.txt

# Test run
uv run python snapshot.py --list symbols.txt
```

### Verify Installation
```bash
# Check dependencies
python -c "import requests, numpy, pandas_market_calendars, aiohttp; print('All dependencies installed')"

# Test API connection
python -c "import os; print('API Key:', 'SET' if os.environ.get('APCA_API_KEY_ID') else 'NOT SET')"
```

## Usage

### Basic Syntax
```bash
uv run python snapshot.py [OPTIONS]
```

### Command Line Arguments

| Argument | Type | Default | Description |
|----------|------|---------|-------------|
| `--list` | str | `combined.lis` | Path to symbol list file |
| `--min-price` | float | `0.0` | Minimum stock price filter |
| `--min-volume` | int | `0` | Minimum daily volume filter |
| `--sort` | str | `percent_change` | Column to sort results by |
| `--timeframe` | str | `1Day` | Historical data timeframe |
| `--trading-days` | int | `15` | Days for baseline calculations |

### Examples

#### Basic Analysis
```bash
# Analyze default symbol list
uv run python snapshot.py

# Analyze specific symbol list
uv run python snapshot.py --list tech_stocks.txt
```

#### Filtered Analysis
```bash
# High-priced stocks only
uv run python snapshot.py --list symbols.txt --min-price 50.0

# High-volume stocks only
uv run python snapshot.py --list symbols.txt --min-volume 1000000

# Combined filters
uv run python snapshot.py --list symbols.txt --min-price 10.0 --min-volume 500000
```

#### Custom Sorting
```bash
# Sort by signal strength (strongest signals first)
uv run python snapshot.py --list symbols.txt --sort signal_strength

# Sort by volume ratio (highest volume spikes first)
uv run python snapshot.py --list symbols.txt --sort volume_ratio

# Sort by volatility (most volatile first)
uv run python snapshot.py --list symbols.txt --sort volatility
```

#### Advanced Configuration
```bash
# Extended historical analysis (30-day baseline)
uv run python snapshot.py --list symbols.txt --trading-days 30

# Hourly timeframe analysis
uv run python snapshot.py --list symbols.txt --timeframe 1Hour --trading-days 5

# Comprehensive high-activity analysis
uv run python snapshot.py \
    --list large_cap.txt \
    --min-price 25.0 \
    --min-volume 2000000 \
    --sort signal_strength \
    --trading-days 20
```

## Output Interpretation

### Report Header
```
Advanced Market Analysis Report
Generated at: 2024-12-28 14:30:15

Symbol  Price     %Chg    Vol.Rat  Vol.Acc  Volat.  VWAP.Div  Trades  Z-Score  Vol-Z  Str  Signals
--------------------------------------------------------------------------------------------------------
```

### Column Descriptions

| Column | Description | Interpretation |
|--------|-------------|----------------|
| **Symbol** | Stock ticker symbol | Company identifier |
| **Price** | Current stock price | Latest trade price |
| **%Chg** | Percent change from previous close | Daily performance |
| **Vol.Rat** | Volume ratio vs historical average | >1.5 = high activity |
| **Vol.Acc** | Volume acceleration (current vs average) | >2.0 = accelerating |
| **Volat.** | True range volatility percentage | >3.0 = high volatility |
| **VWAP.Div** | Divergence from daily VWAP | Momentum indicator |
| **Trades** | Number of trades today | Activity level |
| **Z-Score** | Trade count Z-score vs baseline | Statistical significance |
| **Vol-Z** | Volume Z-score vs baseline | Volume anomaly detection |
| **Str** | Signal strength score | Overall signal confidence |
| **Signals** | Generated trading signals | Pattern identifications |

### Signal Types

| Signal | Meaning | Action Implication |
|--------|---------|-------------------|
| **STRONG_UPWARD_MOMENTUM** | High volume + price acceleration up | Potential bullish continuation |
| **STRONG_DOWNWARD_MOMENTUM** | High volume + price acceleration down | Potential bearish continuation |
| **NEAR_DAY_HIGH** | Price >90% of daily range | Resistance test or breakout |
| **NEAR_DAY_LOW** | Price <10% of daily range | Support test or breakdown |
| **HIGH_VOLATILITY_WITH_VOLUME** | Unusual price movement + volume | Significant news or event |
| **CONSOLIDATION** | Low volatility, reduced volume | Potential breakout setup |
| **BREAKOUT_UP** | Price above resistance + volume | Bullish breakout confirmed |
| **BREAKOUT_DOWN** | Price below support + volume | Bearish breakdown confirmed |

### Interpreting Results

#### High-Priority Signals
```
TSLA   245.67   +3.45    2.34    3.21    4.56     0.023    15420    2.34   1.89   +4  STRONG_UPWARD_MOMENTUM, BREAKOUT_UP
```
- **Strong upward momentum** with volume confirmation
- **Breakout pattern** detected
- **High signal strength** (+4) indicates confidence

#### Consolidation Setup
```
AAPL   178.45   -0.12    0.65    0.89    1.23    -0.005     8945   -0.45  -0.23    0  CONSOLIDATION
```
- **Low volatility** and **reduced volume**
- **Neutral signal strength** (0)
- **Potential setup** for future breakout

#### Warning Signals
```
MEME    12.34   -8.67    4.56    5.23    8.90    -0.045    25670    3.45   3.21   -3  STRONG_DOWNWARD_MOMENTUM, NEAR_DAY_LOW
```
- **Strong downward pressure** with high volume
- **Near day low** indicates continued selling
- **Negative signal strength** (-3) warns of further decline

## Technical Analysis Explained

### Volume Analysis
The analyzer calculates several volume-based metrics:

**Volume Ratio**: Current volume vs 15-day average
- `> 2.0`: Exceptional activity
- `1.5 - 2.0`: High activity
- `0.5 - 1.5`: Normal activity
- `< 0.5`: Low activity

**Volume Acceleration**: Minute-by-minute volume growth
- `> 3.0`: Accelerating rapidly
- `2.0 - 3.0`: Strong acceleration
- `1.0 - 2.0`: Moderate acceleration
- `< 1.0`: Decelerating

### Volatility Metrics
**True Range Volatility**: Considers gaps and previous close
- Accounts for overnight price movements
- More accurate than simple high-low range

**Intraday Volatility**: Price movement within trading day
- Measures internal price action quality
- Higher values indicate more opportunity

### Pattern Recognition
The analyzer automatically detects:

**Breakout Patterns**:
- Price movement beyond established resistance/support
- Volume confirmation requirement
- Direction classification (up/down)

**Consolidation Patterns**:
- Tight price ranges with reduced volume
- Potential energy building for breakouts
- Setup identification for future trades

### Statistical Analysis
**Z-Score Calculations**:
- Measures how many standard deviations from historical mean
- `> 2.0`: Statistically significant increase
- `< -2.0`: Statistically significant decrease
- Values used for volume and trade count analysis

## Integration Examples

### Bash Integration
```bash
#!/bin/bash
# Daily market scan script

# Morning high-activity scan
echo "=== Morning High-Activity Scan ==="
uv run python snapshot.py \
    --list active_stocks.txt \
    --min-volume 1000000 \
    --sort volume_ratio \
    > morning_scan.txt

# Breakout candidates
echo "=== Breakout Candidates ==="
uv run python snapshot.py \
    --list watchlist.txt \
    --sort signal_strength \
    | grep -E "(BREAKOUT|MOMENTUM)" \
    > breakout_alerts.txt

# Send alerts if signals found
if [[ -s breakout_alerts.txt ]]; then
    mail -s "Breakout Alerts $(date)" trader@company.com < breakout_alerts.txt
fi
```

### Python Integration
```python
import subprocess
import json
import pandas as pd

def run_market_analysis(symbol_list, filters=None):
    """Run market analysis and return structured data"""
    
    cmd = ['uv', 'run', 'python', 'snapshot.py', '--list', symbol_list]
    
    if filters:
        if 'min_price' in filters:
            cmd.extend(['--min-price', str(filters['min_price'])])
        if 'min_volume' in filters:
            cmd.extend(['--min-volume', str(filters['min_volume'])])
        if 'sort' in filters:
            cmd.extend(['--sort', filters['sort']])
    
    result = subprocess.run(cmd, capture_output=True, text=True)
    
    if result.returncode != 0:
        raise Exception(f"Analysis failed: {result.stderr}")
    
    # Parse output (you'd implement parsing logic here)
    return result.stdout

# Usage examples
def find_breakout_candidates():
    """Find stocks with breakout patterns"""
    filters = {
        'min_price': 10.0,
        'min_volume': 500000,
        'sort': 'signal_strength'
    }
    
    results = run_market_analysis('breakout_watchlist.txt', filters)
    return [line for line in results.split('\n') if 'BREAKOUT' in line]

def daily_momentum_scan():
    """Daily momentum screening"""
    filters = {
        'min_price': 5.0,
        'sort': 'volume_ratio'
    }
    
    return run_market_analysis('universe.txt', filters)
```

### Real-time Monitoring
```python
import time
import schedule

def market_monitor():
    """Continuous market monitoring"""
    
    # High-frequency scan for day trading
    def intraday_scan():
        result = subprocess.run([
            'uv', 'run', 'python', 'snapshot.py',
            '--list', 'daytrading.txt',
            '--sort', 'signal_strength'
        ], capture_output=True, text=True)
        
        # Process results and trigger alerts
        lines = result.stdout.split('\n')
        for line in lines:
            if any(signal in line for signal in ['BREAKOUT', 'STRONG_MOMENTUM']):
                print(f"ALERT: {line}")
                # Send notification, log to database, etc.

# Schedule scans
schedule.every(5).minutes.during("09:30", "16:00").do(intraday_scan)

while True:
    schedule.run_pending()
    time.sleep(30)
```

## Performance Optimization

### Symbol List Management
```bash
# Large universe processing
# Break large lists into chunks for better performance

split -l 100 large_universe.txt chunk_
for chunk in chunk_*; do
    uv run python snapshot.py --list "$chunk" >> combined_results.txt
done
```

### Async Processing Tips
The script uses asynchronous processing for optimal performance:
- Historical data fetched in parallel
- Automatic chunking for API rate limits
- Progressive backoff for reliability

### Memory Management
```bash
# For very large symbol lists (1000+ symbols)
# Consider processing in batches to manage memory

# Monitor memory usage
/usr/bin/time -v uv run python snapshot.py --list large_list.txt
```

## Troubleshooting

### Common Issues

#### API Authentication Errors
```bash
# Verify environment variables
echo $APCA_API_KEY_ID
echo $APCA_API_SECRET_KEY

# Test API connection
curl -H "APCA-API-KEY-ID: $APCA_API_KEY_ID" \
     -H "APCA-API-SECRET-KEY: $APCA_API_SECRET_KEY" \
     "https://data.alpaca.markets/v2/stocks/snapshots?symbols=AAPL"
```

#### Missing Dependencies
```bash
# Install missing packages
uv add pandas-market-calendars  # if market calendar issues
uv add aiohttp                  # if async issues
```

#### Symbol List Issues
```bash
# Verify symbol list format
head -5 your_symbols.txt
# Should show clean symbols, one per line

# Remove empty lines and invalid characters
grep -v '^$' your_symbols.txt | tr -d '\r' > clean_symbols.txt
```

#### Performance Issues
```bash
# Reduce historical lookback for faster processing
uv run python snapshot.py --list symbols.txt --trading-days 5

# Process smaller batches
head -50 large_list.txt > small_batch.txt
uv run python snapshot.py --list small_batch.txt
```

### Debug Mode
Add debug output to the script:
```python
# Add at the top of the script
import logging
logging.basicConfig(level=logging.DEBUG)

# Monitor API calls and data processing
```

### Market Hours Considerations
```bash
# Check if markets are open
python -c "
import pandas_market_calendars as mcal
import pandas as pd
nyse = mcal.get_calendar('NYSE')
print('Market is', 'OPEN' if nyse.valid_days(pd.Timestamp.now(), pd.Timestamp.now()).shape[0] > 0 else 'CLOSED')
"
```

## Advanced Usage Patterns

### Sector Analysis
```bash
# Create sector-specific lists
echo -e "AAPL\nMSFT\nGOOGL\nNVDA" > tech.txt
echo -e "JPM\nBAC\nWFC\nC" > banks.txt
echo -e "JNJ\nPFE\nMRK\nABBV" > pharma.txt

# Analyze each sector
for sector in tech banks pharma; do
    echo "=== $sector ANALYSIS ==="
    uv run python snapshot.py --list ${sector}.txt --sort signal_strength
    echo ""
done
```

### Automated Alerting
```bash
#!/bin/bash
# Alert system for strong signals

ALERT_THRESHOLD=3  # Signal strength threshold

uv run python snapshot.py --list watchlist.txt --sort signal_strength | \
while read line; do
    # Extract signal strength (assuming it's in a specific column)
    strength=$(echo "$line" | awk '{print $(NF-1)}')
    
    if [[ "$strength" -ge "$ALERT_THRESHOLD" ]] 2>/dev/null; then
        echo "STRONG SIGNAL: $line"
        # Send email, webhook, etc.
    fi
done
```

### Historical Backtesting Integration
```python
# Save analysis results with timestamps for backtesting
import json
from datetime import datetime

def save_analysis_snapshot():
    """Save current analysis for backtesting"""
    
    timestamp = datetime.now().isoformat()
    
    # Run analysis
    result = subprocess.run([
        'uv', 'run', 'python', 'snapshot.py',
        '--list', 'universe.txt'
    ], capture_output=True, text=True)
    
    # Save with timestamp
    filename = f"analysis_{timestamp.replace(':', '_')}.txt"
    with open(filename, 'w') as f:
        f.write(result.stdout)
    
    print(f"Analysis saved to {filename}")

# Run every hour during market hours
schedule.every().hour.during("09:30", "16:00").do(save_analysis_snapshot)
```

## Best Practices

### Risk Management
- ✅ **Use filters appropriately** to focus on liquid stocks
- ✅ **Combine multiple signals** for higher confidence
- ✅ **Consider market conditions** when interpreting signals
- ✅ **Validate patterns manually** before trading

### Data Quality
- ✅ **Keep symbol lists current** (remove delisted stocks)
- ✅ **Monitor API rate limits** to avoid throttling
- ✅ **Verify market hours** before analysis
- ✅ **Check for data anomalies** in results

### Automation
- ✅ **Schedule regular scans** during market hours
- ✅ **Implement proper logging** for audit trails
- ✅ **Set up alerting systems** for strong signals
- ✅ **Back up analysis results** for historical reference

## License and Disclaimer

This tool is provided for educational and research purposes. **Important considerations:**

- ⚠️ **Market Risk**: All trading involves risk of loss
- ⚠️ **Data Accuracy**: Verify all signals independently
- ⚠️ **No Guarantees**: Past performance doesn't predict future results
- ⚠️ **Compliance**: Ensure regulatory compliance for your use case

**API Usage**: Alpaca Markets API terms apply. Respect rate limits and usage policies.

---

*For questions, improvements, or contributions, please refer to the script author or repository maintainer.*
