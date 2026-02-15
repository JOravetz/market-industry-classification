# SEC Ticker Matching Tool Documentation

A Python utility that bridges SEC company data with stock ticker symbols by matching company names from SEC EDGAR filings with ticker symbol databases. This tool is essential for connecting regulatory data with market trading information.

## Overview

The SEC Ticker Matching Tool solves a common problem in financial data analysis: **connecting SEC regulatory data with stock market symbols**. It:

- 🔍 **Fetches SEC Data**: Retrieves company listings by SIC code from SEC EDGAR
- 🎯 **Matches Company Names**: Uses fuzzy string matching to connect SEC names with tickers
- 📊 **Cross-References Data**: Links CIK numbers, company names, and trading symbols
- 📋 **Generates Reports**: Produces comprehensive matching results with success indicators
- 🏭 **Industry Focused**: Filter companies by Standard Industrial Classification codes

## Features

- 🌐 **SEC EDGAR Integration**: Direct web scraping from official SEC database
- 🔤 **Fuzzy Name Matching**: Handles variations in company name formatting
- 📁 **File-Based Input**: Uses local ticker databases for matching
- 🎯 **SIC Code Filtering**: Focus on specific industry sectors
- 📊 **Comprehensive Output**: Shows matched and unmatched companies
- 🛡️ **Error Handling**: Manages missing data and failed matches gracefully

## Prerequisites

### Required Dependencies

Install using UV (recommended):
```bash
# Install UV if not already installed
curl -LsSf https://astral.sh/uv/install.sh | sh

# Install dependencies
uv add requests beautifulsoup4 pandas lxml
```

Alternative installation:
```bash
pip install requests beautifulsoup4 pandas lxml
```

### Required Input Files

**Ticker Database File**: `tickers.txt`
```
AAPL|Apple Inc.
MSFT|Microsoft Corporation  
GOOGL|Alphabet Inc.
TSLA|Tesla, Inc.
NVDA|NVIDIA Corporation
```

**Format**: Pipe-delimited (`|`) with ticker symbol and company name

## Installation & Setup

### Quick Setup
```bash
# Create project directory
mkdir sec-ticker-matcher
cd sec-ticker-matcher

# Download the script
# (assuming you have SEC_Ticker_Matching.py)

# Create ticker database file
cat << 'EOF' > tickers.txt
AAPL|Apple Inc.
MSFT|Microsoft Corporation
GOOGL|Alphabet Inc.
TSLA|Tesla, Inc.
NVDA|NVIDIA Corporation
META|Meta Platforms, Inc.
AMZN|Amazon.com, Inc.
EOF

# Test run
uv run python SEC_Ticker_Matching.py
```

### Verify Installation
```bash
# Check dependencies
python -c "import requests, bs4, pandas; print('All dependencies installed')"

# Test SEC connectivity
curl -H "User-Agent: SEC-Ticker-Matcher/1.0" \
     "https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&SIC=2834&count=10"
```

## Usage

### Basic Execution
```bash
# Run with default SIC code (2834 - Pharmaceuticals)
uv run python SEC_Ticker_Matching.py
```

### Customizing SIC Codes

Edit the script to change the target industry:

```python
def main():
    sic_code = '3571'  # Technology - Electronic Computers
    # sic_code = '6021'  # Banking - National Commercial Banks  
    # sic_code = '2911'  # Energy - Petroleum Refining
    # sic_code = '3674'  # Semiconductors
```

### Common SIC Codes

| Code | Industry | Description |
|------|----------|-------------|
| `2834` | Pharmaceuticals | Drug manufacturers, biotech companies |
| `3571` | Technology | Computer hardware manufacturers |
| `3674` | Semiconductors | Chip manufacturers, processors |
| `6021` | Banking | National commercial banks |
| `7372` | Software | Prepackaged software companies |
| `2911` | Energy | Petroleum refining companies |
| `3711` | Automotive | Motor vehicle manufacturers |

### Examples

#### Pharmaceutical Companies
```bash
# Edit script: sic_code = '2834'
uv run python SEC_Ticker_Matching.py
```

#### Technology Companies  
```bash
# Edit script: sic_code = '3571'
uv run python SEC_Ticker_Matching.py
```

#### Create Custom Ticker Database
```bash
# Download comprehensive ticker list
wget "https://www.sec.gov/files/company_tickers.json" -O company_tickers.json

# Convert to required format (you'd need to write a converter)
python convert_tickers.py company_tickers.json > tickers.txt
```

## Input File Format

### Ticker Database (`tickers.txt`)

**Required Format**: Pipe-delimited text file
```
TICKER|Company Name
AAPL|Apple Inc.
MSFT|Microsoft Corporation
GOOGL|Alphabet Inc.
AMZN|Amazon.com, Inc.
```

**Important Notes**:
- **Pipe delimiter** (`|`) required between ticker and name
- **No headers** in the file
- **Company names** should match SEC filing names as closely as possible
- **Case sensitivity** doesn't matter (matching is case-insensitive)

### Building a Comprehensive Ticker Database

```python
# Example script to build ticker database from multiple sources
import requests
import json

def build_ticker_database():
    """Build comprehensive ticker database from SEC and other sources"""
    
    # SEC official tickers
    sec_url = "https://www.sec.gov/files/company_tickers.json"
    response = requests.get(sec_url)
    sec_data = response.json()
    
    with open('tickers.txt', 'w') as f:
        for key, company in sec_data.items():
            ticker = company['ticker']
            name = company['title']
            f.write(f"{ticker}|{name}\n")
    
    print(f"Built ticker database with {len(sec_data)} companies")

# Run this to create a comprehensive database
# build_ticker_database()
```

## Output Format

### Console Output
```
CIK: 0000320193, SEC Company: Apple Inc., Ticker: AAPL, Matched Company: Apple Inc.
CIK: 0000789019, SEC Company: Microsoft Corporation, Ticker: MSFT, Matched Company: Microsoft Corporation
CIK: 0001652044, SEC Company: Alphabet Inc., Ticker: GOOGL, Matched Company: Alphabet Inc.
CIK: 0001045810, SEC Company: NVIDIA Corporation, Ticker: NVDA, Matched Company: NVIDIA Corporation
CIK: 0001318605, SEC Company: Tesla, Inc., Ticker: TSLA, Matched Company: Tesla, Inc.
CIK: 0001234567, SEC Company: Biotech Example Corp, Ticker: No ticker found, Matched Company: No match found
```

### Understanding the Output

| Field | Description | Example |
|-------|-------------|---------|
| **CIK** | SEC Central Index Key (unique identifier) | `0000320193` |
| **SEC Company** | Official company name from SEC EDGAR | `Apple Inc.` |
| **Ticker** | Stock trading symbol (if found) | `AAPL` |
| **Matched Company** | Company name from ticker database | `Apple Inc.` |

### Success Indicators
- **Exact Match**: SEC name matches ticker database name exactly
- **Partial Match**: SEC name contains or is contained in ticker database name
- **No Match**: `Ticker: No ticker found, Matched Company: No match found`

## Advanced Usage

### Batch Processing Multiple SIC Codes

```python
def process_multiple_sics():
    """Process multiple SIC codes in batch"""
    sic_codes = ['2834', '3571', '3674', '6021', '7372']
    all_results = []
    
    for sic in sic_codes:
        print(f"\n=== Processing SIC {sic} ===")
        html_content = fetch_sec_data(sic)
        companies = parse_html(html_content)
        ticker_df = read_tickers()
        results = match_companies(companies, ticker_df)
        
        # Add SIC code to results
        for result in results:
            result['SIC'] = sic
            
        all_results.extend(results)
        
    return all_results

# Usage
# all_results = process_multiple_sics()
```

### Enhanced Output to CSV

```python
import csv

def save_results_to_csv(results, filename='sec_ticker_matches.csv'):
    """Save matching results to CSV file"""
    
    fieldnames = ['CIK', 'SEC Company', 'Ticker', 'Matched Company', 'Match Quality']
    
    with open(filename, 'w', newline='', encoding='utf-8') as csvfile:
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        writer.writeheader()
        
        for result in results:
            # Determine match quality
            if result['Ticker'] == 'No ticker found':
                match_quality = 'No Match'
            elif result['SEC Company'].lower() == result['Matched Company'].lower():
                match_quality = 'Exact Match'
            else:
                match_quality = 'Partial Match'
                
            writer.writerow({
                'CIK': result['CIK'],
                'SEC Company': result['SEC Company'],
                'Ticker': result['Ticker'],
                'Matched Company': result['Matched Company'],
                'Match Quality': match_quality
            })
    
    print(f"Results saved to {filename}")

# Usage in main function
# save_results_to_csv(matched_results)
```

### Improved Name Matching

```python
from difflib import SequenceMatcher

def enhanced_match_companies(companies, ticker_df, threshold=0.8):
    """Enhanced matching using fuzzy string matching"""
    results = []
    
    for company in companies:
        best_match = None
        best_score = 0
        
        for index, ticker_row in ticker_df.iterrows():
            # Calculate similarity score
            score = SequenceMatcher(None, 
                                  company['Company'].lower(), 
                                  ticker_row['Company'].lower()).ratio()
            
            if score > best_score and score >= threshold:
                best_score = score
                best_match = ticker_row
        
        if best_match is not None:
            results.append({
                'CIK': company['CIK'],
                'SEC Company': company['Company'],
                'Ticker': best_match['Ticker'],
                'Matched Company': best_match['Company'],
                'Match Score': round(best_score, 3)
            })
        else:
            results.append({
                'CIK': company['CIK'],
                'SEC Company': company['Company'],
                'Ticker': 'No ticker found',
                'Matched Company': 'No match found',
                'Match Score': 0.0
            })
    
    return results
```

## Integration Examples

### Database Integration

```python
import sqlite3
import pandas as pd

def store_matches_in_database(results):
    """Store matching results in SQLite database"""
    
    conn = sqlite3.connect('sec_ticker_matches.db')
    
    # Create table
    conn.execute('''
        CREATE TABLE IF NOT EXISTS company_matches (
            cik TEXT PRIMARY KEY,
            sec_company_name TEXT,
            ticker TEXT,
            matched_company_name TEXT,
            match_quality TEXT,
            sic_code TEXT,
            updated_date DATE DEFAULT CURRENT_DATE
        )
    ''')
    
    # Insert results
    for result in results:
        conn.execute('''
            INSERT OR REPLACE INTO company_matches 
            (cik, sec_company_name, ticker, matched_company_name, match_quality, sic_code)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (
            result['CIK'],
            result['SEC Company'],
            result['Ticker'],
            result['Matched Company'],
            'Exact' if result['SEC Company'] == result['Matched Company'] else 'Partial',
            '2834'  # Or pass as parameter
        ))
    
    conn.commit()
    conn.close()
    print(f"Stored {len(results)} matches in database")

# Usage
# store_matches_in_database(matched_results)
```

### API Integration

```python
import json
from flask import Flask, jsonify, request

app = Flask(__name__)

@app.route('/match-tickers/<sic_code>')
def match_tickers_api(sic_code):
    """API endpoint for ticker matching"""
    try:
        html_content = fetch_sec_data(sic_code)
        companies = parse_html(html_content)
        ticker_df = read_tickers()
        results = match_companies(companies, ticker_df)
        
        return jsonify({
            'success': True,
            'sic_code': sic_code,
            'total_companies': len(results),
            'matched_companies': len([r for r in results if r['Ticker'] != 'No ticker found']),
            'results': results
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

if __name__ == '__main__':
    app.run(debug=True)
```

### Automation Script

```bash
#!/bin/bash
# Automated ticker matching for multiple industries

SCRIPT_DIR="/path/to/sec-ticker-matcher"
cd "$SCRIPT_DIR"

# Array of SIC codes to process
SIC_CODES=("2834" "3571" "3674" "6021" "7372")

# Create output directory with timestamp
OUTPUT_DIR="results_$(date +%Y%m%d_%H%M%S)"
mkdir -p "$OUTPUT_DIR"

echo "Starting ticker matching process: $(date)"

for sic in "${SIC_CODES[@]}"; do
    echo "Processing SIC code: $sic"
    
    # Modify the script to use this SIC code (you'd need to implement this)
    # For now, manually edit the script or create a version that accepts command line args
    
    uv run python SEC_Ticker_Matching.py > "$OUTPUT_DIR/sic_${sic}_results.txt" 2>&1
    
    if [ $? -eq 0 ]; then
        echo "✅ Successfully processed SIC $sic"
    else
        echo "❌ Failed to process SIC $sic"
    fi
    
    # Rate limiting - be respectful to SEC servers
    sleep 5
done

echo "Ticker matching completed: $(date)"
echo "Results saved in: $OUTPUT_DIR"

# Optional: Send summary email
TOTAL_FILES=$(ls "$OUTPUT_DIR"/*.txt | wc -l)
echo "Processed $TOTAL_FILES SIC codes. Results in $OUTPUT_DIR" | \
    mail -s "SEC Ticker Matching Complete" admin@company.com
```

## Data Quality & Validation

### Match Quality Assessment

```python
def analyze_match_quality(results):
    """Analyze the quality of ticker matching results"""
    
    total = len(results)
    exact_matches = 0
    partial_matches = 0
    no_matches = 0
    
    for result in results:
        if result['Ticker'] == 'No ticker found':
            no_matches += 1
        elif result['SEC Company'].lower() == result['Matched Company'].lower():
            exact_matches += 1
        else:
            partial_matches += 1
    
    print(f"\n=== Match Quality Analysis ===")
    print(f"Total companies processed: {total}")
    print(f"Exact matches: {exact_matches} ({exact_matches/total*100:.1f}%)")
    print(f"Partial matches: {partial_matches} ({partial_matches/total*100:.1f}%)")
    print(f"No matches: {no_matches} ({no_matches/total*100:.1f}%)")
    print(f"Overall success rate: {(exact_matches + partial_matches)/total*100:.1f}%")
    
    return {
        'total': total,
        'exact_matches': exact_matches,
        'partial_matches': partial_matches,
        'no_matches': no_matches,
        'success_rate': (exact_matches + partial_matches) / total
    }

# Usage
# quality_stats = analyze_match_quality(matched_results)
```

### Data Validation

```python
def validate_results(results):
    """Validate the integrity of matching results"""
    errors = []
    
    for i, result in enumerate(results):
        # Check for required fields
        required_fields = ['CIK', 'SEC Company', 'Ticker', 'Matched Company']
        for field in required_fields:
            if field not in result or not result[field]:
                errors.append(f"Row {i}: Missing {field}")
        
        # Validate CIK format (should be numeric)
        if 'CIK' in result:
            try:
                int(result['CIK'])
            except ValueError:
                errors.append(f"Row {i}: Invalid CIK format: {result['CIK']}")
        
        # Check ticker format (should be uppercase letters)
        if result.get('Ticker') and result['Ticker'] != 'No ticker found':
            if not result['Ticker'].isupper() or not result['Ticker'].isalpha():
                errors.append(f"Row {i}: Suspicious ticker format: {result['Ticker']}")
    
    if errors:
        print(f"⚠️  Found {len(errors)} validation errors:")
        for error in errors[:10]:  # Show first 10 errors
            print(f"  {error}")
        if len(errors) > 10:
            print(f"  ... and {len(errors) - 10} more errors")
    else:
        print("✅ All results passed validation")
    
    return errors

# Usage
# validation_errors = validate_results(matched_results)
```

## Troubleshooting

### Common Issues

#### No Results Returned
```bash
# Check if SEC website is accessible
curl -I "https://www.sec.gov/cgi-bin/browse-edgar"

# Verify SIC code exists
curl "https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&SIC=2834&count=10"

# Check HTML parsing
python -c "
import requests
from bs4 import BeautifulSoup
response = requests.get('https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&SIC=2834&count=10')
soup = BeautifulSoup(response.text, 'html.parser')
tables = soup.find_all('table', class_='tableFile2')
print(f'Found {len(tables)} tables')
"
```

#### Ticker File Not Found
```bash
# Check if ticker file exists
ls -la tickers.txt

# Verify file format
head -5 tickers.txt
# Should show: TICKER|Company Name

# Check for hidden characters
cat -v tickers.txt | head -5
```

#### Low Match Rates
```bash
# Check company name variations in ticker file
grep -i "apple" tickers.txt
grep -i "microsoft" tickers.txt

# Compare SEC names with ticker names
python -c "
import pandas as pd
df = pd.read_csv('tickers.txt', delimiter='|', names=['Ticker', 'Company'])
print('Sample ticker names:')
print(df.head(10))
"
```

#### HTML Parsing Errors
```python
# Debug HTML structure
def debug_html_parsing(sic_code):
    html_content = fetch_sec_data(sic_code)
    soup = BeautifulSoup(html_content, 'html.parser')
    
    # Check for expected table structure
    tables = soup.find_all('table', class_='tableFile2')
    print(f"Found {len(tables)} tables with class 'tableFile2'")
    
    if tables:
        rows = tables[0].find_all('tr')
        print(f"First table has {len(rows)} rows")
        
        if len(rows) > 1:
            # Check first data row
            first_data_row = rows[1]
            cells = first_data_row.find_all('td')
            print(f"First data row has {len(cells)} cells")
            
            if len(cells) >= 2:
                print(f"Sample data - CIK: {cells[0].text.strip()}")
                print(f"Sample data - Company: {cells[1].text.strip()}")

# Run debug
debug_html_parsing('2834')
```

### SEC Website Changes

The SEC occasionally updates their website structure. If the script stops working:

1. **Check the URL structure**:
   ```bash
   curl "https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&SIC=2834&count=10"
   ```

2. **Inspect HTML changes**:
   ```python
   # Save HTML to file for inspection
   html_content = fetch_sec_data('2834')
   with open('debug.html', 'w') as f:
       f.write(html_content)
   ```

3. **Update parsing logic** if table structure changed

### Performance Issues

```bash
# Monitor network requests
python -c "
import time
start = time.time()
# Run your matching
print(f'Execution time: {time.time() - start:.2f} seconds')
"

# Check memory usage
/usr/bin/time -v uv run python SEC_Ticker_Matching.py
```

## Best Practices

### Data Management
- ✅ **Update ticker database regularly** - Companies change names, merge, or get delisted
- ✅ **Validate match quality** - Manually verify suspicious matches
- ✅ **Archive results** - Keep historical matching data for trend analysis
- ✅ **Monitor SEC website changes** - Structure may change without notice

### Performance Optimization
- ✅ **Cache SEC responses** - Avoid repeated requests for same SIC code
- ✅ **Batch processing** - Process multiple SIC codes in single runs
- ✅ **Rate limiting** - Be respectful to SEC servers
- ✅ **Error handling** - Gracefully handle network timeouts and parsing errors

### Code Improvements
- ✅ **Add command-line arguments** - Make SIC code configurable
- ✅ **Implement fuzzy matching** - Handle company name variations better  
- ✅ **Add logging** - Track processing progress and errors
- ✅ **Output to files** - Save results in structured formats (CSV, JSON)

### Compliance
- ✅ **Respectful scraping** - Follow robots.txt and rate limits
- ✅ **User-Agent headers** - Identify your scraper appropriately
- ✅ **Error monitoring** - Don't overwhelm servers with failed requests
- ✅ **Data attribution** - Acknowledge SEC as data source

## Future Enhancements

### Recommended Improvements

```python
# 1. Command-line interface
import argparse

def main():
    parser = argparse.ArgumentParser(description='SEC Ticker Matching Tool')
    parser.add_argument('--sic', required=True, help='SIC code to process')
    parser.add_argument('--tickers', default='tickers.txt', help='Ticker database file')
    parser.add_argument('--output', help='Output CSV file')
    args = parser.parse_args()
    
    # Use args.sic, args.tickers, args.output

# 2. Configuration file support
import configparser

config = configparser.ConfigParser()
config.read('config.ini')

sic_codes = config.get('DEFAULT', 'sic_codes').split(',')
output_dir = config.get('DEFAULT', 'output_directory')

# 3. Multiple ticker source support
def load_ticker_sources():
    sources = [
        'nasdaq_tickers.txt',
        'nyse_tickers.txt', 
        'sec_tickers.txt'
    ]
    combined_df = pd.DataFrame()
    for source in sources:
        if os.path.exists(source):
            df = pd.read_csv(source, delimiter='|', names=['Ticker', 'Company'])
            combined_df = pd.concat([combined_df, df])
    return combined_df.drop_duplicates()
```

## License and Disclaimer

This tool is provided for educational and research purposes. **Important considerations:**

- ⚠️ **Web Scraping**: Respect SEC website terms of service
- ⚠️ **Rate Limiting**: Be considerate of server resources  
- ⚠️ **Data Accuracy**: Verify matches independently for critical applications
- ⚠️ **Maintenance**: SEC website structure may change without notice

**User-Agent**: Update the User-Agent string to reflect your actual contact information and use case.

---

*For questions, improvements, or issues, please ensure compliance with SEC website policies and consider using official SEC APIs where available.*
