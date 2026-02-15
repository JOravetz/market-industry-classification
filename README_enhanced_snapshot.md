# Enhanced Market Snapshot Processor

An advanced stock market analysis tool that extends the original snapshot processor with sophisticated pattern recognition, industry-specific analysis, and configurable parameters.

## Features

### 🔍 Enhanced Pattern Recognition
- **Advanced Breakout Detection**: Multi-level strength indicators (L1-L3) based on volume intensity
- **Reversal Pattern Analysis**: Bullish/bearish exhaustion and volume divergence patterns  
- **Momentum Detection**: Strong/extreme momentum with acceleration analysis
- **Multi-timeframe Analysis**: Minute, daily, and multi-day velocity calculations

### 🏭 Industry-Specific Analysis
- **SIC-based Sector Grouping**: Leverages existing industry classification system
- **Peer Comparison**: Relative strength vs industry average
- **Sector Momentum Scoring**: Overall industry trend analysis
- **Volume Relative Analysis**: Symbol volume compared to sector peers

### ⚙️ Configurable Parameters
- **JSON Configuration Support**: Persistent settings via config files
- **Command-line Overrides**: Dynamic parameter adjustment
- **Classification Thresholds**: Customizable volume, volatility, and momentum levels
- **Pattern Sensitivity**: Adjustable detection parameters

## Usage

### Basic Usage
```bash
python src/processors/enhanced_snapshot.py --list ~/autotrade/combined.lis
```

### Advanced Configuration
```bash
python src/processors/enhanced_snapshot.py \
  --config-file enhanced_config.json \
  --min-price 10.0 \
  --min-volume 500000 \
  --volume-threshold 3.0 \
  --volatility-threshold 5.0 \
  --sort confidence_score
```

### Configuration File Example
```json
{
  "high_volume_threshold": 2.5,
  "extreme_volume_threshold": 6.0,
  "high_volatility_threshold": 4.0,
  "extreme_volatility_threshold": 10.0,
  "strong_momentum_threshold": 0.015,
  "extreme_momentum_threshold": 0.04,
  "significant_zscore": 2.5,
  "consolidation_range_threshold": 0.015,
  "breakout_volume_multiplier": 2.0
}
```

## Command Line Options

| Option | Description | Default |
|--------|-------------|---------|
| `--list` | Symbol list file path | `~/autotrade/combined.lis` |
| `--min-price` | Minimum price filter | 0.0 |
| `--min-volume` | Minimum volume filter | 0 |
| `--sort` | Sort column | `confidence_score` |
| `--timeframe` | Historical data timeframe | `1Day` |
| `--trading-days` | Days for baseline calculation | 15 |
| `--config-file` | JSON configuration file | None |
| `--volume-threshold` | High volume threshold override | None |
| `--volatility-threshold` | High volatility threshold override | None |

## Output Format

The enhanced processor provides detailed analysis with the following columns:

- **Symbol**: Stock ticker symbol
- **Price**: Current price
- **%Chg**: Percent change from previous close
- **Conf**: Confidence score (0.00-1.00)
- **V-Cls**: Volume classification (LOW/NORMAL/HIGH/EXTREME)
- **Vol-Cls**: Volatility classification (LOW/MODERATE/HIGH/EXTREME)
- **Vel-Cls**: Velocity classification (NEUTRAL/MODERATE/STRONG/EXTREME)
- **VWAP.Div**: VWAP divergence percentage
- **Trades**: Number of trades
- **Rel.Str**: Relative strength vs sector
- **Signals**: Detected patterns and signals

## Enhanced Signals

### Pattern Signals
- `BULLISH_EXHAUSTION` / `BEARISH_EXHAUSTION`: Price exhaustion at extremes
- `BULLISH_DIVERGENCE` / `BEARISH_DIVERGENCE`: Volume/price divergence
- `EXTREME_BULLISH_MOMENTUM` / `EXTREME_BEARISH_MOMENTUM`: Strong directional moves
- `BULLISH_ACCELERATION` / `BEARISH_ACCELERATION`: Momentum acceleration

### Breakout Signals
- `BREAKOUT_UP_L1/L2/L3`: Upward breakouts with volume strength levels
- `BREAKOUT_DOWN_L1/L2/L3`: Downward breakouts with volume strength levels
- `CONSOLIDATION`: Tight trading range with low volume

### Position Signals
- `NEAR_DAY_HIGH` / `NEAR_DAY_LOW`: Price position extremes
- `EXTREME_HIGH_EXHAUSTION` / `EXTREME_LOW_EXHAUSTION`: Momentum exhaustion
- `HIGH_VOLATILITY_BREAKOUT` / `EXTREME_VOLATILITY_BREAKOUT`: Volatility events

## Summary Statistics

The tool provides comprehensive summary statistics:
- **High Confidence (>0.5)**: Symbols with strong signal reliability
- **Extreme Volume**: Symbols with exceptional volume activity
- **Strong Signals**: Symbols with significant pattern strength
- **Top High-Confidence Symbols**: Best opportunities ranked by confidence

## Industry Integration

The enhanced processor integrates with the existing SIC classification system:
- Loads industry mappings from `data/sic_mappings.json`
- Falls back to default sector groupings if SIC data unavailable
- Calculates relative performance vs industry peers
- Provides sector momentum analysis

## Sorting Behavior

Results are sorted in **ascending order** by default, meaning:
- Low-interest symbols appear first
- **High-confidence, strong signals appear last**
- Most promising opportunities are at the bottom for easy identification

## Dependencies

- Same as original snapshot processor
- No additional dependencies required
- Python 3.7+ for dataclasses and typing support

## Backward Compatibility

- Fully compatible with existing snapshot processor CLI
- Same data sources and API endpoints
- Can be used as drop-in replacement for enhanced analysis

## Performance Considerations

- Slightly slower than original due to advanced calculations
- Higher memory usage for additional metrics
- Historical data fetching remains the primary bottleneck