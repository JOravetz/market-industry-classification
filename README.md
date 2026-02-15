# JJO Industry Classification System

[![Python 3.8+](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Code style: black](https://img.shields.io/badge/code%20style-black-000000.svg)](https://github.com/psf/black)

A **professional-grade** data processing and analysis system that uses **SIC (Standard Industrial Classification)** and **CIK (Central Index Key)** classifications to analyze stock market data by industry sectors. This system enables sector-based financial analysis by matching company ticker symbols to their official SEC industry classifications.

## 🎯 Purpose & Why It's Important

### Core Value Proposition
- **Industry-Based Stock Analysis**: Group and analyze stocks by official SEC industry classifications
- **Regulatory Compliance**: Use official SEC SIC codes for financial analysis and reporting
- **Sector Research**: Generate detailed snapshots of specific industry sectors for investment research
- **Data Synchronization**: Maintain up-to-date database of SIC codes and company classifications from authoritative sources

### Key Business Applications
1. **Investment Research**: Analyze stock performance grouped by industry sectors
2. **Portfolio Management**: Create sector-balanced investment strategies
3. **Risk Assessment**: Understand industry-specific risk patterns and correlations
4. **Regulatory Reporting**: Use official classifications for compliance and reporting
5. **Market Analysis**: Track sector trends and identify emerging industry opportunities

## 🚀 Quick Start

### Prerequisites
- **Python 3.8+** (recommended: Python 3.9 or higher)
- **Git** for version control
- **Internet connection** for SEC/OSHA data collection
- **Alpaca Markets API Account** (for real-time stock data)

### 1. Installation

```bash
# Clone the repository
git clone <repository-url>
cd JJO_Industry_Classification

# Create and activate virtual environment (recommended)
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# For development (optional but recommended)
pip install -r requirements-dev.txt
pre-commit install
```

### 2. Environment Configuration

```bash
# Copy the environment template
cp .env.example .env

# Edit with your configuration
nano .env  # or use your preferred editor
```

**Required Configuration** (edit `.env` file):
```env
# Alpaca API credentials (required for market data)
APCA_API_KEY_ID=your_alpaca_api_key_here
APCA_API_SECRET_KEY=your_alpaca_secret_key_here

# Optional: Customize paths and settings
DEFAULT_INPUT_DIR=data/raw
DEFAULT_OUTPUT_DIR=data/processed
LOG_LEVEL=INFO
```

### 3. Database Setup

```bash
# Initialize the SIC database
python src/database/create_sic_table_db.py

# Import SIC classification data
python src/database/import_sic_data.py
```

### 4. First Analysis

```bash
# Analyze pharmaceutical companies (SIC 2834)
python src/processors/process_snapshot.py -s 2834

# Or use the convenient shell script
./scripts/process_snapshot.sh -s 2834
```

## 📖 Comprehensive Usage Guide

### Basic Stock Analysis

```bash
# Analyze different industries
python src/processors/process_snapshot.py -s 2834  # Pharmaceuticals
python src/processors/process_snapshot.py -s 7372  # Software
python src/processors/process_snapshot.py -s 3571  # Computer Hardware

# Custom input/output paths
python src/processors/process_snapshot.py \
    -s 2834 \
    -i data/raw \
    -o data/processed/pharma_analysis.lis

# Verbose output for debugging
python src/processors/process_snapshot.py -s 2834 --verbose
```

### Data Collection and Maintenance

```bash
# Update company data from SEC EDGAR API
python src/processors/SEC_api_update.py

# Scrape latest SIC codes from SEC website
python src/scrapers/Edgar_sic_parser.py

# Collect SIC descriptions from OSHA (requires browser automation)
python src/scrapers/SIC_data_scraper_from_OSHA.py

# Generate market snapshot for all tracked companies
python src/processors/snapshot.py
```

### Advanced Database Operations

```bash
# Create fresh SIC database
python src/database/create_sic_table_db.py

# Import new SIC data
python src/database/import_sic_data.py

# Extract specific data (custom scripts)
python src/utils/get_list_all_sic_codes.py
```

## 🏗️ Professional Architecture

### Enhanced Project Structure

```
JJO_Industry_Classification/
├── src/
│   ├── core/                   # 🆕 Professional core infrastructure
│   │   ├── settings.py         # Centralized configuration management
│   │   ├── logger.py           # Advanced logging with rotation
│   │   ├── retry.py            # Retry mechanisms & circuit breaker
│   │   └── validation.py       # Input validation & sanitization
│   ├── scrapers/               # Data collection modules
│   │   ├── base.py             # 🆕 Abstract scraper framework
│   │   ├── Edgar_sic_parser.py # SEC HTML table scraping
│   │   └── SIC_data_scraper_from_OSHA.py # OSHA data collection
│   ├── processors/             # Core analysis engines
│   │   ├── process_snapshot.py # 🔄 Enhanced main analysis engine
│   │   ├── snapshot.py         # Market data functionality
│   │   └── SEC_api_update.py   # Async SEC updates
│   ├── database/               # Database operations
│   │   ├── connection_manager.py # 🔄 Enhanced with connection pooling
│   │   ├── create_sic_table_db.py
│   │   └── import_sic_data.py
│   └── utils/                  # Utility functions
├── data/
│   ├── raw/                    # Source data files
│   ├── processed/              # Analysis results (.lis files)
│   └── cache/                  # Database files and temp storage
├── tests/                      # 🆕 Comprehensive test suite
│   └── test_core_validation.py # Unit tests for core functionality
├── scripts/                    # Automation scripts
├── logs/                       # 🆕 Structured log files
├── .env.example               # 🆕 Environment configuration template
├── requirements-dev.txt       # 🆕 Development dependencies
├── pyproject.toml            # 🆕 Modern Python project config
├── .pre-commit-config.yaml   # 🆕 Code quality automation
└── IMPROVEMENTS.md           # 🆕 Detailed improvement documentation
```

🆕 = **New professional features**  
🔄 = **Enhanced existing functionality**

## 💡 Code Examples

### Using the Enhanced SnapshotProcessor

```python
from src.processors.process_snapshot import SnapshotProcessor
from src.core.logger import get_logger

# Initialize with validation and professional logging
logger = get_logger(__name__)

try:
    processor = SnapshotProcessor(
        sic="2834",                           # Pharmaceutical preparations
        input_dir="data/raw/",
        output_file="data/processed/pharma.lis"
    )
    
    # Run analysis with comprehensive error handling
    processor.process()
    
    logger.info("Analysis completed successfully")
    
except ValueError as e:
    logger.error(f"Invalid configuration: {e}")
except FileNotFoundError as e:
    logger.error(f"Required file missing: {e}")
except Exception as e:
    logger.error(f"Unexpected error: {e}")
```

### Working with Enhanced Configuration

```python
from src.core.settings import get_settings, get_api_config

# Get all settings
settings = get_settings()
print(f"Running in {settings.environment} environment")

# Get specific configuration sections
api_config = get_api_config()
alpaca_key = api_config.alpaca_api_key_id
```

### Using Advanced Validation

```python
from src.core.validation import create_company_validator, ValidationError

# Create validator for company data
validator = create_company_validator()

company_data = {
    "cik": "123456",
    "company_name": "Apple Inc.",
    "ticker": "AAPL",
    "sic_code": "3571"
}

try:
    # Validate and sanitize data
    clean_data = validator.validate(company_data)
    print(f"Validated: {clean_data}")
except ValidationError as e:
    print(f"Validation failed: {e}")
```

### Database Operations with Connection Pooling

```python
from src.database.connection_manager import get_connection_manager

# Use enhanced database manager
with get_connection_manager() as db_manager:
    # Execute query with automatic retry
    results = db_manager.execute_query(
        "SELECT company_name, ticker, sic_code FROM companies WHERE sic_code = ?",
        ("2834",)
    )
    
    for company_name, ticker, sic_code in results:
        print(f"{company_name} ({ticker}): {sic_code}")
    
    # Get connection statistics
    stats = db_manager.get_stats()
    print(f"Active connections: {stats.active_connections}")
```

## 🧪 Testing & Quality Assurance

### Running Tests

```bash
# Run all tests
pytest

# Run with coverage report
pytest --cov=src --cov-report=html

# Run specific test categories
pytest -m unit           # Unit tests only
pytest -m integration    # Integration tests only
pytest tests/test_core_validation.py  # Specific test file
```

### Code Quality Checks

```bash
# Format code automatically
black src/ tests/

# Sort imports
isort src/ tests/

# Lint code
flake8 src/ tests/

# Type checking
mypy src/

# Security scanning
bandit -r src/

# Run all quality checks
pre-commit run --all-files
```

## 🔧 Advanced Configuration

### Environment Variables

```env
# API Configuration
APCA_API_KEY_ID=your_alpaca_api_key
APCA_API_SECRET_KEY=your_alpaca_secret_key
ALPACA_BASE_URL=https://data.alpaca.markets
SEC_USER_AGENT=Your Company Name (your.email@example.com)
SEC_RATE_LIMIT=10

# Database Configuration
SIC_DATABASE_PATH=data/cache/sic_database.db
DB_CONNECTION_TIMEOUT=30
DB_ENABLE_POOLING=true
DB_POOL_SIZE=5

# Processing Configuration
DEFAULT_INPUT_DIR=data/raw
DEFAULT_OUTPUT_DIR=data/processed
PROCESSING_BATCH_SIZE=100
MAX_RETRIES=3
RETRY_DELAY=1.0

# Logging Configuration
LOG_LEVEL=INFO
LOG_DIR=logs
ENABLE_FILE_LOGGING=true
LOG_RETENTION_DAYS=30

# Feature Flags
ENABLE_ASYNC_PROCESSING=true
ENABLE_CACHING=true
CACHE_TTL=3600
```

### Performance Tuning

```python
# Custom configuration for high-volume processing
from src.core.settings import Settings

settings = Settings(
    processing=ProcessingSettings(
        batch_size=500,           # Larger batches
        max_retries=5,           # More resilient
        retry_delay=0.5          # Faster retries
    ),
    database=DatabaseSettings(
        pool_size=10,            # More connections
        enable_connection_pooling=True
    ),
    logging=LoggingSettings(
        log_level="WARNING",     # Less verbose
        enable_file_logging=True
    )
)
```

## 📊 Data Sources & APIs

### SEC EDGAR API
- **Base URL**: `https://data.sec.gov/submissions/`
- **Purpose**: Company CIK numbers, SIC classifications, and filing information
- **Rate Limits**: 10 requests per second (configurable)
- **Authentication**: User-Agent header required (configurable)

### Alpaca Markets API
- **Base URL**: `https://data.alpaca.markets`
- **Purpose**: Real-time and historical stock market data
- **Authentication**: API key and secret required
- **Documentation**: [Alpaca API Docs](https://docs.alpaca.markets/)

### OSHA Website Scraping
- **Purpose**: Official SIC code descriptions and industry details
- **Method**: Browser automation with Selenium/BeautifulSoup
- **Rate Limits**: Respectful scraping with configurable delays

## 🔍 Understanding SIC Codes

### What are SIC Codes?
Standard Industrial Classification (SIC) codes are 4-digit numerical codes assigned by the U.S. government to classify business activities:

| SIC Code | Industry |
|----------|----------|
| **2834** | Pharmaceutical Preparations |
| **7372** | Prepackaged Software |
| **6199** | Finance Services |
| **3571** | Electronic Computers |
| **4841** | Cable and Other Pay Television Services |

### SIC Code Hierarchy
```
28    - Chemicals and Allied Products
283   - Drugs
2834  - Pharmaceutical Preparations
28341 - Medicinal Chemicals and Botanical Products
```

## 🚨 Troubleshooting

### Common Issues

**1. Missing API Credentials**
```bash
Error: APCA_API_KEY_ID environment variable not set
```
**Solution**: Copy `.env.example` to `.env` and add your Alpaca API credentials.

**2. Database Connection Issues**
```bash
Error: database is locked
```
**Solution**: Enable connection pooling in configuration or close other database connections.

**3. Missing Input Files**
```bash
FileNotFoundError: Required input file not found: sec_data_complete_*.csv
```
**Solution**: Run data collection scripts or download required files to `data/raw/` directory.

**4. Permission Errors**
```bash
PermissionError: [Errno 13] Permission denied: 'logs/application.log'
```
**Solution**: Ensure write permissions for `logs/` directory or run with appropriate privileges.

### Debug Mode

```bash
# Enable verbose logging
python src/processors/process_snapshot.py -s 2834 --verbose

# Or set environment variable
export LOG_LEVEL=DEBUG
python src/processors/process_snapshot.py -s 2834
```

### Getting Help

```bash
# Command help
python src/processors/process_snapshot.py --help

# Check configuration
python -c "from src.core.settings import get_settings; print(get_settings())"

# Validate environment
python -c "from src.core.validation import is_valid_sic_code; print(is_valid_sic_code('2834'))"
```

## 🤝 Contributing

### Development Setup

```bash
# Fork and clone the repository
git clone <your-fork-url>
cd JJO_Industry_Classification

# Install development dependencies
pip install -r requirements-dev.txt

# Install pre-commit hooks
pre-commit install

# Run tests to ensure everything works
pytest
```

### Code Style Guidelines

- **Follow PEP 8** for Python code formatting
- **Use type hints** for all function parameters and return values
- **Write comprehensive docstrings** using Google style
- **Add tests** for new functionality
- **Run quality checks** before committing

### Submitting Changes

```bash
# Create feature branch
git checkout -b feature/your-feature-name

# Make changes and test
black src/ tests/
pytest --cov=src

# Commit with descriptive message
git commit -m "Add comprehensive validation for SIC codes"

# Push and create pull request
git push origin feature/your-feature-name
```

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 📞 Support & Contact

- **Author**: JJ Oravetz (jjoravet@gmail.com)
- **Issues**: Report bugs and feature requests via GitHub Issues
- **Documentation**: See `docs/CLAUDE.md` for complete development guide
- **Improvements**: See `IMPROVEMENTS.md` for detailed enhancement documentation

---

## 🎯 Quick Reference

### Most Common Commands

```bash
# Quick pharmaceutical industry analysis
python src/processors/process_snapshot.py -s 2834

# Technology sector analysis with custom output
python src/processors/process_snapshot.py -s 7372 -o tech_companies.lis

# Update SEC company data
python src/processors/SEC_api_update.py

# Run comprehensive tests
pytest --cov=src

# Check code quality
pre-commit run --all-files
```

### Key File Locations
- **Main processor**: `src/processors/process_snapshot.py`
- **Configuration**: `src/core/settings.py` + `.env`
- **Database**: `src/database/connection_manager.py`
- **Logs**: `logs/` directory
- **Results**: `data/processed/` directory

### Professional Features Highlights
- ✅ **Centralized Configuration** with environment variables
- ✅ **Advanced Logging** with rotation and color coding
- ✅ **Comprehensive Error Handling** with retry mechanisms
- ✅ **Input Validation** and data sanitization
- ✅ **Database Connection Pooling** for performance
- ✅ **Abstract Base Classes** for extensibility
- ✅ **Full Test Coverage** with pytest
- ✅ **Code Quality Automation** with pre-commit hooks
- ✅ **Type Safety** with comprehensive type hints
- ✅ **Professional Documentation** with examples

**Ready for production use** with enterprise-grade reliability, monitoring, and maintainability! 🚀