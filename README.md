# StockMiner Industry Classification System

[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Code style: black](https://img.shields.io/badge/code%20style-black-000000.svg)](https://github.com/psf/black)

This pipeline connects **official SEC industry classifications** to **real-time stock market analysis**. It scrapes SIC data from multiple government sources, builds a local classification database, matches companies to their industries, pulls live market data from Alpaca, and outputs stock lists ranked by market activity.

## Why This Project Exists

Most stock screeners filter by vague categories like "Technology" or "Healthcare." This project uses **official SEC Standard Industrial Classification (SIC) codes** — the same codes companies report on their regulatory filings — giving you precise industry targeting at the 4-digit level.

**The question it answers:** *"Show me every actively-traded stock in SIC 2834 (Pharmaceutical Preparations), ranked by volume, ready to feed into my trading system."*

## What Makes It Different

Existing open-source tools handle SEC data or market analysis, but never both:

| Project | What It Does | Gap |
|---------|:-------------|:----|
| [SIC-list](https://github.com/rtlee9/SIC-list) | Static CSV of SIC codes | No market data, no analysis |
| [edgartools](https://github.com/dgunning/edgartools) | SEC filing analysis (10-K, 10-Q) | No live market integration |
| [sec-api-python](https://github.com/janlukasschroeder/sec-api-python) | Commercial SEC filing search | Paid API, no market analysis |
| [sec-edgar-api](https://github.com/jadchaar/sec-edgar-api) | Lightweight CIK/SIC lookup | No market data |
| Stock analysis repos | Market analysis via yfinance | No SIC classification |

**This project bridges that gap** — the only open-source tool connecting official SEC classifications directly to real-time market analysis for sector-based trading.

### Key Differentiators

- **Richest open-source SIC database**: Combines three authoritative sources (SEC EDGAR API, SEC website, OSHA) with codes, names, descriptions, examples, divisions, and groups
- **Built for automation**: `.lis` output files plug directly into trading systems, not reports for humans to read
- **Free and self-hosted**: Queries the free SEC EDGAR API directly; no paid subscriptions
- **Sector rotation**: Generate lists for multiple SIC codes and compare which industries show the most market activity right now

## How This Project Fits Into the Trading System

This project is the **first stage** of a four-stage trading pipeline in continuous development and live testing since **January 7, 2025** -- over thirteen months of daily iteration, from paper trades through six-figure production weeks. The table below is not a cherry-picked anomaly -- it is a representative sample from a system that produces similar results week after week.

### The Core Insight

Stocks that spike hundreds of percent do not flatline afterward. They pull back, bounce, pull back, and bounce again. Each pullback is a buying opportunity -- if you know which stocks are in play and where support sits.

This project answers the first question: **which stocks are in play?**

### The Four-Stage Pipeline

```
Stage 1: INDUSTRY SCREENING (this project)
    SIC classification  →  snapshot.py  →  stocks with massive moves, grouped by industry
        |
Stage 2: PULLBACK DETECTION
    Peak/trough analysis  →  identifies pullback patterns on the movers
        |
Stage 3: ENTRY IDENTIFICATION
    Support/resistance levels  →  pinpoints price levels where pullbacks reverse
        |
Stage 4: REAL-TIME EXECUTION
    Streaming market data  →  executes trades when price hits identified levels
```

### What Each Stage Does

**Stage 1 -- Industry Screening (this project):** `process_snapshot.py` filters the entire market by SIC code. `snapshot.py` pulls real-time data from Alpaca and ranks stocks by volume, price change, and volatility. The output is a `.lis` file of tickers showing extreme activity -- the stocks worth watching.

**Stage 2 -- Pullback Detection:** Peak/trough analysis tools consume the `.lis` file and identify stocks that spiked and now pull back. A stock that ran from $2 to $15 and pulled back to $8 is a candidate. A stock still running is not.

**Stage 3 -- Entry Identification:** Support/resistance tools calculate price levels where buyers stepped in before. These levels become entry targets. The system waits for price to reach support before committing capital.

**Stage 4 -- Real-Time Execution:** Streaming market data monitors candidates in real time. When price hits an identified support level with confirming volume, the system executes the trade. The position holds until the next resistance level or a trailing stop triggers.

### Why It Works

The strategy targets **volatile, low-priced stocks** -- the kind that move 50%, 100%, or 500% in a single session. Conventional wisdom says these moves end once they happen. The data says otherwise: these stocks oscillate violently for days or weeks after the initial spike. Each oscillation is a trade.

The SIC classification layer adds edge by grouping movers by industry. When multiple stocks in the same SIC code spike simultaneously, a sector catalyst drives the move -- not random noise. Sector-driven moves produce more predictable pullback patterns because the catalyst affects every name in the group.

### Proven Results

Development began January 7, 2025 -- a screencast from that date marks the first recorded session. Over the following months the system evolved through hundreds of iterations: signal traders, anomaly detectors, dashboard prototypes, Kafka-based streaming architectures, and paper-trading runs, all documented across 100+ project directories and thousands of screenshots. By May 2025 the Alpaca MCP server took shape; by June it had a hybrid FastAPI execution layer, a loss prevention system, and 40+ commits of production hardening. Live trading with real capital began in September 2025.

Every row below is a verified, executed trading week -- not a back-tested projection.

**Representative Weekly Results (live trading):**

| Week | Net P&L | Win Rate | Trades | Avg Daily P&L |
|-----:|--------:|---------:|-------:|--------------:|
| Sep 1-5, 2025 | $94,834 | 95.9% | 216 | $31,611 |
| Oct 6-10, 2025 | $362,816 | 94.4% | 112 | $72,563 |
| Oct 13-17, 2025 | $962,845 | 93.0% | 79 | $192,569 |
| Dec 8-11, 2025 | $1,194,000 | -- | -- | $298,500 |
| Feb 9-13, 2026 | $224,975 | 96.4% | 80 | $44,995 |

The October 6-17 period alone -- ten consecutive trading days, all profitable, zero losing days -- doubled the account from $1.16M to $2.48M across 191 trades. The September week verified to 99.96% accuracy against the equity curve (profit factor 13.5x).

**Thirteen months of development, six months of live production:**

- **Development began January 7, 2025** -- hundreds of iterations across signal traders, anomaly detectors, streaming architectures, and paper-trading runs before a single dollar of real capital was committed
- **Win rates hold between 85% and 100%** on every documented trading day
- **Zero losing weeks** in the entire sample -- every week closes green
- **The system scales with opportunity** -- high-volatility weeks (Oct 13-17, Dec 8-11) produce outsized returns because more stocks enter the pipeline; quieter weeks (Feb 9-13) still produce five-figure daily averages
- **No curve-fitting** -- the same strategy, the same parameters, the same pipeline from September 2025 through February 2026

The week-to-week variation reflects market conditions, not system instability. The pipeline does not force trades when the screener has nothing to feed it. When SIC-classified sectors show extreme volume and the downstream tools identify pullbacks at support, the system trades. When they do not, it waits.

The `.lis` files this project generates feed that pipeline. Without accurate industry classification and real-time screening, the downstream stages have nothing to analyze.

### Where the Stages Live

This project handles **Stage 1** only. Stages 2-4 live in separate repositories that consume the `.lis` files this project produces:

| Stage | Capability | Repository |
|------:|:-----------|:-----------|
| 1 | Industry screening and market snapshot | **this repo** (market-industry-classification) |
| 2 | Peak/trough pullback detection | bottom_barrel + Alpaca MCP tools |
| 3 | Support/resistance entry levels | bottom_barrel + Alpaca MCP tools |
| 4 | Real-time streaming and execution | bottom_barrel + Alpaca MCP tools |

The interface is simple: this project writes `.lis` files of ticker symbols; the downstream tools read them.

### The Downstream Toolbox

The `.lis` files this project produces feed into **130+ purpose-built trading tools** -- 70 Rust binaries and 60+ C programs in the `bottom_barrel` HFT system. Each tool does one thing well. They chain together through pipes, files, and shared state.

**Screening and Ranking (this project's output feeds here first):**

| Tool | Language | What It Does |
|-----:|:--------:|:-------------|
| `bb-fast-slope-ranker` | Rust | Linear regression slope ranking with real-time trade frequency, volume surge, VWAP divergence |
| `bb-find-gainers` | Rust | Top percentage gainers across a symbol list |
| `bb-snapshot` | Rust | Market snapshot with price, volume, spread for every symbol |
| `bb-get-snapshot` | Rust | Real-time bid/ask/last/volume from Alpaca |

**Signal Processing (identifies pullbacks and anomalies):**

| Tool | Language | What It Does |
|-----:|:--------:|:-------------|
| `bb-filter-bars` | Rust | Zero-phase Hanning filter -- removes noise while preserving signal timing |
| `bb-filter-bars-sigma` | Rust | Z-score breakout detection on filtered data |
| `bb-signal-gen` | Rust | Trading signal generation from filtered bars |
| `bb-signal-confluence` | Rust | Multi-signal confluence -- fires when multiple indicators align |
| `bb-breakout-detector` | Rust | Detects first sigma threshold crossings in real time |
| `bb-pattern-detector-v2` | Rust | Advanced pattern recognition (ZNCC, PIP, SLEDGE) |
| `bb-information-bars` | Rust | Volume bars, dollar bars, tick bars, imbalance bars (Lopez de Prado method) |
| `bb-calculate-sigma` | Rust | Volatility and sigma calculation |
| `bb-analyze-manipulation` | Rust | Detects manipulative trading patterns |

**Support/Resistance (identifies entry price levels):**

| Tool | Language | What It Does |
|-----:|:--------:|:-------------|
| `bb-sr-cli` | Rust | K-means clustering, volume profile, Williams Fractals for S/R levels |
| `bb-sr-alpaca` | Rust | S/R analysis using live Alpaca data |

**Real-Time Streaming (monitors prices for entry):**

| Tool | Language | What It Does |
|-----:|:--------:|:-------------|
| `bb-alpaca-stream-enhanced` | Rust | Production WebSocket daemon with HTTP dashboard, lock-free ring buffers |
| `bb-realtime-anomaly` | Rust | Real-time anomaly detection on streaming data |
| `bb-realtime-breakout` | Rust | Real-time breakout detection with instant alerts |

**Trade Execution (buys and sells with hard safety rules):**

| Tool | Language | What It Does |
|-----:|:--------:|:-------------|
| `bb-buy-daemon` | Rust | Buys on pullback to support -- waits for price to reach identified levels |
| `bb-sell-daemon` | Rust | Sells at profit targets -- **never sells at a loss** (WAPP protection) |
| `bb-trade-manager` | Rust | Orchestrates buy/sell coordination and validates all trades |
| `bb-breakout-trade-manager` | Rust | Manages breakout-based trade lifecycle |

**Intelligence and Research (confirms catalysts):**

| Tool | Language | What It Does |
|-----:|:--------:|:-------------|
| SEC Edgar MCP tools | Python | 8-K filings, Form 4 insider transactions, financial data from SEC EDGAR |
| `bb-news-enricher` | Rust | Enriches symbol data with news sentiment |
| `bb-get-news` | Rust | Stock news and sentiment from Alpaca |

**Core Libraries (shared by all tools):**

| Crate | Purpose |
|------:|:--------|
| `bb-pnl` | WAPP (Weighted Average Purchase Price) -- mathematically verified to never sell at a loss |
| `bb-filter` | Zero-phase Hanning filter and peak/trough detection engine |
| `bb-sr-analysis` | K-means clustering, volume profile, Williams Fractals |
| `bb-stream` | WebSocket streaming with lock-free ring buffers (<100 microsecond latency) |
| `bb-orderflow` | Order flow analysis -- bid/ask imbalance, order book microstructure |
| `bb-info-bars` | Information bar aggregation (Lopez de Prado's advances in financial ML) |

### The MCP Orchestration Layer

The Rust/C tools above run from the command line. The **Alpaca MCP Server** wraps the entire trading pipeline in **106 AI-accessible tools** that any MCP-compatible LLM can call directly — scanning SIC sectors, computing support/resistance, placing orders, and monitoring positions through natural language.

The server accepts `.lis` files as input. A single LLM prompt can scan an entire SIC sector, identify entry levels, set price triggers, and monitor the resulting positions — all through MCP tool calls.

**Scanning and Market Analysis (8 tools):**

| Tool | What It Does |
|-----:|:-------------|
| `scan_day_trading_opportunities` | UP-ONLY stock filter; accepts `.lis` file input for SIC sector scanning |
| `scan_explosive_momentum` | Extreme movers (15%+ default) across a symbol list |
| `scan_explosive_stocks_fast` | C-optimized penny stock detection (10x faster than Python) |
| `scan_after_hours_opportunities` | Extended hours gap and momentum analysis |
| `analyze_market_activity_fast` | C-optimized full market activity scanner |
| `get_stock_snapshots` | Bulk real-time quotes with bid/ask/volume for any symbol list |
| `get_enhanced_streaming_analytics` | Live streaming analytics with buffer statistics |
| `compare_analyzer_performance` | Python vs C benchmark for scanner selection |

**Technical Analysis — Peak/Trough and Support/Resistance (8 tools):**

| Tool | What It Does |
|-----:|:-------------|
| `get_stock_peak_trough_analysis` | Zero-phase Hanning filter + scipy peak detection |
| `analyze_peaks_troughs_fast` | C-optimized peak/trough (5-10x faster) |
| `get_support_resistance_comprehensive` | All methods: peaks, fractals, volume profile, VWAP |
| `get_intraday_sr_levels` | Day trading S/R (5-minute bars, 8 clusters) |
| `get_swing_sr_levels` | Swing trading S/R (hourly bars, 60 days) |
| `get_daily_sr_levels` | Position trading S/R (daily bars, 252 days) |
| `get_volume_profile` | Institutional-grade volume analysis with Point of Control and Value Area |
| `get_volume_bars_from_history` | Lopez de Prado volume bars with auto-threshold |

**Real-Time Streaming (7 tools):**

| Tool | What It Does |
|-----:|:-------------|
| `start_global_stock_stream` | WebSocket streaming with persistent buffers |
| `get_stock_stream_data` | Access buffered trade/quote data by symbol |
| `add_symbols_to_stock_stream` | Dynamically add symbols to a running stream |
| `stream_aware_price_monitor` | Real-time price tracking with concurrent analysis |
| `stream_optimized_order_placement` | Uses stream data for optimal fill prices |
| `get_stock_stream_buffer_stats` | Memory and performance metrics |
| `start_volume_bar_streaming` | Real-time volume bar aggregation |

**Order Execution and Position Management (11 tools):**

| Tool | What It Does |
|-----:|:-------------|
| `place_stock_order` | Market, limit, stop, and trailing stop orders |
| `place_extended_hours_order` | Pre-market and after-hours execution with session auto-detection |
| `place_option_market_order` | Multi-leg option orders |
| `get_positions` | All current positions with live P&L |
| `close_position` | Exit by symbol with quantity or percentage |
| `get_orders` | Current and recent order status |
| `cancel_order_by_id` | Cancel specific pending order |
| `cancel_all_orders` | Liquidate all pending orders |
| `get_account_info` | Account equity, buying power, day trade count |
| `get_single_day_pnl` | Day-specific P&L (not cumulative) |
| `get_option_snapshot` | Full option snapshot with Greeks (delta, gamma, theta, vega) |

**Monitoring and Alerts (12 tools):**

| Tool | What It Does |
|-----:|:-------------|
| `start_hybrid_monitoring` | Real-time signal detection with configurable confidence thresholds |
| `start_fastapi_monitoring_service` | Web dashboard at localhost:8001 for live position tracking |
| `setup_price_trigger_for_entry` | Desktop notification when price hits target level |
| `get_current_trading_signals` | Active trading signals from the monitoring engine |
| `get_profit_spike_alerts` | Profit milestone notifications |
| `get_hybrid_monitoring_status` | Service health, watchlist, and detected signals |
| `get_fastapi_positions` | Live position data with real-time P&L |
| `add_symbols_to_watchlist` | Add symbols to the monitoring watchlist |
| `verify_monitoring_active` | Confirm monitoring service is running |
| `get_monitoring_alerts` | Recent system and trading alerts |
| `get_active_price_triggers` | View pending, triggered, and executed price triggers |
| `ping_monitoring_service` | Health check with uptime and response time |

**Integration with this project:**

```
StockMiner (.lis file)  →  MCP Scanner  →  S/R Levels  →  Price Triggers  →  Execution  →  Monitoring
         |                      |                |               |                |              |
   sic_2834.lis     scan_day_trading    get_intraday    setup_price     place_stock    get_fastapi
                    _opportunities()    _sr_levels()    _trigger()       _order()      _positions()
```

The `.lis` files this project generates are the entry point. Every downstream tool — from scanning to execution to monitoring — operates on those same ticker symbols.

### Example: From .lis File to Volatility Rankings

The `sic_2834.lis` file this project generates feeds directly into `bb-fast-slope-ranker`, a Rust binary that ranks stocks by slope, volatility, volume surge, and trade frequency:

```bash
bb-fast-slope-ranker -l 20 -M 0 -x 300 -c 6 -f data/processed/sic_2834.lis
```

```
Rank  Symbol      Slope  Price  Trds/Min  VolSurge  VWAP%  Volatil%  Score
----  ------  ---------  -----  --------  --------  -----  --------  -----
   1  ERNA    10.918018   0.50        57      28.7   51.9      28.2   29.0
   2  OCUL     3.634825  11.16        28       1.1   23.2       3.6    1.8
   3  ZLAB     1.287441  20.50        15       1.2    9.0       3.8    1.9
   4  PHIO     4.263566   1.62        13       0.0   28.8      10.9    2.3
   5  SER     -0.268817   1.83        11       0.6    5.5      10.3    2.7
   6  ENVB     0.868878   2.22        10       4.9    9.1       9.4    5.9
   7  KZIA     1.615970   5.77         3       0.4   14.4       7.6    1.9
   8  CLYM     0.269784   5.65         3       0.4    7.6       9.1    2.2
   9  ONCY     5.784027   1.15         2       0.2   37.2       4.8    1.1
  10  NNVC    -0.165017   1.00         2       0.3    1.2      12.1    2.7
  11  IRD      1.731003   3.63         2       0.6    6.9       6.0    1.7
  12  BIVI     2.898551   1.35         1      88.9   20.9       9.5   73.0
```

**What to watch during market hours:**

- **High Trades/Min** -- active trading interest; ERNA at 57 trades/min dominates the group
- **VolSurge** -- volume spike relative to normal; BIVI at 88.9x signals an explosion in progress
- **VWAP%** -- divergence from volume-weighted average price; ERNA at 51.9% trades far above fair value
- **Volatil%** -- intraday price range; ERNA at 28.2% moved nearly a third of its price in one session
- **Score** -- composite ranking; BIVI's 73.0 and ERNA's 29.0 flag the strongest candidates

This project pre-filters the entire pharma sector (SIC 2834). The ranker identifies which names show the most tradeable volatility right now.

### Example: Chaining Tools Through Pipes

The ranker's output pipes directly into deeper analysis. Each tool reads from the previous stage and writes to the next:

```bash
# Stage 1: This project generates the .lis file
just analyze 2834

# Stage 2: Rank by momentum → filter for breakouts → detect support/resistance
bb-fast-slope-ranker -M 0 -f data/processed/sic_2834.lis -L | \
  bb-filter-bars-input -T

# Stage 3: Support/resistance on the top movers
bb-sr-cli -s PHIO,ERNA,BIVI,OCUL -m all -t 5Min -n 30

# Stage 4: Stream prices, detect anomalies, execute at support
bb-alpaca-stream-enhanced --symbols PHIO,ERNA,BIVI --mode daemon
bb-buy-daemon -s PHIO,ERNA,BIVI --wapp --pyramid 1.02
bb-sell-daemon -s PHIO,ERNA,BIVI --profit-target 0.05
```

The `-L` flag outputs a comma-separated symbol list. The next tool reads it as input. Every tool in the chain accepts the same formats: comma-separated symbols, `.lis` files, or stdin. This composability means you can build any pipeline from the same building blocks.

### Example: Catalyst Discovery on the 2834 List

Once the ranker identifies top movers, the next question is **why**. News scrapers pull real-time headlines, developments, bull/bear analysis, and earnings data for each symbol. Combined with SEC Edgar MCP tools for insider transactions, they reveal the catalyst behind each move.

Running a bulk quote scan across all 39 tickers in `sic_2834.lis` identifies abnormal activity:

```
Symbol  Price    %Chg     Volume      Vol Ratio  After-Hours  AH %Chg
ERNA    $0.32   -11.24%   13,898,530     37.1x      $0.50    +54.80%
IMUX    $0.91    +4.87%   64,413,471     24.1x      $0.92     +1.32%
RSLS    $3.92   +22.50%   13,589,255     14.4x      $3.24    -17.35%
PHIO    $1.65   +35.25%   24,202,997      6.5x      $1.62     -1.82%
ONCY    $1.06   +26.99%    4,769,751      4.2x      $1.15     +8.46%
RENB    $1.42    +0.00%      808,780      3.7x      $1.54     +8.45%
PRTG    $6.81    -2.16%      371,668      3.1x      $7.52    +10.43%
MEIP    $3.07   +10.43%    3,967,419      2.6x      $3.20     +4.23%
BIVI    $1.27   +14.41%      232,191      2.3x      $1.35     +6.30%
VRTX  $491.47    +5.69%    2,918,342      2.0x    $492.32     +0.17%
```

Deeper catalyst research reveals the **specific driver** behind each mover:

| Symbol | Vol Ratio | Catalyst |
|-------:|----------:|:---------|
| ERNA | 37.1x | After-hours surge +54.8% -- catalyst developing post-close |
| IMUX | 24.1x | **$200M oversubscribed private placement** led by BVF Partners, OrbiMed, RA Capital; new board chair from Roche; CEO search initiated |
| RSLS | 14.4x | Shareholder-approved merger with Vyome Therapeutics; asset sale to Biorad Medisys for $5.16M cash; strategic pivot to immuno-inflammatory |
| PHIO | 6.5x | **85% pathological response rate** in highest-dose cohort (PH-762 Phase 1b); 4 of 6 responders achieved complete tumor clearance; FDA toxicology study commenced |

**Every top mover has a real catalyst.** SIC classification groups stocks that share regulatory environments and competitive dynamics. When a pharma catalyst hits -- an FDA action, a clinical trial result, a financing event -- it often moves the entire group. News scrapers identify which names have the catalyst; the ranker identifies which names have the volatility; peak/trough and support/resistance tools identify where to trade them.

### Example: SEC Edgar Confirms the Catalyst

News scrapers identify what the market reacts to. SEC Edgar filings confirm it with regulatory authority -- the data companies must disclose by law.

Querying the SEC Edgar MCP tools for the top movers reveals filing clusters that precede or coincide with the price moves:

**PHIO -- 6 Form 4 insider filings on Feb 6, four days before a 51% spike:**
```
SEC EDGAR: Phio Pharmaceuticals Corp. (CIK 1533040)
  Form 4 filings in last 30 days: 6 (all filed 2026-02-06)
  8-K filing: 2026-02-10 (clinical trial results announcement)

  Timeline:
    Feb 06  →  6 Form 4 insider filings (insiders position before announcement)
    Feb 10  →  8-K filed: PH-762 Phase 1b results — 85% response rate
    Feb 10  →  Stock surges 51% on the announcement
    Feb 14  →  Stock at $1.65, up 35% on the day, 24M shares traded
```

**IMUX -- 8-K filed Feb 13, same day as $200M financing announcement:**
```
SEC EDGAR: IMMUNIC, INC. (CIK 1280776)
  8-K filing: 2026-02-13 (period of report: 2026-02-12)
  Form 4 filings in last 90 days: 0 (no insider transactions)

  Timeline:
    Feb 12  →  Board restructuring: new chair from Roche, CEO transition
    Feb 13  →  8-K filed: $200M oversubscribed private placement
    Feb 14  →  Stock at $0.91, up 4.87%, 64M shares traded (24x normal)
```

The pattern: **insider filings cluster before material events**. Six Form 4s on a single day from a micro-cap pharma company is abnormal -- it signals insiders positioning ahead of news they already know. The 8-K four days later confirms the catalyst. SEC Edgar surfaces this signal before price moves.

### The Complete Catalyst-to-Trade Pipeline

```
sic_2834.lis (39 pharma tickers)
    |
    ├─→ News scrapers (bulk scan)             →  quotes + news for all 39 tickers
    |       identifies: volume anomalies, after-hours moves, catalyst headlines
    |
    ├─→ bb-fast-slope-ranker                  →  ranks by slope, volatility, trade frequency
    |       narrows: 39 tickers → top 10 most volatile
    |
    ├─→ Catalyst research (top movers)        →  deep analysis per symbol
    |       reveals: FDA actions, trial results, financing, insider activity
    |
    ├─→ SEC Edgar MCP tools                   →  8-K filings, Form 4 insider transactions
    |       confirms: institutional conviction, material event disclosures
    |
    ├─→ bb-filter-bars + bb-sr-cli            →  Hanning filter, peak/trough, S/R levels
    |       computes: support at $X.XX, resistance at $Y.YY, z-score anomalies
    |
    └─→ bb-buy-daemon + bb-sell-daemon        →  real-time execution with WAPP protection
            executes: buys at support, sells at profit, never sells at a loss
```

This pipeline transforms a static industry list into actionable trades with identified catalysts, confirmed by regulatory filings, executed at technically-supported price levels.

## Quick Start

### Prerequisites

- **Python 3.10+**
- **[uv](https://docs.astral.sh/uv/)** package manager
- **[just](https://github.com/casey/just)** command runner
- **Alpaca Markets API account** ([sign up free](https://alpaca.markets/))

### Installation

```bash
git clone https://github.com/jjoravet/market-industry-classification.git
cd market-industry-classification

# Install production dependencies
just install

# Install dev tools (linting, testing, security scanning)
just install-dev
```

### Configuration

Set your Alpaca API credentials as environment variables:

```bash
export APCA_API_KEY_ID=your_alpaca_api_key
export APCA_API_SECRET_KEY=your_alpaca_secret_key
```

Add these to your shell profile (`~/.bashrc`, `~/.zshrc`, etc.) to persist across sessions.

### Database Setup

```bash
# Create the SIC database schema
uv run python src/database/create_sic_table_db.py

# Import SIC classification data
uv run python src/database/import_sic_data.py
```

### First Analysis

```bash
# Analyze pharmaceutical companies (SIC 2834)
just analyze 2834

# Or run directly
uv run python src/processors/process_snapshot.py -s 2834
```

## Usage

### Analyze Stocks by Industry

The primary workflow generates a list of actively-traded stocks in a specific SIC industry:

```bash
# Pharmaceuticals (SIC 2834)
just analyze 2834

# Prepackaged Software (SIC 7372)
just analyze 7372

# Electronic Computers (SIC 3571)
just analyze 3571

# With custom output path
uv run python src/processors/process_snapshot.py -s 2834 -o data/processed/pharma.lis

# With verbose logging
just analyze-verbose 2834
```

**Output** — a `.lis` file with ticker symbols ranked by market activity:
```
LLY
NVO
JNJ
ABBV
MRK
```

### Enhanced Market Analysis

The enhanced snapshot provides deep technical analysis with signal generation:

```bash
# Run enhanced analysis on a symbol list
uv run python src/processors/enhanced_snapshot.py \
    --list ~/autotrade/combined.lis \
    --min-price 5.0 \
    --min-volume 100000 \
    --sort confidence_score

# Adjust historical baseline
uv run python src/processors/enhanced_snapshot.py \
    --list symbols.lis \
    --trading-days 20 \
    --timeframe 1Day
```

**Analysis output includes:**

```
Symbol   Price  %Chg  Conf  V-Cls    Vol    Vel     VWAP.D  Trades  RelStr  Signals
------  ------  ----  ----  -------  ----   ------  ------  ------  ------  ------------------
TSLA   245.670  3.21  0.85  EXTREME  HIGH   BULLSH    0.02   15234    2.34  MOMENTUM, BREAKOUT
```

**Metrics computed:**
- Volume ratio and acceleration vs. historical baseline
- Volatility classification (LOW / NORMAL / HIGH / EXTREME)
- Price velocity and VWAP divergence
- Breakout and momentum exhaustion detection
- Confidence scoring and signal generation
- Industry-relative strength using SIC peer groups

### Market Snapshot

Generate a market snapshot for tracked companies:

```bash
just snapshot
```

### Update Data Sources

```bash
# Update company data from SEC EDGAR (run weekly/monthly)
just update-sec

# Scrape SIC codes from SEC website
uv run python src/scrapers/Edgar_sic_parser.py

# Scrape detailed SIC descriptions from OSHA (requires Selenium)
uv run python src/scrapers/SIC_data_scraper_from_OSHA.py
```

### Typical Daily Workflow

```bash
# 1. Generate industry-specific stock lists
just analyze 2834    # Pharma
just analyze 7372    # Software

# 2. Run enhanced analysis on the lists
uv run python src/processors/enhanced_snapshot.py \
    --list data/processed/sic_2834.lis \
    --min-volume 100000 \
    --sort confidence_score

# 3. Feed output to your trading system
cat data/processed/sic_2834.lis | head -20
```

## Project Structure

```
market-industry-classification/
├── src/
│   ├── core/                        # Infrastructure
│   │   ├── settings.py              # Pydantic-based configuration
│   │   ├── config.py                # Application configuration
│   │   ├── config_schema.py         # Configuration validation schemas
│   │   ├── logger.py                # Rotating file + console logging
│   │   ├── retry.py                 # Exponential backoff retry logic
│   │   └── validation.py            # Input validation and sanitization
│   ├── processors/                  # Analysis engines
│   │   ├── process_snapshot.py      # Main SIC-based analysis (entry point)
│   │   ├── snapshot.py              # Market data via Alpaca API
│   │   ├── enhanced_snapshot.py     # Enhanced analysis with signals
│   │   ├── enhanced_analysis.py     # Breakout/momentum/volume analysis
│   │   ├── enhanced_config.py       # Analysis configuration and wrappers
│   │   ├── enhanced_data.py         # Async historical data fetching
│   │   ├── enhanced_industry.py     # SIC-based industry classification
│   │   ├── enhanced_patterns.py     # Pattern recognition engine
│   │   ├── enhanced_reporting.py    # Report formatting and output
│   │   └── SEC_api_update.py        # SEC EDGAR data sync
│   ├── scrapers/                    # Data collection
│   │   ├── Edgar_sic_parser.py      # SEC SIC code table scraper
│   │   ├── SIC_data_scraper_from_OSHA.py  # OSHA descriptions (Selenium)
│   │   ├── fetch_osha_sic_info.py   # OSHA lookup utilities
│   │   ├── fetch_sec_sic_codes.py   # SEC code fetcher
│   │   ├── osha_scraper.py          # OSHA scraper implementation
│   │   ├── simple_sic_scraper.py    # Lightweight SIC scraper
│   │   └── sic_data_downloader.py   # Bulk SIC data downloader
│   ├── database/                    # Storage layer
│   │   ├── connection_manager.py    # Connection pooling + retry
│   │   ├── create_sic_table_db.py   # Schema creation
│   │   ├── import_sic_data.py       # Data import pipeline
│   │   ├── extract_sic_data.py      # SIC data queries
│   │   └── migrations.py           # Schema migrations
│   └── utils/                       # Utilities
│       ├── get_list_all_sic_codes.py
│       ├── get_full_sic_info.py
│       ├── main_page.py
│       └── tickers.py
├── data/
│   ├── raw/                         # Source CSVs from SEC/OSHA
│   ├── processed/                   # Output .lis files
│   └── cache/                       # SQLite database
├── tests/                           # Test suite (pytest)
├── scripts/                         # Shell automation scripts
├── justfile                         # Task runner (37 recipes)
├── pyproject.toml                   # Project config (black, ruff, pytest, mypy)
└── requirements.txt                 # Production dependencies
```

## Data Pipeline

```
         Data Collection                    Processing                     Output
    ┌─────────────────────┐          ┌──────────────────┐          ┌──────────────┐
    │  SEC EDGAR API      │─────────>│                  │          │              │
    │  (8000+ companies)  │          │  process_snapshot │─────────>│  .lis files  │
    │                     │          │  (SIC filtering)  │          │  (tickers)   │
    ├─────────────────────┤          │                  │          │              │
    │  SEC Website        │─────────>│                  │          └──────────────┘
    │  (SIC code list)    │          └──────────────────┘
    │                     │                  │
    ├─────────────────────┤                  │
    │  OSHA Website       │──┐               v
    │  (SIC descriptions) │  │       ┌──────────────────┐          ┌──────────────┐
    └─────────────────────┘  │       │                  │          │              │
                             └──────>│  SQLite Database  │          │  Analysis    │
    ┌─────────────────────┐  │       │  (sic_database.db)│          │  Reports     │
    │  Alpaca Markets API │──┘       │                  │          │  (console)   │
    │  (live market data) │─────────>│                  │─────────>│              │
    └─────────────────────┘          └──────────────────┘          └──────────────┘
```

## The CIK-SIC Connection

The entire system depends on one critical mapping: **CIK to SIC code**.

Every company that files with the SEC receives a **CIK (Central Index Key)** — a unique identifier the SEC assigns to each filing entity. Each CIK carries a **SIC code** — the 4-digit industry classification the company reports on its regulatory filings. The CIK is the only reliable bridge between a stock ticker and its official industry.

```
Ticker "LLY"  →  CIK 0000059478  →  SIC 2834  →  "Pharmaceutical Preparations"
```

Without this chain, you cannot reliably classify a company by industry. Third-party sector labels (Yahoo Finance, Google Finance, Bloomberg) use proprietary classification systems that differ from each other and change without notice. The SEC's SIC assignment is **regulatory, standardized, and public** — companies self-report it on every filing, and the SEC verifies it.

This project automates the entire chain: it pulls CIK-to-SIC mappings from SEC EDGAR for 8,000+ companies, enriches the SIC codes with descriptions from SEC and OSHA, and then uses the mapping to group stocks by precise industry for real-time market analysis.

**Why CIK matters:**
- A ticker can change (company rebrand, merger) but the CIK never changes
- Multiple tickers can share the same CIK (different share classes)
- The CIK is the lookup key for all SEC filings — 10-K, 10-Q, 8-K, Form 4
- Only through the CIK can you trace a ticker to its authoritative SIC classification

## The Data Ecosystem: What CIK and SIC Unlock

The CIK and SIC code do more than classify stocks. Each unlocks vast government datasets. Because this project already maps Ticker to CIK to SIC, you can filter every dataset below by company, by industry, or by both.

### What CIK Unlocks (Company-Level Data)

The CIK is the master key to everything the SEC knows about a company. The free [EDGAR API](https://www.sec.gov/search-filings/edgar-application-programming-interfaces) exposes all of it without authentication:

| Data Category | Filing Type | What You Get |
|--------------:|:------------|:-------------|
| Financial statements | 10-K, 10-Q | Revenue, earnings, margins, and balance sheet data structured via the XBRL Company Facts API |
| Material events | 8-K | Acquisitions, executive changes, earnings warnings, and regulatory actions |
| Insider transactions | Form 3, 4, 5 | Every purchase and sale by officers, directors, and 10% owners |
| Institutional ownership | 13-F | Quarterly holdings of every hedge fund and mutual fund |
| Beneficial ownership | Schedule 13D/13G | Activist investors accumulating positions of 5% or more |
| Executive compensation | DEF 14A (proxy) | CEO pay, stock grants, and bonus structures |
| IPO and offering documents | S-1, S-3 | New share issuances and secondary offerings |
| Auditor information | 10-K | Which firm audits the company and any going-concern warnings |
| Subsidiaries | Exhibit 21 | Full list of subsidiary entities |

Each of these data sources accepts CIK as its query key. Since this project maps Ticker to CIK to SIC, you can filter any filing type by industry.

### What SIC Unlocks (Industry-Level Data)

The SIC code indexes government economic data across multiple federal agencies:

| Agency | Data Available | Source |
|-------:|:---------------|:-------|
| OSHA | Workplace injury rates, inspection history, and violation records by industry | [osha.gov/data](https://www.osha.gov/data) |
| BLS | Employment counts, wage data, and productivity statistics by industry | [bls.gov](https://www.bls.gov) |
| Census Bureau | Revenue, payroll, and number of establishments by industry | [census.gov](https://www.census.gov) |
| EPA | Emissions data and environmental compliance by industry | [epa.gov](https://www.epa.gov) |
| IRS | Tax statistics, average margins, and deduction patterns by industry | [irs.gov](https://www.irs.gov) |
| Federal contracts | Government spending by industry | [usaspending.gov](https://www.usaspending.gov) |
| Import/Export | Trade data by industry via Census and ITC | [usitc.gov](https://www.usitc.gov) |
| NAICS crosswalk | SIC-to-NAICS mapping for accessing modern statistical datasets | [census.gov](https://www.census.gov) |

Most federal agencies transitioned from SIC to NAICS, but SIC-to-NAICS crosswalk tables exist, and the SEC still assigns SIC codes. This project's SIC database bridges to NAICS-based datasets through the crosswalk.

### Combined Power: CIK + SIC Together

The greatest value emerges when you combine company-level data (via CIK) with industry-level data (via SIC):

- **Fundamental screening by industry** -- Pull XBRL financial data for every company in SIC 2834 and compare margins, revenue growth, and debt levels within the peer group. Identify undervalued names relative to industry averages.
- **Insider sentiment by sector** -- Aggregate Form 4 insider purchases and sales across an entire SIC group. When insiders at ten pharma companies all buy while the sector declines, that is a high-conviction contrarian signal.
- **Institutional flow tracking** -- Use 13-F filings to see which SIC groups hedge funds accumulate or dump. Institutional flows lead price by one to two quarters.
- **Regulatory risk assessment** -- Cross-reference OSHA violation rates and EPA compliance data with SIC groups to gauge regulatory risk before enforcement actions strike.
- **Government spending exposure** -- Identify which SIC groups receive the most federal contract dollars, and track spending changes that create sector tailwinds or headwinds.
- **Earnings quality comparison** -- Compare XBRL financial metrics across all companies in a SIC group to flag outliers with suspiciously high margins or unusual accounting patterns.

## Why a Local Database

The database transforms raw scraped data into a queryable classification system that operates in real time. Without it, every analysis run would re-scrape SEC and OSHA, re-parse CSVs, and rebuild the Ticker-to-CIK-to-SIC mapping from scratch — a process that takes minutes and hits API rate limits. With it, the lookup takes milliseconds.

**The database solves three problems:**

**1. Unification.** SEC EDGAR provides CIK-to-ticker mappings. The SEC website publishes SIC code names. OSHA hosts detailed industry descriptions and examples. These three sources use different formats, schemas, and update cadences. The database joins them into a single table where one query returns everything: ticker, CIK, SIC code, industry name, division, group, description, and examples.

**2. Speed.** Real-time market analysis cannot wait for HTTP requests to three government websites. SQLite with WAL mode and connection pooling serves concurrent reads in under a millisecond. The anomaly detection layer queries the database hundreds of times per scan — once for each symbol — and the entire scan completes in seconds.

**3. Reliability.** Government APIs go down. Websites change their HTML structure. Rate limits throttle repeated requests. The local database decouples analysis from data collection. You scrape once (or periodically), store the results, and analyze at will -- regardless of external availability.

**The database tools** handle the lifecycle:
- `create_sic_table_db.py` builds the schema with indexes optimized for SIC, ticker, and CIK lookups
- `import_sic_data.py` ingests scraped data from CSV files into the normalized schema
- `extract_sic_data.py` exposes query functions for downstream processors
- `connection_manager.py` manages connection pooling, retry logic, and WAL mode
- `migrations.py` evolves the schema as you add new data sources

## Database Schema

**SQLite database:** `data/cache/sic_database.db`

**`sic_codes`** — Industry classifications from SEC and OSHA:
| Column | Type | Description |
|--------|:-----|:------------|
| sic_code | TEXT (PK) | 4-digit SIC code |
| sic_name | TEXT | Industry name |
| group_code | INTEGER | SIC group number |
| group_name | TEXT | SIC group name |
| division_code | TEXT | SIC division letter |
| division_name | TEXT | SIC division name |
| sic_description | TEXT | Detailed industry description |
| sic_examples | TEXT | Example businesses |

**`companies`** — SEC-registered companies:
| Column | Type | Description |
|--------|:-----|:------------|
| cik | TEXT (UNIQUE) | SEC Central Index Key |
| company_name | TEXT | Official company name |
| ticker | TEXT | Stock ticker symbol |
| sic_code | INTEGER (FK) | Industry classification |
| exchange | TEXT | Listed exchange |

## Common SIC Codes

| SIC Code | Industry | Example Companies |
|---------:|:---------|:------------------|
| 2834 | Pharmaceutical Preparations | LLY, JNJ, MRK |
| 7372 | Prepackaged Software | MSFT, ORCL, ADBE |
| 6199 | Finance Services | V, MA, PYPL |
| 3571 | Electronic Computers | AAPL, HPQ, DELL |
| 4841 | Cable and Pay Television | CMCSA, CHTR |
| 3674 | Semiconductors | NVDA, AMD, INTC |
| 5912 | Drug Stores | WBA, CVS |

SIC codes follow a hierarchy: Division (letter) > Group (2-digit) > Industry (4-digit).

## External APIs

### SEC EDGAR API
- **Endpoint:** `https://data.sec.gov/submissions/`
- **Rate limit:** 10 requests/second
- **Auth:** User-Agent header required
- **Data:** CIK numbers, company names, tickers, SIC codes, exchanges

### Alpaca Markets API
- **Endpoint:** `https://data.alpaca.markets`
- **Auth:** API key + secret via environment variables
- **Data:** Real-time snapshots, historical bars, trades, quotes
- **Docs:** [docs.alpaca.markets](https://docs.alpaca.markets/)

### OSHA Website
- **Method:** Selenium browser automation
- **Rate limit:** 1-second delay between requests
- **Data:** Detailed SIC descriptions, examples, division/group structure

## Development

### Just Recipes

`just` provides all development commands:

```bash
just                  # List all available recipes

# Code quality
just fmt              # Format with black + isort
just lint             # Lint with ruff (strict) + flake8
just typecheck        # Run mypy type checking

# Testing
just test             # Run all tests with coverage
just test-fast        # Skip slow tests
just test-unit        # Unit tests only

# Analysis
just security         # Bandit security scan
just dead-code        # Vulture dead code detection (60% confidence)
just complexity       # Radon cyclomatic complexity
just maintainability  # Radon maintainability index
just duplicates       # Pylint duplicate code detection
just docs-coverage    # Docstring coverage report

# Pipelines
just ci               # Full CI: fmt, lint, typecheck, test, security, dead-code, audit-deps
just audit            # Full audit: security, deps, dead-code, duplicates, SRP, complexity, docs
```

### Running Tests

```bash
just test                        # All tests with coverage
just test-unit                   # Unit tests only
just test-file tests/test_core_validation.py  # Specific file
```

### Code Quality Standards

The project enforces these quality gates:

| Metric | Standard | Tool |
|--------|:---------|:-----|
| Security | 0 findings | bandit |
| Vulnerabilities | 0 known | pip-audit |
| Dead code | 0 findings at 60% confidence | vulture |
| Complexity | All functions A or B grade | radon cc |
| Maintainability | All modules A grade | radon mi / xenon |
| Docs coverage | 96%+ (Excellent) | docstr-coverage |
| Formatting | black + isort | ruff check |
| Tests | 24 passing | pytest |

## Troubleshooting

**Missing API credentials:**
```
Error: APCA_API_KEY_ID environment variable not set
```
Set `APCA_API_KEY_ID` and `APCA_API_SECRET_KEY` as environment variables (not `.env` files).

**Database locked:**
```
Error: database is locked
```
Close other connections or enable connection pooling in settings.

**Missing input files:**
```
FileNotFoundError: Required input file not found: sec_data_complete_*.csv
```
Run `just update-sec` to fetch company data from SEC EDGAR.

**Debug mode:**
```bash
just analyze-verbose 2834
# or
LOG_LEVEL=DEBUG uv run python src/processors/process_snapshot.py -s 2834
```

## Empirical Foundations

Observable market phenomena, validated by decades of academic research, underpin this project. These are measurable, repeatable patterns that explain why industry-level classification produces trading edge.

### 1. Stocks in the Same Industry Move Together

Stocks sharing a 4-digit SIC code exhibit return correlations of **0.4 to 0.7**, compared to 0.2-0.4 for random pairs. Industry factors explain **20-30% of individual stock return variance** beyond market-wide factors. This co-movement peaks among large-cap stocks at the 4-digit classification level — finer granularity yields diminishing returns, coarser granularity dilutes the signal ([Bhojraj, Lee & Oler, 2003](https://www.researchgate.net/publication/263079889_An_intra-_and_inter-industry_evaluation_of_three_classification_schemes_common_in_capital_market_research)).

**Why it matters:** When this project flags anomalous volume across a SIC group, the co-movement reflects shared regulatory environments, input costs, demand drivers, and competitive dynamics. A move hitting 30 of 40 stocks in SIC 2834 is structural.

### 2. Industry Momentum Is the Dominant Momentum Factor

[Moskowitz & Grinblatt (1999)](https://www.aqr.com/Insights/Research/Journal-Article/Do-Industries-Explain-Momentum), published in *The Journal of Finance*, demonstrated that **industry momentum — not individual stock momentum — drives all momentum profits**:

- Buying winning industries and selling losing industries generated **0.43% to 0.53% per month** (5-6% annualized)
- Individual stock momentum strategies lost most of their profitability after controlling for industry momentum
- The effect survived controls for size, book-to-market, individual momentum, and microstructure effects
- [MSCI confirmed](https://www.msci.com/research-and-insights/blog-post/understanding-the-industry-momentum-factor) the effect holds across international markets

**Why it matters:** When a SIC group trends, the trend persists. The project's confidence scoring and momentum sustainability metrics implement this academically-proven factor at the correct granularity level.

### 3. Earnings Surprises Propagate Within Industries

[Research on intra-industry information transfer](https://www.sciencedirect.com/science/article/abs/pii/S1057521917300212) shows that earnings surprises in early-reporting companies **positively predict surprises in later reporters within the same industry**. Financial contagion drives large cash flow co-movements within industries, and investors systematically underreact to this cross-company signal.

**Why it matters:** Companies in the same SIC code report earnings in the same 2-3 week window. When the first three pharma companies beat estimates, the remaining 40+ in SIC 2834 are statistically likely to beat as well — but the market has yet to price this in. The project identifies which names in the group have yet to move.

### 4. Sector Dispersion Predicts Strategy Returns

[NASDAQ research](https://indexes.nasdaqomx.com/docs/DWANQFF%20Research.pdf) found that sector-selection strategies generate the most excess return when **dispersion between best and worst sectors is wide** and **correlation among sectors is low**. When sectors diverge from each other, choosing the right sector matters most.

**Why it matters:** The project measures exactly this — which SIC groups outperform, which underperform, and how wide the gap is. During high-dispersion regimes, this information is most valuable.

### 5. Correlation Strength Varies by Catalyst Type

Intra-industry correlation depends on the catalyst:

| Catalyst Type | Intra-SIC Correlation | Duration | Example |
|:--------------|----------------------:|:---------|:--------|
| Regulatory/legislative | 0.7 - 0.9 | Multi-week | FDA rule change hits all of SIC 2834 |
| Earnings season cluster | 0.5 - 0.7 | 2-3 weeks | First reporters set tone for SIC group |
| Macro/interest rates | 0.4 - 0.6 | Days to weeks | Rate hike affects all of SIC 6020 (banks) |
| M&A activity | 0.3 - 0.5 | Days | Acquisition raises takeout premium for SIC peers |
| Idiosyncratic event | 0.1 - 0.3 | Hours | One company's trial failure — limited contagion |

**Why it matters:** The project's signal is most valuable for regulatory and earnings catalysts, where intra-SIC correlation is highest and the group move is most predictable. An "EXTREME volume" flag across SIC 3674 during a CHIPS Act announcement is a 0.85+ correlation event — nearly the entire group moves in the same direction.

## Why Sector Anomaly Detection Matters

Most stock screeners show what individual stocks do. This project shows what **entire industries** do — and that distinction creates trading edge.

### Classification + Anomaly Detection = Signal

These are two halves of one system:

- **Classification alone** (mapping companies to SIC codes) is a static database. No signal.
- **Anomaly detection alone** (spotting unusual volume/price) is noise. A single stock spiking could mean anything.
- **Together**, they answer the only question that matters: *"Is this move structural or idiosyncratic?"*

One pharma stock spikes on volume — that could mean anything. Thirty pharma stocks (SIC 2834) spike simultaneously — that is a sector-wide catalyst, and you can act on it.

### The Timing Edge

Catalysts propagate through the market in a predictable sequence:

```
Catalyst occurs (e.g., FDA guidance change)
        |
  T+0 min    Institutional desks learn, position in SIC 2834
        |
  T+5 min    Volume anomaly appears across the SIC group        <-- THIS SYSTEM
        |
  T+30 min   Bloomberg/Reuters publish the headline
        |
  T+1 hour   Broad sector ETFs (XLV) start moving
        |
  T+2 hours  Retail traders see it on CNBC/social media
        |
  T+1 day    Move is fully priced in
```

SIC-level anomaly detection puts you at T+5 minutes instead of T+2 hours.

### Why SIC Granularity Beats Broad Sectors

| Approach | Granularity | Problem |
|:---------|:------------|:--------|
| GICS (11 sectors) | "Healthcare" | Pharma, biotech, devices, and hospitals lumped together |
| GICS (24 groups) | "Pharma & Biotech" | Still mixes drug makers with biotech startups |
| **SIC (400+ codes)** | **"2834: Pharmaceutical Preparations"** | **Exact industry, clean signal** |

An FDA drug pricing announcement hits SIC 2834 hard but barely touches SIC 3841 (Surgical Instruments). Under GICS, both fall under "Healthcare," and the signal gets diluted.

### Trading Applications

**Catalyst detection** — When 30+ stocks in a SIC group show abnormal volume simultaneously, a sector-wide catalyst is in play. You detect it before headlines appear.

**Sector rotation** — When defensive SIC groups (Utilities 4911, Pharma 2834) strengthen while cyclical groups (Semiconductors 3674, Banks 6020) weaken, an economic shift is coming — typically 4-8 weeks before it becomes obvious.

**Earnings cluster momentum** — Companies in the same SIC code report earnings in the same 2-3 week window. Early reporters set expectations for the rest. Buy laggard names after bellwethers beat.

**Pair trading** — Stocks in the same SIC code face identical regulatory, supply, and demand environments. When one diverges from the group, it tends to revert.

**Breadth confirmation** — A breakout in one stock is unreliable. A breakout across 15 of 80 stocks in the same SIC group carries high conviction.

## Roadmap: News Intelligence Layer

The system currently answers "WHAT is happening" (anomalous activity in a SIC group) but not "WHY." News intelligence closes that loop — transforming detection into explanation, and explanation into high-conviction trades.

### The Missing Layer

```
Current:    Anomaly in SIC 2834  →  ???                →  Guess at trade
With news:  Anomaly in SIC 2834  →  "FDA pricing rule" →  Informed trade
```

### Architecture

News intelligence layers onto the existing pipeline as a third stage:

```
Layer 1: CLASSIFICATION (exists)
    SIC database  →  company-to-industry mapping

Layer 2: ANOMALY DETECTION (exists)
    Alpaca API  →  volume/volatility/momentum signals by SIC group

Layer 3: NEWS INTELLIGENCE (planned)
    Trigger: Anomaly detected in SIC group
        |
        |-->  SEC 8-K filings for that SIC code
        |     (What material events were just disclosed?)
        |
        |-->  Form 4 insider transactions
        |     (Are insiders buying or selling across the group?)
        |
        |-->  AI-powered news summarization
        |     (What's the headline catalyst?)
        |
        |-->  Sector-specific RSS feeds
              (FDA.gov, EIA.gov, FederalReserve.gov, etc.)

    Output: Catalyst classification
        REGULATORY  →  large position, multi-day hold
        EARNINGS    →  moderate position, hold through cluster
        INSIDER     →  small position, multi-week hold
        M&A         →  evaluate acquirer vs. target dynamics
        MACRO       →  broad rotation, adjust portfolio tilt
        UNKNOWN     →  no trade (can't assess risk)
```

### Phase 1: SEC Filing Integration (Near-Term)

The project already queries SEC EDGAR for company data. The same API serves 8-K filings and Form 4 insider trades — the highest-signal news sources, because companies must disclose material events promptly by law.

**8-K filing clusters by SIC code** — When multiple companies in SIC 2834 file 8-Ks on the same day, an industry-wide event has occurred. Key 8-K item types:
- Item 1.01: Material agreements (partnerships, licensing deals)
- Item 2.02: Results of operations (earnings pre-announcements)
- Item 7.01: Regulation FD disclosure (guidance changes)
- Item 8.01: Other events (FDA actions, regulatory changes)

**Insider transaction clustering** — When insiders across an entire SIC group buy simultaneously, they collectively know something the market does not. One insider buying is noise. Ten insiders across the same SIC code buying in the same week is a leading indicator.

### Phase 2: Sector-Specific News Feeds (Medium-Term)

The classification system enables targeted scraping — monitor only the authoritative sources relevant to each SIC group:

| SIC Group | Sources | Catalyst Type |
|:----------|:--------|:--------------|
| 2834 Pharma | FDA.gov, ClinicalTrials.gov | Drug approvals, trial results, pricing rules |
| 3674 Semiconductors | Commerce.gov, CHIPS Act updates | Export controls, subsidies, fab construction |
| 6020 Banking | FederalReserve.gov, FDIC.gov | Rate decisions, stress tests, bank failures |
| 1311 Oil & Gas | EIA.gov, OPEC announcements | Inventory reports, production cuts, sanctions |
| 4911 Utilities | FERC.gov, state PUC filings | Rate case approvals, renewable mandates |
| 7372 Software | Earnings-driven (no single source) | Earnings cluster, M&A announcements |

Without SIC codes, you would monitor all news for 8,000+ companies. With SIC codes, you monitor 2-3 authoritative sources per sector and activate the lookup only when an anomaly triggers.

### Phase 3: AI-Powered Catalyst Classification (Longer-Term)

Feed news headlines and SIC context into an LLM to classify catalyst type, estimate duration, and identify affected sub-sectors:

```
Input:  "FDA approves new Medicare drug negotiation framework"
        SIC: 2834 (Pharmaceutical Preparations)
        Anomaly: Volume 3x normal, price -2.1% across group

Output: Catalyst: REGULATORY
        Direction: NEGATIVE (pricing pressure on branded drugs)
        Duration: MULTI-WEEK (policy implementation timeline)
        Affected: SIC 2834 large-cap branded pharma
        Opportunity: SIC 2836 (Biological Products) may benefit from biosimilar demand
```

This transforms the system from "something unusual is happening in pharma" to "here is exactly what is happening, who it affects, and how long it will last."

## Disclaimer

**This project is for educational and informational purposes only. It does not constitute investment advice, trading advice, financial advice, or any other kind of professional advice.**

The author is not a registered investment advisor, broker-dealer, or financial planner. Nothing in this repository — including source code, documentation, example output, and performance data — should be construed as a recommendation to buy, sell, or hold any security or financial instrument.

**Past performance is not indicative of future results.** Trading results presented in this document reflect historical performance under specific market conditions and are not a guarantee, promise, or prediction of future returns. Markets change. Strategies that performed well in the past may produce losses in the future.

**Trading involves substantial risk of loss.** Trading volatile, low-priced securities carries a high degree of risk and is not suitable for all investors. You may lose some or all of your invested capital. You should not trade with money you cannot afford to lose. Before making any trading or investment decision, consult a licensed financial advisor who can evaluate your personal financial situation, risk tolerance, and investment objectives.

**This software is provided "as is," without warranty of any kind, express or implied**, including but not limited to the warranties of merchantability, fitness for a particular purpose, and noninfringement. In no event shall the author or copyright holder be liable for any claim, damages, or other liability — whether in an action of contract, tort, or otherwise — arising from, out of, or in connection with the software or the use or other dealings in the software.

**By using this software, you acknowledge that:**

- You are solely responsible for your own trading and investment decisions
- You have read and understand the risks involved in trading securities
- You will not hold the author liable for any financial losses resulting from the use of this software
- Any trading you conduct based on information from this project is done entirely at your own risk

## License

MIT License. See [LICENSE](LICENSE) for details.

## Author

JJ Oravetz (jjoravet@gmail.com)
