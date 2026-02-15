# SEC API Update Tool Documentation

A robust Python tool for fetching and maintaining comprehensive SEC company data with SIC (Standard Industrial Classification) codes. This enterprise-grade solution handles thousands of companies with automatic error recovery, data validation, and checkpoint functionality.

## Overview

The SEC API Update Tool provides automated data synchronization between the SEC's official company database and your local data systems. It fetches complete company profiles including:

- 📊 **Company Information**: Names, CIK numbers, tickers, exchanges
- 🏭 **Industry Classification**: SIC codes for sector analysis  
- ✅ **Data Validation**: Ensures completeness and accuracy
- 🔄 **Checkpoint Recovery**: Resume interrupted updates
- 📈 **Progress Tracking**: Real-time processing status
- 🛡️ **Error Handling**: Comprehensive retry logic and rate limiting

## Features

- 🚀 **Asynchronous Processing**: High-performance concurrent data fetching
- 📋 **Data Completeness**: Strict validation ensures all required fields are present
- 🔄 **Checkpoint System**: Resume from interruptions without data loss
- 📊 **Comprehensive Reporting**: Detailed success/failure analysis
- ⚡ **Rate Limiting**: SEC-compliant request throttling
- 🛠️ **Error Recovery**: Automatic retries with exponential backoff
- 📁 **Organized Output**: Separate files for complete and incomplete data
- 📝 **Detailed Logging**: Full audit trail with timestamps

## Prerequisites

### Required Dependencies

Install using UV (recommended):
```bash
# Install UV if not already installed
curl -LsSf https://astral.sh/uv/install.sh | sh

# Install dependencies
uv add requests pandas aiohttp pathlib
```

Alternative installation:
```bash
pip install requests pandas aiohttp pathlib
```

### System Requirements
- **Python 3.7+** with asyncio support
- **Internet connection** for SEC API access
- **Disk space** for output files (typically 5-50MB depending on data size)
- **Memory** requirements scale with batch size (default settings use ~100MB)

## Installation & Setup

### Quick Setup
```bash
# Create project directory
mkdir sec-data-updater
cd sec-data-updater

# Download the script
# (assuming you have SEC_api_update.py)

# Create output directory
mkdir output logs

# Test run (dry run to check dependencies)
uv run python SEC_api_update.py
```

### Verify Installation
```bash
# Check dependencies
python -c "import requests, pandas, aiohttp, asyncio; print('All dependencies available')"

# Test SEC connectivity
curl -H "User-Agent: your-email@domain.com" \
     "https://www.sec.gov/files/company_tickers_exchange.json" | head -20
```

## Usage

### Basic Execution
```bash
# Standard update - fetches all SEC company data
uv run python SEC_api_update.py
```

### Command Line Options
The script currently runs with sensible defaults, but you can modify behavior by editing configuration variables in the script:

| Configuration | Default | Description |
|---------------|---------|-------------|
| `batch_size` | 50 | Companies processed concurrently |
| `checkpoint_interval` | 100 | How often to save progress |
| `output_dir` | `'output'` | Directory for result files |
| `retries` | 3 | API retry attempts per company |
| `delay` | 1 second | Base delay between retries |

### Examples

#### First-Time Full Update
```bash
# Complete data fetch (typically takes 10-30 minutes)
uv run python SEC_api_update.py

# Monitor progress in real-time
tail -f logs/sec_update.log
```

#### Resume Interrupted Update
```bash
# The script automatically detects and resumes from checkpoints
uv run python SEC_api_update.py

# Checkpoint file: output/sec_data_checkpoint.json
```

#### Custom Configuration
```python
# Edit SEC_api_update.py to customize
updater = SECDataUpdater(output_dir='custom_output')

# Or modify batch processing
complete_companies, incomplete_companies = asyncio.run(
    self.update_sec_data_async(companies, batch_size=25, checkpoint_interval=50)
)
```

## Output Files

### File Structure
```
output/
├── sec_data_complete_YYYYMMDD_HHMMSS.csv    # Successfully processed companies
├── sec_data_incomplete_YYYYMMDD_HHMMSS.csv  # Companies with missing data
├── update_summary_YYYYMMDD_HHMMSS.txt       # Processing summary report
└── sec_data_checkpoint.json                 # Progress checkpoint (temporary)

logs/
└── sec_update.log                           # Detailed processing log
```

### Complete Data File Format
**File**: `sec_data_complete_YYYYMMDD_HHMMSS.csv`
**Format**: Pipe-delimited (`|`) with quoted fields

```csv
"cik"|"name"|"ticker"|"exchange"|"sic"|"error_message"
"320193"|"Apple Inc."|"AAPL"|"Nasdaq"|"3571"|
"789019"|"Microsoft Corporation"|"MSFT"|"Nasdaq"|"7372"|
"1652044"|"Alphabet Inc."|"GOOGL"|"Nasdaq"|"7372"|
```

**Columns:**
- **cik**: SEC Central Index Key (unique company identifier)
- **name**: Official company name as registered with SEC
- **ticker**: Stock trading symbol
- **exchange**: Primary trading exchange
- **sic**: Standard Industrial Classification code
- **error_message**: Empty for complete records

### Incomplete Data File Format
**File**: `sec_data_incomplete_YYYYMMDD_HHMMSS.csv`

Contains companies that couldn't be fully processed:
```csv
"cik"|"name"|"ticker"|"exchange"|"sic"|"error_message"
"123456"|"Example Corp"|"EXAM"|"NYSE"||"No SIC code available"
"789012"|"Test Company"|"TEST"|"Nasdaq"||"Rate limit exceeded"
```

### Summary Report Format
**File**: `update_summary_YYYYMMDD_HHMMSS.txt`

```
SEC Data Update Summary
======================
Update completed at: 2024-12-28 15:30:45

Total companies processed: 12,847
Complete records: 11,923 (92.8%)
Incomplete records: 924 (7.2%)

Common error types:
- No SIC code available: 650 occurrences
- Rate limit exceeded: 89 occurrences  
- HTTP Status 404: 185 occurrences
```

## Data Validation & Quality

### Required Fields Validation
The tool enforces strict data completeness requirements:

| Field | Validation | Example |
|-------|------------|---------|
| **CIK** | Must be present and non-empty | `"320193"` |
| **Company Name** | Must be present and non-empty | `"Apple Inc."` |
| **Ticker** | Must be present and non-empty | `"AAPL"` |
| **Exchange** | Must be present and non-empty | `"Nasdaq"` |
| **SIC** | Must be present, non-empty, not "N/A" | `"3571"` |

### Data Quality Features
- **Duplicate Detection**: CIK uniqueness validation
- **Format Consistency**: Standardized field formatting
- **Error Categorization**: Detailed failure reason tracking
- **Completeness Scoring**: Percentage of successful retrievals

## Performance & Scalability

### Processing Speed
- **Typical Performance**: 2,000-5,000 companies per minute
- **Total Time**: 10-30 minutes for full SEC database (~13,000 companies)
- **Memory Usage**: ~100MB during processing
- **Network Usage**: ~50-100MB download

### Optimization Settings

#### For High-Speed Processing
```python
# Increase batch size and concurrency
complete_companies, incomplete_companies = asyncio.run(
    self.update_sec_data_async(companies, batch_size=100, checkpoint_interval=200)
)

# Adjust connector limits
conn = aiohttp.TCPConnector(limit=100)  # More concurrent connections
```

#### For Rate-Limited Environments
```python
# Reduce batch size and add delays
complete_companies, incomplete_companies = asyncio.run(
    self.update_sec_data_async(companies, batch_size=20, checkpoint_interval=50)
)

# Increase delay between requests
await asyncio.sleep(0.2)  # 200ms between requests
```

### Checkpoint System
The tool automatically saves progress every 100 processed companies:
- **Resume Capability**: Restart from last checkpoint
- **Data Integrity**: No duplicate processing
- **Progress Visibility**: Track completion percentage

## Error Handling & Recovery

### Common Error Types

| Error | Cause | Resolution |
|-------|-------|------------|
| **No SIC code available** | Company hasn't filed SIC data | Normal - some companies don't have SIC codes |
| **Rate limit exceeded** | Too many requests to SEC | Automatic retry with backoff |
| **HTTP Status 404** | Company data not found | Company may be delisted or CIK invalid |
| **HTTP Status 429** | API rate limiting | Automatic retry with increasing delays |
| **Connection timeout** | Network issues | Automatic retry up to 3 times |

### Retry Logic
```python
# Automatic retry with exponential backoff
for attempt in range(retries):  # Default: 3 retries
    try:
        # API call
        break
    except Exception:
        if attempt < retries - 1:
            await asyncio.sleep(delay * (attempt + 1))  # 1s, 2s, 3s delays
```

### Manual Recovery
```bash
# Check for interrupted updates
ls -la output/sec_data_checkpoint.json

# Resume from checkpoint
uv run python SEC_api_update.py

# Force fresh start (delete checkpoint)
rm output/sec_data_checkpoint.json
uv run python SEC_api_update.py
```

## Integration Examples

### Daily Automation
```bash
#!/bin/bash
# Daily SEC data update script

cd /path/to/sec-updater

echo "Starting daily SEC update: $(date)"

# Run update
uv run python SEC_api_update.py

# Check if successful
if [ $? -eq 0 ]; then
    echo "✅ SEC update completed successfully"
    
    # Archive old files
    mkdir -p archive/$(date +%Y%m)
    mv output/sec_data_complete_*.csv archive/$(date +%Y%m)/ 2>/dev/null
    
    # Notify success
    echo "Daily SEC update completed successfully" | \
        mail -s "SEC Data Update - Success" admin@company.com
else
    echo "❌ SEC update failed"
    
    # Send failure notification
    echo "SEC data update failed. Check logs for details." | \
        mail -s "SEC Data Update - FAILED" admin@company.com
fi
```

### Python Integration
```python
import subprocess
import pandas as pd
from pathlib import Path

def update_and_load_sec_data():
    """Update SEC data and load into DataFrame"""
    
    # Run the updater
    result = subprocess.run([
        'uv', 'run', 'python', 'SEC_api_update.py'
    ], capture_output=True, text=True)
    
    if result.returncode != 0:
        raise Exception(f"SEC update failed: {result.stderr}")
    
    # Find the latest complete data file
    output_dir = Path('output')
    complete_files = list(output_dir.glob('sec_data_complete_*.csv'))
    
    if not complete_files:
        raise Exception("No complete data files found")
    
    latest_file = max(complete_files, key=lambda x: x.stat().st_mtime)
    
    # Load data
    df = pd.read_csv(latest_file, sep='|', quoting=1)  # QUOTE_ALL
    print(f"Loaded {len(df)} companies from {latest_file.name}")
    
    return df

# Usage
try:
    companies_df = update_and_load_sec_data()
    print(f"Available SIC codes: {companies_df['sic'].nunique()}")
except Exception as e:
    print(f"Error: {e}")
```

### Database Integration
```python
import sqlite3
import pandas as pd

def load_sec_data_to_database():
    """Load SEC data into SQLite database"""
    
    # Update data first
    update_and_load_sec_data()
    
    # Connect to database
    conn = sqlite3.connect('companies.db')
    
    # Load latest data
    output_dir = Path('output')
    latest_file = max(output_dir.glob('sec_data_complete_*.csv'), 
                     key=lambda x: x.stat().st_mtime)
    
    df = pd.read_csv(latest_file, sep='|', quoting=1)
    
    # Create table and insert data
    df.to_sql('companies', conn, if_exists='replace', index=False)
    
    conn.execute("""
        CREATE INDEX IF NOT EXISTS idx_ticker ON companies(ticker);
        CREATE INDEX IF NOT EXISTS idx_sic ON companies(sic);
        CREATE INDEX IF NOT EXISTS idx_cik ON companies(cik);
    """)
    
    conn.commit()
    conn.close()
    
    print(f"Loaded {len(df)} companies into database")

# Usage
load_sec_data_to_database()
```

## Monitoring & Maintenance

### Log Analysis
```bash
# Monitor progress in real-time
tail -f logs/sec_update.log

# Check for errors
grep -i error logs/sec_update.log

# View completion statistics  
grep "Complete records\|Incomplete records" output/update_summary_*.txt | tail -5
```

### Data Quality Checks
```bash
# Check data completeness
python3 -c "
import pandas as pd
from pathlib import Path

files = list(Path('output').glob('sec_data_complete_*.csv'))
if files:
    latest = max(files, key=lambda x: x.stat().st_mtime)
    df = pd.read_csv(latest, sep='|', quoting=1)
    print(f'Companies: {len(df)}')
    print(f'Unique SICs: {df[\"sic\"].nunique()}')
    print(f'Missing SICs: {df[\"sic\"].isna().sum()}')
    print(f'Exchanges: {df[\"exchange\"].value_counts()}')
"
```

### Cleanup & Archival
```bash
# Archive old files (keep last 5)
cd output
ls -t sec_data_complete_*.csv | tail -n +6 | xargs rm -f
ls -t sec_data_incomplete_*.csv | tail -n +6 | xargs rm -f
ls -t update_summary_*.txt | tail -n +6 | xargs rm -f

# Compress archives
gzip sec_data_complete_$(date -d '1 month ago' +%Y%m)*.csv 2>/dev/null
```

## Troubleshooting

### Common Issues

#### Script Won't Start
```bash
# Check Python version
python --version  # Should be 3.7+

# Verify dependencies
uv run python -c "import requests, pandas, aiohttp; print('OK')"

# Check permissions
ls -la SEC_api_update.py
chmod +x SEC_api_update.py
```

#### Network/API Issues
```bash
# Test SEC connectivity
curl -v "https://www.sec.gov/files/company_tickers_exchange.json" | head -10

# Check if SEC.gov is accessible
ping www.sec.gov

# Verify User-Agent header (some firewalls block generic requests)
curl -H "User-Agent: your-email@domain.com" "https://www.sec.gov/files/company_tickers_exchange.json"
```

#### Performance Issues
```bash
# Monitor memory usage
/usr/bin/time -v uv run python SEC_api_update.py

# Check disk space
df -h output/

# Monitor network bandwidth
nethogs  # or iftop
```

#### Data Quality Issues
```bash
# Check for corrupted files
head -5 output/sec_data_complete_*.csv

# Validate CSV format
python -c "
import pandas as pd
try:
    df = pd.read_csv('output/sec_data_complete_latest.csv', sep='|', quoting=1)
    print(f'✅ File valid: {len(df)} rows')
except Exception as e:
    print(f'❌ File corrupt: {e}')
"
```

### Debug Mode
Enable detailed debugging by modifying the script:
```python
# Change logging level
logger.setLevel(logging.DEBUG)

# Add more detailed output
print(f"Processing company: {company.name} (CIK: {company.cik})")
```

## Scheduling & Automation

### Cron Jobs
```bash
# Edit crontab
crontab -e

# Daily update at 2 AM
0 2 * * * cd /path/to/sec-updater && /usr/local/bin/uv run python SEC_api_update.py >> logs/cron.log 2>&1

# Weekly update on Sundays at 1 AM
0 1 * * 0 cd /path/to/sec-updater && /usr/local/bin/uv run python SEC_api_update.py

# Monthly comprehensive update (first day of month)
0 3 1 * * cd /path/to/sec-updater && rm -f output/sec_data_checkpoint.json && /usr/local/bin/uv run python SEC_api_update.py
```

### Systemd Service
```ini
# /etc/systemd/system/sec-updater.service
[Unit]
Description=SEC Data Updater
After=network.target

[Service]
Type=oneshot
User=datauser
WorkingDirectory=/opt/sec-updater
ExecStart=/usr/local/bin/uv run python SEC_api_update.py
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
```

```bash
# Enable and start service
sudo systemctl enable sec-updater.service
sudo systemctl start sec-updater.service

# Check status
sudo systemctl status sec-updater.service
```

## Best Practices

### Data Management
- ✅ **Regular Updates**: Run daily or weekly to maintain currency
- ✅ **Archive Strategy**: Keep historical data for trend analysis
- ✅ **Backup Critical Data**: SEC data changes frequently
- ✅ **Monitor Quality**: Track completion rates over time

### Performance Optimization  
- ✅ **Batch Size Tuning**: Adjust based on network and system performance
- ✅ **Rate Limiting**: Respect SEC API guidelines
- ✅ **Resource Monitoring**: Watch memory and network usage
- ✅ **Checkpoint Intervals**: Balance between recovery granularity and I/O overhead

### Security & Compliance
- ✅ **User-Agent Headers**: Always include contact information
- ✅ **Rate Limiting**: Avoid overwhelming SEC servers
- ✅ **Data Privacy**: Handle company data appropriately
- ✅ **Access Logs**: Maintain audit trails for compliance

### Error Handling
- ✅ **Graceful Degradation**: Continue processing despite individual failures
- ✅ **Retry Logic**: Implement exponential backoff for transient errors
- ✅ **Error Categorization**: Understand different failure modes
- ✅ **Alert Systems**: Notify administrators of systematic issues

## FAQ

### Q: How often should I update SEC data?
**A:** For most applications, weekly updates are sufficient. Companies don't change SIC codes frequently. For high-frequency trading or real-time applications, daily updates may be warranted.

### Q: What happens if the script is interrupted?
**A:** The script automatically saves checkpoints every 100 companies. Simply restart the script and it will resume from the last checkpoint.

### Q: Why are some companies marked as incomplete?
**A:** Common reasons include:
- Company hasn't filed SIC code with SEC
- Company was recently delisted
- CIK number is invalid or outdated
- Temporary API issues

### Q: Can I customize the output format?
**A:** Yes, modify the `save_results` method to change delimiters, file formats, or add additional fields.

### Q: Is there a rate limit on SEC API calls?
**A:** The SEC doesn't publish official rate limits, but the script implements conservative throttling (100ms between requests) to be respectful.

## License and Disclaimer

This tool is provided for educational and research purposes. **Important considerations:**

- ⚠️ **Data Accuracy**: Verify critical data independently
- ⚠️ **API Terms**: Comply with SEC.gov terms of service  
- ⚠️ **Rate Limiting**: Be respectful of SEC server resources
- ⚠️ **Data Usage**: Ensure compliance with your organization's data policies

**Contact Information**: The script uses `jjoravet@yahoo.com` as the User-Agent. Replace with your actual contact information for production use.

---

*For questions, improvements, or issues, please contact the script maintainer or consult the SEC developer resources at [sec.gov/developer](https://www.sec.gov/developer).*
