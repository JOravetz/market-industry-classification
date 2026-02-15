# SIC Code Parser Documentation

A Python tool that downloads and extracts Standard Industrial Classification (SIC) codes from the SEC.gov website and converts them to CSV format for analysis and processing.

## Overview

The SIC Code Parser automatically fetches the latest SIC code data from the U.S. Securities and Exchange Commission (SEC) and converts it into a clean, structured CSV file. This is particularly useful for financial analysis, stock screening, and industry classification tasks.

## Features

- 🔄 **Automatic Download**: Fetches data directly from SEC.gov with proper compliance headers
- 📊 **Clean CSV Output**: Structured data with SIC codes, responsible offices, and industry titles
- 🛡️ **SEC Compliant**: Includes proper User-Agent headers and rate limiting
- 🔄 **Robust Error Handling**: Retry logic with progressive backoff for network issues
- 🎯 **Dual Parsing**: Uses both BeautifulSoup and regex fallback for maximum reliability
- 💾 **Debug Support**: Option to save raw HTML for troubleshooting

## Installation

### Using UV (Recommended)

[UV](https://github.com/astral-sh/uv) is a fast Python package installer and resolver. It's the modern replacement for pip and pip-tools.

```bash
# Install UV if you haven't already
curl -LsSf https://astral.sh/uv/install.sh | sh

# Install required dependencies
uv add requests beautifulsoup4
```

### Alternative Installation Methods

```bash
# Using pip
pip install requests beautifulsoup4

# Using conda
conda install requests beautifulsoup4
```

## Quick Start

### Download and Parse SIC Codes

```bash
# Basic usage - downloads from SEC.gov and creates CSV
uv run python sic_parser.py sic_codes.csv
```

### With Custom User Agent

```bash
# Include your contact information (recommended for compliance)
uv run python sic_parser.py sic_codes.csv "MyCompany/1.0 (+mailto:me@company.com)"
```

### Save HTML Source for Debugging

```bash
# Keep a copy of the downloaded HTML file
uv run python sic_parser.py sic_codes.csv --save-html
```

## Usage

### Command Line Syntax

```bash
uv run python sic_parser.py <output_csv_file> [user_agent] [--save-html]
```

### Parameters

| Parameter | Required | Description |
|-----------|----------|-------------|
| `output_csv_file` | ✅ Yes | Path where the CSV file will be saved |
| `user_agent` | ❌ No | Custom User-Agent string (should include contact info) |
| `--save-html` | ❌ No | Flag to save the downloaded HTML file for debugging |

### Examples

#### Basic Usage
```bash
# Download and parse SIC codes to 'sic_codes.csv'
uv run python sic_parser.py sic_codes.csv
```

#### Production Usage with Contact Info
```bash
# Recommended for automated systems
uv run python sic_parser.py sic_codes.csv "DataProcessor/2.1 (+mailto:admin@yourcompany.com)"
```

#### Development/Debug Mode
```bash
# Save HTML source and use custom user agent
uv run python sic_parser.py sic_codes.csv "DevBot/1.0 (+mailto:dev@company.com)" --save-html
```

#### Legacy Mode (Parse Existing HTML)
```bash
# Parse a previously downloaded HTML file
uv run python sic_parser.py existing_sic_data.html output.csv
```

## Output Format

The script generates a CSV file with the following structure:

```csv
"SIC_Code","Office","Industry_Title"
"8742","Office of Trade & Services","SERVICES-MANAGEMENT CONSULTING SERVICES"
"8744","Office of Trade & Services","SERVICES-FACILITIES SUPPORT MANAGEMENT SERVICES"
"8880","Office of International Corp Fin","AMERICAN DEPOSITARY RECEIPTS"
```

### CSV Columns

| Column | Description | Example |
|--------|-------------|---------|
| `SIC_Code` | 4-digit Standard Industrial Classification code | `2834` |
| `Office` | SEC office responsible for reviewing companies in this industry | `Office of Life Sciences` |
| `Industry_Title` | Descriptive name of the industry category | `PHARMACEUTICAL PREPARATIONS` |

## Integration Examples

### With Bash Scripts

```bash
#!/bin/bash

# Download SIC codes as part of a larger data pipeline
download_sic_codes() {
    local output_file="data/sic_codes.csv"
    local user_agent="StockAnalyzer/1.0 (+mailto:analyst@firm.com)"
    
    echo "Downloading SIC codes..."
    uv run python sic_parser.py "$output_file" "$user_agent"
    
    if [[ $? -eq 0 ]]; then
        echo "✅ SIC codes downloaded successfully"
        return 0
    else
        echo "❌ Failed to download SIC codes"
        return 1
    fi
}

# Use in your main script
download_sic_codes
```

### With Python

```python
import subprocess
import pandas as pd

def get_sic_codes():
    """Download and load SIC codes into a pandas DataFrame"""
    
    # Download using the parser
    result = subprocess.run([
        'uv', 'run', 'python', 'sic_parser.py', 
        'temp_sic.csv', 
        'DataAnalyzer/1.0 (+mailto:analyst@company.com)'
    ], capture_output=True, text=True)
    
    if result.returncode != 0:
        raise Exception(f"Failed to download SIC codes: {result.stderr}")
    
    # Load into DataFrame
    df = pd.read_csv('temp_sic.csv')
    return df

# Usage
sic_df = get_sic_codes()
print(f"Loaded {len(sic_df)} SIC codes")
```

## Error Handling

The script includes comprehensive error handling:

### Network Issues
- **Timeouts**: 30-second timeout with 3 retries
- **Rate Limiting**: Progressive backoff (2, 4, 6 seconds)
- **HTTP Errors**: Graceful handling of 4xx/5xx responses

### Parsing Issues
- **Fallback Parser**: If BeautifulSoup fails, falls back to regex parsing
- **Malformed HTML**: Handles missing tables or irregular structure
- **Empty Results**: Validates that data was actually extracted

### Common Error Messages

| Error | Cause | Solution |
|-------|-------|----------|
| `Request Rate Threshold Exceeded` | Too many requests to SEC.gov | Wait and retry, ensure proper User-Agent |
| `No table found in HTML content` | Website structure changed | Check SEC.gov manually, report issue |
| `Failed to fetch SIC codes after all retries` | Network connectivity issues | Check internet connection, try again later |

## SEC Compliance

The script is designed to comply with SEC.gov's Fair Access Policy:

### Required Headers
- **User-Agent**: Must include application name and contact information
- **Accept**: Proper content type negotiation
- **Rate Limiting**: Respects server load with delays between retries

### Best Practices
```bash
# ✅ Good - includes contact info
"MyApp/1.0 (+mailto:contact@company.com)"

# ❌ Bad - generic user agent
"Mozilla/5.0 (compatible)"
```

## Troubleshooting

### Script Won't Run
```bash
# Check UV installation
uv --version

# Install dependencies
uv add requests beautifulsoup4

# Check Python version (3.7+ required)
python --version
```

### Download Fails
```bash
# Try with debug mode
uv run python sic_parser.py sic_codes.csv --save-html

# Check the saved HTML file for error messages
cat sic_codes_source.html
```

### Empty CSV Output
```bash
# Verify the downloaded HTML contains a table
grep "<table" sic_codes_source.html

# Check for SEC error messages
grep -i "error\|threshold\|blocked" sic_codes_source.html
```

## Advanced Usage

### Automation with Cron

```bash
# Add to crontab for daily updates
0 2 * * * cd /path/to/script && uv run python sic_parser.py data/sic_codes.csv "AutoUpdater/1.0 (+mailto:admin@company.com)" >> logs/sic_update.log 2>&1
```

### Data Pipeline Integration

```python
# pipeline.py
import subprocess
from pathlib import Path

def update_sic_data():
    """Update SIC codes as part of larger data pipeline"""
    
    output_file = Path("data/sic_codes.csv")
    user_agent = "DataPipeline/2.0 (+mailto:data@company.com)"
    
    try:
        result = subprocess.run([
            'uv', 'run', 'python', 'sic_parser.py',
            str(output_file), user_agent
        ], check=True, capture_output=True, text=True)
        
        print(f"✅ SIC codes updated: {output_file}")
        return True
        
    except subprocess.CalledProcessError as e:
        print(f"❌ SIC update failed: {e.stderr}")
        return False

if __name__ == "__main__":
    update_sic_data()
```

## License and Disclaimer

This tool is provided for educational and research purposes. When using this script:

- ✅ **Do**: Include proper contact information in User-Agent
- ✅ **Do**: Respect SEC.gov's rate limits and fair access policy  
- ✅ **Do**: Use for legitimate research, analysis, and compliance purposes
- ❌ **Don't**: Use for high-frequency automated requests
- ❌ **Don't**: Redistribute SEC data without proper attribution

The SIC code data belongs to the U.S. Securities and Exchange Commission. Always verify data accuracy for production use.

## Support

For issues, suggestions, or contributions:

1. **Check Troubleshooting**: Review the troubleshooting section above
2. **Verify SEC Compliance**: Ensure you're using proper User-Agent headers
3. **Test Network**: Confirm you can access SEC.gov directly in a browser
4. **Check Logs**: Use `--save-html` flag to debug parsing issues

---

*Last updated: [Current Date] | Compatible with Python 3.7+ | SEC.gov compliant*
