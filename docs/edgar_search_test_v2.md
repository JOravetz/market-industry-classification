# EDGAR Search Tool Documentation

A robust Python utility for extracting comprehensive company data from the SEC's EDGAR database by Standard Industrial Classification (SIC) codes. This tool automates the process of gathering detailed corporate information for entire industry sectors with multiple output formats.

## Overview

The EDGAR Search Tool provides automated access to the SEC's Electronic Data Gathering, Analysis, and Retrieval (EDGAR) system, enabling users to:

- 🔍 **Industry-Wide Data Collection**: Extract all companies within specific SIC classifications
- 📊 **Multiple Output Formats**: Generate results in HTML, JSON, or CSV formats
- 🔄 **Automated Pagination**: Seamlessly fetch thousands of companies across multiple pages
- 🌐 **Link Resolution**: Convert relative URLs to absolute links for direct access
- 📋 **Structured Data**: Organize company information with CIK numbers, names, and locations
- ⚡ **Configurable Processing**: Customize SIC codes and output preferences

## Features

- 🚀 **Automated Web Scraping**: Intelligent navigation through SEC EDGAR pages
- 📈 **Complete Industry Coverage**: Fetches all companies in a SIC classification
- 🎯 **Flexible Output**: HTML preservation, JSON APIs, or CSV analysis
- 🔗 **URL Processing**: Converts relative links to absolute SEC URLs
- 📝 **Comprehensive Logging**: Detailed progress tracking and error reporting
- 💾 **Data Persistence**: Reliable file output with error handling
- 🛡️ **Robust Error Handling**: Graceful handling of network issues and parsing errors

## Prerequisites

### Required Dependencies

Install using UV (recommended):
```bash
# Install UV if not already installed
curl -LsSf https://astral.sh/uv/install.sh | sh

# Install dependencies
uv add requests beautifulsoup4 lxml
```

Alternative installation:
```bash
pip install requests beautifulsoup4 lxml
```

### System Requirements
- **Python 3.6+** with standard library modules
- **Internet connection** for SEC EDGAR access
- **Disk space** for output files (varies by industry size: 1MB-50MB)
- **Memory** ~50MB for typical industry processing

## Installation & Setup

### Quick Setup
```bash
# Create project directory
mkdir edgar-search-tool
cd edgar-search-tool

# Download the script
# (assuming you have edgar_search_test_v2.py)

# Test installation
uv run python edgar_search_test_v2.py --help
```

### Verify Installation
```bash
# Check dependencies
python -c "import requests, bs4; print('Dependencies installed successfully')"

# Test SEC connectivity
curl -I "https://www.sec.gov/cgi-bin/browse-edgar"

# Verify script functionality
uv run python edgar_search_test_v2.py --sic 2834 --output_format json
```

## Usage

### Basic Command Structure
```bash
uv run python edgar_search_test_v2.py [OPTIONS]
```

### Command Line Arguments

| Argument | Type | Default | Description |
|----------|------|---------|-------------|
| `--sic` | int | `2834` | Standard Industrial Classification code |
| `--output_format` | str | `html` | Output format: `html`, `json`, or `csv` |

### Examples

#### Basic Usage - Pharmaceutical Companies
```bash
# Default: Pharmaceutical companies (SIC 2834) in HTML format
uv run python edgar_search_test_v2.py
```

#### Technology Companies - JSON Output
```bash
# Computer manufacturers (SIC 3571) in JSON format
uv run python edgar_search_test_v2.py --sic 3571 --output_format json
```

#### Banking Sector - CSV Analysis
```bash
# National commercial banks (SIC 6021) for spreadsheet analysis
uv run python edgar_search_test_v2.py --sic 6021 --output_format csv
```

#### Semiconductor Industry - Complete Dataset
```bash
# Semiconductor companies (SIC 3674) with all data
uv run python edgar_search_test_v2.py --sic 3674 --output_format json
```

### Industry-Specific Examples

#### Healthcare & Pharmaceuticals
```bash
# Pharmaceutical preparations
uv run python edgar_search_test_v2.py --sic 2834 --output_format csv

# Medical instruments and supplies
uv run python edgar_search_test_v2.py --sic 3841 --output_format json

# Hospitals
uv run python edgar_search_test_v2.py --sic 8062 --output_format html
```

#### Technology Sector
```bash
# Computer hardware
uv run python edgar_search_test_v2.py --sic 3571 --output_format json

# Software companies
uv run python edgar_search_test_v2.py --sic 7372 --output_format csv

# Semiconductors
uv run python edgar_search_test_v2.py --sic 3674 --output_format json
```

#### Financial Services
```bash
# Commercial banks
uv run python edgar_search_test_v2.py --sic 6021 --output_format csv

# Investment advice
uv run python edgar_search_test_v2.py --sic 6282 --output_format json

# Insurance carriers
uv run python edgar_search_test_v2.py --sic 6311 --output_format html
```

## Output Formats

### HTML Output
**File**: `edgar_companies_[SIC].html`
**Use Case**: Visual inspection, web display, link preservation

```html
<table class="tableFile2">
    <tr>
        <td><a href="https://www.sec.gov/cgi-bin/browse-edgar?CIK=320193">320193</a></td>
        <td><a href="https://www.sec.gov/cgi-bin/browse-edgar?CIK=320193">Apple Inc.</a></td>
        <td>CA</td>
    </tr>
    <tr>
        <td><a href="https://www.sec.gov/cgi-bin/browse-edgar?CIK=789019">789019</a></td>
        <td><a href="https://www.sec.gov/cgi-bin/browse-edgar?CIK=789019">Microsoft Corporation</a></td>
        <td>WA</td>
    </tr>
</table>
```

**Features**:
- ✅ **Clickable links** to SEC company pages
- ✅ **Preserves formatting** from original SEC pages
- ✅ **Web-ready output** for direct browser viewing
- ✅ **Incremental updates** as data is fetched

### JSON Output
**File**: `edgar_companies_[SIC].json`
**Use Case**: API integration, programmatic processing, data analysis

```json
[
    {
        "CIK": "0000320193",
        "Company Name": "Apple Inc.",
        "State/Country": "CA"
    },
    {
        "CIK": "0000789019", 
        "Company Name": "Microsoft Corporation",
        "State/Country": "WA"
    },
    {
        "CIK": "0001652044",
        "Company Name": "Alphabet Inc.",
        "State/Country": "DE"
    }
]
```

**Features**:
- ✅ **Structured data** for easy parsing
- ✅ **Complete dataset** in single file
- ✅ **API-ready format** for web services
- ✅ **Programming language agnostic**

### CSV Output
**File**: `edgar_companies_[SIC].csv`
**Use Case**: Spreadsheet analysis, database import, statistical analysis

```csv
CIK,Company Name,State/Country
0000320193,Apple Inc.,CA
0000789019,Microsoft Corporation,WA
0001652044,Alphabet Inc.,DE
0001045810,NVIDIA Corporation,DE
0001318605,Tesla Inc.,TX
```

**Features**:
- ✅ **Excel-compatible** for business analysis
- ✅ **Database import ready** with proper headers
- ✅ **Statistical analysis friendly** for R/Python
- ✅ **Universal format** readable by most tools

## Data Fields

### Company Information Structure

| Field | Description | Example | Notes |
|-------|-------------|---------|-------|
| **CIK** | Central Index Key (SEC identifier) | `0000320193` | Unique company identifier |
| **Company Name** | Official registered company name | `Apple Inc.` | As filed with SEC |
| **State/Country** | Incorporation location | `CA`, `DE`, `Ireland` | State code or country name |

### Understanding CIK Numbers
- **Format**: 10-digit zero-padded number
- **Uniqueness**: Each company has exactly one CIK
- **Persistence**: CIK remains constant even if company changes name
- **Usage**: Direct link to all SEC filings for that company

## Common SIC Codes Reference

### Technology Sector
| SIC Code | Industry | Typical Companies |
|----------|----------|-------------------|
| `3571` | Electronic Computers | Apple, Dell, HP |
| `3572` | Computer Storage Devices | Seagate, Western Digital |
| `3674` | Semiconductors | Intel, AMD, NVIDIA |
| `7372` | Prepackaged Software | Microsoft, Oracle, Adobe |

### Healthcare & Pharmaceuticals
| SIC Code | Industry | Typical Companies |
|----------|----------|-------------------|
| `2834` | Pharmaceutical Preparations | Pfizer, Johnson & Johnson |
| `3841` | Surgical & Medical Instruments | Medtronic, Abbott Labs |
| `8062` | General Medical & Surgical Hospitals | HCA Healthcare, Tenet |

### Financial Services
| SIC Code | Industry | Typical Companies |
|----------|----------|-------------------|
| `6021` | National Commercial Banks | JPMorgan Chase, Bank of America |
| `6282` | Investment Advice | BlackRock, T. Rowe Price |
| `6311` | Life Insurance | MetLife, Prudential |

### Energy & Utilities
| SIC Code | Industry | Typical Companies |
|----------|----------|-------------------|
| `2911` | Petroleum Refining | ExxonMobil, Chevron |
| `4911` | Electric Services | NextEra Energy, Duke Energy |
| `1311` | Crude Petroleum & Natural Gas | ConocoPhillips, EOG Resources |

## Advanced Usage

### Batch Processing Multiple Industries
```bash
#!/bin/bash
# Process multiple SIC codes in sequence

SIC_CODES=(2834 3571 3674 6021 7372)
OUTPUT_FORMAT="json"

for sic in "${SIC_CODES[@]}"; do
    echo "Processing SIC code: $sic"
    uv run python edgar_search_test_v2.py \
        --sic "$sic" \
        --output_format "$OUTPUT_FORMAT"
    
    # Rate limiting - be respectful to SEC servers
    sleep 5
done

echo "Batch processing complete"
```

### Data Validation and Quality Checks
```python
import json
import csv

def validate_edgar_data(filename, format_type):
    """Validate the integrity of EDGAR search results"""
    
    if format_type == 'json':
        with open(filename, 'r') as f:
            data = json.load(f)
            
        print(f"Validation Report for {filename}")
        print(f"Total companies: {len(data)}")
        
        # Check for required fields
        required_fields = ['CIK', 'Company Name', 'State/Country']
        missing_fields = 0
        
        for company in data:
            for field in required_fields:
                if field not in company or not company[field]:
                    missing_fields += 1
                    
        print(f"Missing field instances: {missing_fields}")
        
        # Check CIK format
        invalid_ciks = 0
        for company in data:
            cik = company.get('CIK', '')
            if not cik.isdigit() or len(cik) != 10:
                invalid_ciks += 1
        print(f"Invalid CIK formats: {invalid_ciks}")
        
        # State/Country analysis
        locations = {}
        for company in data:
            loc = company.get('State/Country', 'Unknown')
            locations[loc] = locations.get(loc, 0) + 1
            
        print(f"Top locations: {sorted(locations.items(), key=lambda x: x[1], reverse=True)[:5]}")
        
    elif format_type == 'csv':
        with open(filename, 'r') as f:
            reader = csv.DictReader(f)
            data = list(reader)
            
        print(f"CSV Validation Report for {filename}")
        print(f"Total companies: {len(data)}")
        
        # Similar validation logic for CSV
        
# Usage
# validate_edgar_data('edgar_companies_2834.json', 'json')
```

### Integration with Database Systems
```python
import sqlite3
import json

def load_edgar_data_to_database(json_file, sic_code):
    """Load EDGAR search results into SQLite database"""
    
    # Connect to database
    conn = sqlite3.connect('edgar_companies.db')
    cursor = conn.cursor()
    
    # Create table if it doesn't exist
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS companies (
            cik TEXT PRIMARY KEY,
            company_name TEXT NOT NULL,
            state_country TEXT,
            sic_code INTEGER,
            date_added DATE DEFAULT CURRENT_DATE
        )
    ''')
    
    # Load JSON data
    with open(json_file, 'r') as f:
        companies = json.load(f)
    
    # Insert data
    for company in companies:
        cursor.execute('''
            INSERT OR REPLACE INTO companies 
            (cik, company_name, state_country, sic_code)
            VALUES (?, ?, ?, ?)
        ''', (
            company['CIK'],
            company['Company Name'], 
            company['State/Country'],
            sic_code
        ))
    
    conn.commit()
    conn.close()
    
    print(f"Loaded {len(companies)} companies for SIC {sic_code} into database")

# Usage
# load_edgar_data_to_database('edgar_companies_2834.json', 2834)
```

### API Integration Example
```python
from flask import Flask, jsonify, request
import json
import os

app = Flask(__name__)

@app.route('/companies/<int:sic_code>')
def get_companies_by_sic(sic_code):
    """API endpoint to get companies by SIC code"""
    
    filename = f'edgar_companies_{sic_code}.json'
    
    if not os.path.exists(filename):
        return jsonify({
            'error': f'No data available for SIC code {sic_code}',
            'message': 'Run the EDGAR search tool first to generate data'
        }), 404
    
    try:
        with open(filename, 'r') as f:
            companies = json.load(f)
        
        # Optional filtering and pagination
        state_filter = request.args.get('state')
        if state_filter:
            companies = [c for c in companies if c['State/Country'] == state_filter]
        
        return jsonify({
            'sic_code': sic_code,
            'total_companies': len(companies),
            'companies': companies
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/stats/<int:sic_code>')
def get_sic_stats(sic_code):
    """Get statistics for a SIC code"""
    
    filename = f'edgar_companies_{sic_code}.json'
    
    if not os.path.exists(filename):
        return jsonify({'error': 'Data not found'}), 404
    
    with open(filename, 'r') as f:
        companies = json.load(f)
    
    # Calculate statistics
    locations = {}
    for company in companies:
        loc = company['State/Country']
        locations[loc] = locations.get(loc, 0) + 1
    
    return jsonify({
        'sic_code': sic_code,
        'total_companies': len(companies),
        'locations': locations,
        'top_states': sorted(locations.items(), key=lambda x: x[1], reverse=True)[:10]
    })

if __name__ == '__main__':
    app.run(debug=True)
```

## Performance Optimization

### Processing Large Industries
Some SIC codes contain thousands of companies. Here's how to optimize:

```python
# Add progress tracking
import time

def enhanced_main():
    """Enhanced main function with performance monitoring"""
    
    start_time = time.time()
    company_count = 0
    
    # ... existing logic ...
    
    while has_more_companies:
        batch_start = time.time()
        
        # ... fetch and process data ...
        
        company_count += len(company_data)
        batch_time = time.time() - batch_start
        
        logging.info(f"Processed batch of {len(company_data)} companies in {batch_time:.2f}s")
        logging.info(f"Total companies: {company_count}, Elapsed: {time.time() - start_time:.2f}s")
        
        # Rate limiting
        time.sleep(1)  # Be respectful to SEC servers
    
    total_time = time.time() - start_time
    logging.info(f"Processing complete: {company_count} companies in {total_time:.2f}s")
```

### Memory Management for Large Datasets
```python
def memory_efficient_processing():
    """Process large datasets with minimal memory usage"""
    
    # For very large SIC codes, process in chunks
    chunk_size = 1000
    current_chunk = []
    
    # ... in the main processing loop ...
    
    current_chunk.extend(company_data)
    
    if len(current_chunk) >= chunk_size:
        # Process chunk (save to file, send to database, etc.)
        process_chunk(current_chunk)
        current_chunk = []  # Clear memory
    
    # Process final chunk
    if current_chunk:
        process_chunk(current_chunk)
```

## Error Handling & Troubleshooting

### Common Issues and Solutions

#### Network Connectivity Issues
```bash
# Test SEC website accessibility
curl -I "https://www.sec.gov/cgi-bin/browse-edgar"

# Check if specific SIC code exists
curl "https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&SIC=2834&count=10"
```

#### No Companies Found
```python
def debug_sic_code(sic_code):
    """Debug why a SIC code returns no results"""
    
    url = f"https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&SIC={sic_code}&count=10"
    headers = {"User-Agent": "Debug Script (email@example.com)"}
    
    response = requests.get(url, headers=headers)
    soup = BeautifulSoup(response.content, 'html.parser')
    
    # Check for error messages
    error_divs = soup.find_all('div', class_='error')
    if error_divs:
        print(f"SEC Error: {error_divs[0].text}")
    
    # Check for empty results message
    if "No matching" in response.text:
        print(f"SIC code {sic_code} has no registered companies")
    
    # Look for table
    table = soup.find("table", class_="tableFile2")
    if table:
        rows = table.find_all("tr")
        print(f"Found table with {len(rows)-1} companies")  # -1 for header
    else:
        print("No company table found")

# Usage
# debug_sic_code(9999)  # Non-existent SIC code
```

#### HTML Structure Changes
```python
def analyze_html_structure(url):
    """Analyze HTML structure if parsing fails"""
    
    response = requests.get(url, headers={"User-Agent": "Analysis Script"})
    soup = BeautifulSoup(response.content, 'html.parser')
    
    # Look for all tables
    tables = soup.find_all('table')
    print(f"Found {len(tables)} tables")
    
    for i, table in enumerate(tables):
        print(f"Table {i}: class='{table.get('class')}'")
        
        # Check for company data patterns
        rows = table.find_all('tr')
        if len(rows) > 1:  # Has data rows
            first_row = rows[1]
            cells = first_row.find_all('td')
            print(f"  First row has {len(cells)} cells")
            
            if len(cells) >= 3:
                print(f"  Sample data: {cells[0].text.strip()}, {cells[1].text.strip()}")

# Usage when parsing fails
# analyze_html_structure("https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&SIC=2834&count=10")
```

#### File Output Issues
```bash
# Check file permissions
ls -la edgar_companies_*.* 

# Verify file contents
head -10 edgar_companies_2834.json

# Check for incomplete files
tail -10 edgar_companies_2834.json

# Validate JSON format
python -c "import json; json.load(open('edgar_companies_2834.json'))"
```

### Debugging Mode
Add enhanced logging for troubleshooting:

```python
import logging

# Enhanced logging configuration
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('edgar_debug.log'),
        logging.StreamHandler()
    ]
)

# Add debug information in main processing
logging.debug(f"Fetching URL: {url}")
logging.debug(f"Response status: {response.status_code}")
logging.debug(f"Response length: {len(response.content)}")
logging.debug(f"Found table: {table is not None}")
```

## Automation & Scheduling

### Daily Industry Updates
```bash
#!/bin/bash
# Daily EDGAR data refresh script

SCRIPT_DIR="/path/to/edgar-search-tool"
LOG_FILE="edgar_update.log"
DATE=$(date +%Y%m%d)

cd "$SCRIPT_DIR"

echo "[$DATE] Starting EDGAR data update" >> "$LOG_FILE"

# Key industries to monitor
INDUSTRIES=(
    "2834"  # Pharmaceuticals
    "3571"  # Technology
    "6021"  # Banking
    "7372"  # Software
)

for sic in "${INDUSTRIES[@]}"; do
    echo "[$DATE] Processing SIC $sic" >> "$LOG_FILE"
    
    # Generate JSON for API consumption
    uv run python edgar_search_test_v2.py \
        --sic "$sic" \
        --output_format json >> "$LOG_FILE" 2>&1
    
    if [ $? -eq 0 ]; then
        echo "[$DATE] ✅ SIC $sic completed successfully" >> "$LOG_FILE"
        
        # Archive previous day's data
        if [ -f "edgar_companies_${sic}_${DATE}.json" ]; then
            mv "edgar_companies_${sic}.json" "archive/edgar_companies_${sic}_${DATE}.json"
        fi
    else
        echo "[$DATE] ❌ SIC $sic failed" >> "$LOG_FILE"
    fi
    
    # Rate limiting
    sleep 10
done

echo "[$DATE] EDGAR update complete" >> "$LOG_FILE"
```

### Cron Job Setup
```bash
# Edit crontab
crontab -e

# Daily update at 2 AM
0 2 * * * cd /path/to/edgar-search-tool && ./daily_update.sh

# Weekly comprehensive update (Sundays at 1 AM)
0 1 * * 0 cd /path/to/edgar-search-tool && ./weekly_full_update.sh
```

## Best Practices

### Data Management
- ✅ **Regular Updates**: Run weekly for most industries, daily for rapidly changing sectors
- ✅ **Archive Strategy**: Keep historical data to track company additions/removals
- ✅ **Backup Critical Data**: EDGAR data changes as companies register/delist
- ✅ **Validate Output**: Always verify data integrity after processing

### Performance & Ethics
- ✅ **Rate Limiting**: Include delays between requests (minimum 1 second)
- ✅ **Respectful Headers**: Use proper User-Agent with contact information
- ✅ **Error Handling**: Don't overwhelm servers with repeated failed requests
- ✅ **Efficient Processing**: Use appropriate data structures for large datasets

### Security & Compliance
- ✅ **User-Agent Identification**: Always include contact information
- ✅ **Terms of Service**: Comply with SEC website usage policies
- ✅ **Data Attribution**: Acknowledge SEC as data source
- ✅ **Access Logs**: Maintain records of data collection activities

## Limitations & Considerations

### Known Limitations
- **Static Data**: Tool captures point-in-time snapshots, not real-time updates
- **Web Scraping Dependency**: Subject to SEC website structure changes
- **Rate Limiting**: Processing large industries can take significant time
- **Data Completeness**: Some companies may not have complete information

### Legal & Ethical Considerations
- **Public Data**: EDGAR data is public domain, but be respectful of server resources
- **Attribution**: Acknowledge SEC as the data source
- **Usage Limits**: Don't overwhelm SEC servers with excessive requests
- **Terms Compliance**: Follow SEC website terms of service

## FAQ

### Q: How often should I update EDGAR data?
**A:** For most applications, weekly updates are sufficient. Companies don't frequently change their SEC registration status. For compliance or real-time applications, daily updates may be warranted.

### Q: What happens if the SEC website structure changes?
**A:** The tool may stop working properly. Check the HTML structure analysis functions in the troubleshooting section to adapt the parsing logic.

### Q: Can I process multiple SIC codes simultaneously?
**A:** It's better to process them sequentially to avoid overwhelming SEC servers. Use the batch processing scripts provided.

### Q: Why do some companies appear in multiple SIC codes?
**A:** Companies can be classified under multiple SIC codes if they operate in multiple industries. The primary SIC code is typically the one representing their largest revenue source.

### Q: How do I find the right SIC code for my industry?
**A:** Use the SIC code reference tables in this documentation, or search the SEC's SIC code database online.

## License and Disclaimer

This tool is provided for educational and research purposes. **Important considerations:**

- ⚠️ **Web Scraping**: Respect SEC website terms of service and rate limits
- ⚠️ **Data Accuracy**: Verify critical information independently
- ⚠️ **Website Changes**: SEC may modify their website structure without notice
- ⚠️ **Usage Responsibility**: Be respectful of server resources and bandwidth

**User-Agent**: Always update the User-Agent string to include your actual contact information for production use.

---

*For questions, improvements, or issues, please ensure compliance with SEC website policies and consider using official SEC APIs where available.*
