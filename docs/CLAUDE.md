# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Market Industry Classification is a financial data processing system that uses SIC (Standard Industrial Classification) and CIK (Central Index Key) classifications to analyze stock market data by industry sectors. The system collects data from SEC EDGAR and OSHA sources, processes it into structured formats, and generates industry-specific stock analysis reports.

## Common Commands

### Environment Setup
```bash
# Required environment variables for Alpaca API integration
export APCA_API_KEY_ID="your_alpaca_api_key"
export APCA_API_SECRET_KEY="your_alpaca_secret_key"
```

### Core Analysis Commands
```bash
# Run stock analysis for a specific SIC code
python src/processors/process_snapshot.py -s 2834 -o data/processed/sic_2834.lis -i data/raw/

# Use shell script wrapper (recommended for production)
./scripts/process_snapshot.sh -s 2834 -o data/processed/sic_2834.lis

# Generate market snapshot
python src/processors/snapshot.py

# Update company data from SEC
python src/processors/SEC_api_update.py
```

### Data Collection and Maintenance
```bash
# Scrape SIC codes from SEC
python src/scrapers/Edgar_sic_parser.py

# Collect SIC descriptions from OSHA
python src/scrapers/SIC_data_scraper_from_OSHA.py

# Import SIC data into database
python src/database/import_sic_data.py

# Create/update SIC database
python src/database/create_sic_table_db.py
```

### Testing
```bash
# Run unit tests with pytest
python -m pytest tests/test.py
python -m pytest tests/test_v1.py tests/test_v2.py

# Run individual test scripts
python tests/edgar_search_test.py
python tests/edgar_search_test_v2.py

# Basic integration test
./scripts/test.sh
```

## Architecture Overview

### Data Pipeline Flow
```
SEC/OSHA Sources → Data Collection → Processing → Storage → Analysis → Reports
```

### Core Components

**Data Collection Layer:**
- `Edgar_sic_parser.py` - SEC HTML table scraping
- `SIC_data_scraper_from_OSHA.py` - OSHA data collection with browser automation
- `SEC_api_update.py` - Async company information updates from SEC EDGAR API

**Data Processing Layer:**
- `process_snapshot.py` - Main analysis engine with `SnapshotProcessor` class
- `snapshot.py` - Core market data functionality using Alpaca API
- `SEC_Ticker_Matching.py` - Company-ticker symbol matching
- `import_sic_data.py` - Data standardization and import

**Storage Layer:**
- `sic_database.db` - SQLite database for SIC classifications
- `input/` directory - Source data files (SEC data, SIC codes)
- `output/` directory - Generated analysis results (.lis files)
- `logs/` directory - Process logging and error tracking

**Analysis and Reporting:**
- Industry-specific stock grouping by SIC codes
- Market snapshot generation with sector performance metrics
- Report generation in various formats (CSV, JSON, .lis files)

### Key Data Files
- `compiled_sic_manual.csv` - Master SIC classification data
- `updated_SEC_company_info.csv` - Company metadata cache
- `sic_codes_unified.json` - Unified SIC code database
- `input/sec_data_complete_*.csv` - SEC company data snapshots
- `input/sic_code_list_from_sec.txt` - Official SEC SIC code list

### Dependencies and External APIs
- **SEC EDGAR API** - Company CIK/SIC data (`https://data.sec.gov/submissions/`)
- **Alpaca Markets API** - Real-time stock market data (`https://data.alpaca.markets`)
- **OSHA Website** - SIC code descriptions (web scraping)
- **Python Libraries**: pandas, numpy, aiohttp, requests, BeautifulSoup, sqlite3

### Asynchronous Processing Patterns
The codebase uses async/await patterns for efficient API interactions:
- `SEC_api_update.py` implements concurrent SEC API calls with rate limiting
- Checkpoint/resume functionality for long-running data collection processes
- Batch processing with configurable retry logic and exponential backoff

### Testing Strategy
- Unit tests for individual modules (`test.py`, `test_v*.py`)
- Integration tests for SEC API functionality (`edgar_search_test*.py`)
- Shell script automation for end-to-end workflow testing (`test.sh`)
- Comprehensive logging for debugging and process monitoring

### Shell Script Automation
- `process_snapshot.sh` - Production-ready wrapper with error handling and logging
- `process_stock_list.sh` - Batch processing for multiple stock lists
- `git_update.sh` - Version control automation
- All scripts include usage documentation and error checking
