# OSHA SIC Data Scraper Documentation

An advanced web scraping tool that extracts comprehensive Standard Industrial Classification (SIC) code data from the U.S. Occupational Safety and Health Administration (OSHA) website using Selenium automation. This tool provides an alternative source for SIC code information with detailed industry descriptions.

## Overview

The OSHA SIC Data Scraper automates the process of collecting complete SIC code datasets from OSHA's official SIC manual. It addresses the challenge of obtaining comprehensive, structured SIC data by:

- 🤖 **Automated Web Navigation**: Uses Selenium to interact with dynamic web content
- 📊 **Complete Data Extraction**: Collects all SIC codes and descriptions from OSHA's database
- 🛡️ **Anti-Detection Measures**: Implements sophisticated techniques to avoid bot detection
- 💾 **Progress Persistence**: Automatically saves progress to prevent data loss
- 📋 **Structured Output**: Generates clean CSV and JSON formats for analysis
- 🔄 **Error Recovery**: Robust handling of network issues and page loading problems

## Features

- 🚀 **Selenium-Powered**: Advanced web automation with Chrome WebDriver
- 🕷️ **Intelligent Scraping**: Handles dynamic content and JavaScript-rendered pages
- 📈 **Progress Tracking**: Real-time logging and checkpoint functionality
- 🎯 **Multi-Format Output**: CSV for analysis, JSON for programming integration
- 🛠️ **Anti-Bot Protection**: User-agent rotation and human-like behavior simulation
- 📁 **Data Validation**: Ensures completeness and accuracy of extracted data
- 🔧 **Configurable Delays**: Respectful scraping with randomized timing
- 📝 **Comprehensive Logging**: Detailed debug information and error tracking

## Why Use OSHA as a SIC Source?

### Advantages Over SEC Data
- **Complete Coverage**: OSHA maintains comprehensive SIC descriptions for workplace safety
- **Detailed Descriptions**: More descriptive industry classifications than basic SEC listings
- **Alternative Source**: Provides data redundancy when SEC sources are unavailable
- **Regulatory Perspective**: Offers workplace safety context for industry classifications

### Use Cases
- **Data Validation**: Cross-reference SEC SIC data with OSHA descriptions
- **Industry Research**: Get detailed explanations of SIC code meanings
- **Compliance Analysis**: Understand workplace safety requirements by industry
- **Academic Research**: Access authoritative government SIC classifications

## Prerequisites

### Required Dependencies

Install using UV (recommended):
```bash
# Install UV if not already installed
curl -LsSf https://astral.sh/uv/install.sh | sh

# Install dependencies
uv add selenium pandas webdriver-manager
```

Alternative installation:
```bash
pip install selenium pandas webdriver-manager
```

### System Requirements
- **Python 3.7+** with standard library modules
- **Google Chrome Browser** (latest version recommended)
- **ChromeDriver** (automatically managed by webdriver-manager)
- **Internet connection** for OSHA website access
- **4GB+ RAM** recommended for Chrome automation
- **Disk space** for output files (~5-15MB)

### Chrome Browser Setup
```bash
# Ubuntu/Debian
sudo apt update
sudo apt install google-chrome-stable

# macOS (using Homebrew)
brew install --cask google-chrome

# Windows
# Download and install from: https://www.google.com/chrome/
```

## Installation & Setup

### Quick Setup
```bash
# Create project directory
mkdir osha-sic-scraper
cd osha-sic-scraper

# Download the script
# (assuming you have SIC_data_scraper_from_OSHA.py)

# Create logs directory
mkdir -p logs

# Test installation
uv run python SIC_data_scraper_from_OSHA.py --help 2>/dev/null || echo "Script ready to run"
```

### Verify Installation
```bash
# Check dependencies
python -c "import selenium, pandas; print('Dependencies installed successfully')"

# Verify Chrome installation
google-chrome --version

# Test WebDriver manager
python -c "from webdriver_manager.chrome import ChromeDriverManager; print('WebDriver manager working')"
```

## Usage

### Basic Execution
```bash
# Run the complete SIC data extraction
uv run python SIC_data_scraper_from_OSHA.py
```

### Understanding the Process
The scraper follows this workflow:
1. **Initialize Chrome WebDriver** with anti-detection settings
2. **Navigate to OSHA SIC Manual** at osha.gov/data/sic-manual
3. **Extract Division Links** from the main index page
4. **Visit Each Division** and extract SIC codes and descriptions
5. **Save Progress** continuously to prevent data loss
6. **Generate Output Files** in CSV and JSON formats

### Expected Runtime
- **Total Time**: 15-45 minutes (depending on network speed)
- **Data Volume**: ~1,000 SIC codes across 10 major divisions
- **Network Requests**: 100-200 page loads with respectful delays

## Output Files

### Primary Data File
**File**: `sic_manual_data.csv`
**Format**: CSV with headers

```csv
sic_code,description,source_url
0111,Wheat,"https://www.osha.gov/data/sic-manual/sic/01"
0112,Rice,"https://www.osha.gov/data/sic-manual/sic/01"
0115,Corn,"https://www.osha.gov/data/sic-manual/sic/01"
0116,Soybeans,"https://www.osha.gov/data/sic-manual/sic/01"
```

**Columns**:
- **sic_code**: Standard Industrial Classification number
- **description**: Detailed industry description from OSHA
- **source_url**: URL where the data was extracted from

### Progress Checkpoint File
**File**: `sic_data_progress.json`
**Purpose**: Automatic progress saving to prevent data loss

```json
[
  {
    "sic_code": "0111",
    "description": "Wheat",
    "source_url": "https://www.osha.gov/data/sic-manual/sic/01"
  },
  {
    "sic_code": "0112", 
    "description": "Rice",
    "source_url": "https://www.osha.gov/data/sic-manual/sic/01"
  }
]
```

### Log Files
**File**: `scraper_detailed.log`
**Content**: Comprehensive execution logs

```
2024-12-28 14:30:15,123 - INFO - WebDriver setup completed successfully
2024-12-28 14:30:20,456 - INFO - Accessing main page: https://www.osha.gov/data/sic-manual
2024-12-28 14:30:25,789 - INFO - Found 10 division links
2024-12-28 14:30:30,012 - INFO - Processing division 1/10
2024-12-28 14:30:35,345 - INFO - Extracted 85 entries from division page
```

## Data Quality & Validation

### Data Completeness Check
```python
import pandas as pd
import json

def validate_sic_data():
    """Validate the completeness and quality of scraped SIC data"""
    
    # Load the CSV data
    try:
        df = pd.read_csv('sic_manual_data.csv')
        print(f"✅ Successfully loaded {len(df)} SIC codes")
    except FileNotFoundError:
        print("❌ SIC data file not found. Run the scraper first.")
        return
    
    # Check for required columns
    required_columns = ['sic_code', 'description', 'source_url']
    missing_columns = [col for col in required_columns if col not in df.columns]
    
    if missing_columns:
        print(f"❌ Missing columns: {missing_columns}")
    else:
        print("✅ All required columns present")
    
    # Check for empty values
    empty_codes = df['sic_code'].isna().sum()
    empty_descriptions = df['description'].isna().sum()
    empty_urls = df['source_url'].isna().sum()
    
    print(f"Data Quality Report:")
    print(f"  Empty SIC codes: {empty_codes}")
    print(f"  Empty descriptions: {empty_descriptions}")  
    print(f"  Empty URLs: {empty_urls}")
    
    # Check SIC code format
    invalid_codes = 0
    for code in df['sic_code']:
        if not str(code).isdigit() or len(str(code)) < 2:
            invalid_codes += 1
    
    print(f"  Invalid SIC code formats: {invalid_codes}")
    
    # Division analysis
    divisions = {}
    for code in df['sic_code']:
        division = str(code)[0] if len(str(code)) > 0 else 'Unknown'
        divisions[division] = divisions.get(division, 0) + 1
    
    print(f"Division distribution: {dict(sorted(divisions.items()))}")
    
    # Sample data preview
    print(f"\nSample data:")
    print(df.head(3).to_string(index=False))

# Run validation
# validate_sic_data()
```

### Cross-Reference with SEC Data
```python
def compare_with_sec_data(sec_file_path):
    """Compare OSHA SIC data with SEC SIC data for validation"""
    
    # Load OSHA data
    osha_df = pd.read_csv('sic_manual_data.csv')
    osha_codes = set(osha_df['sic_code'].astype(str))
    
    # Load SEC data (assuming it has a 'sic' column)
    sec_df = pd.read_csv(sec_file_path, sep='|')  # Assuming pipe-delimited
    sec_codes = set(sec_df['sic'].astype(str))
    
    # Find differences
    only_in_osha = osha_codes - sec_codes
    only_in_sec = sec_codes - osha_codes
    common_codes = osha_codes & sec_codes
    
    print(f"Comparison Report:")
    print(f"  OSHA SIC codes: {len(osha_codes)}")
    print(f"  SEC SIC codes: {len(sec_codes)}")
    print(f"  Common codes: {len(common_codes)}")
    print(f"  Only in OSHA: {len(only_in_osha)}")
    print(f"  Only in SEC: {len(only_in_sec)}")
    
    if only_in_osha:
        print(f"  Sample OSHA-only codes: {list(only_in_osha)[:10]}")
    
    if only_in_sec:
        print(f"  Sample SEC-only codes: {list(only_in_sec)[:10]}")

# Usage
# compare_with_sec_data('sec_data_complete.csv')
```

## Advanced Configuration

### Customizing Scraper Behavior

```python
class CustomOSHASeleniumScraper(OSHASeleniumScraper):
    """Extended scraper with additional configuration options"""
    
    def __init__(self, headless=True, custom_delay_range=(1, 3)):
        super().__init__()
        self.headless = headless
        self.delay_range = custom_delay_range
        self.setup_custom_driver()
    
    def setup_custom_driver(self):
        """Setup driver with custom options"""
        chrome_options = Options()
        
        if self.headless:
            chrome_options.add_argument('--headless')
        
        # Add custom options for different environments
        chrome_options.add_argument('--window-size=1920,1080')
        chrome_options.add_argument('--disable-web-security')
        chrome_options.add_argument('--allow-running-insecure-content')
        
        # Rest of setup...
    
    def custom_random_delay(self):
        """Use custom delay range"""
        min_delay, max_delay = self.delay_range
        delay = random.uniform(min_delay, max_delay)
        time.sleep(delay)

# Usage
# scraper = CustomOSHASeleniumScraper(headless=False, custom_delay_range=(2, 5))
```

### Environment-Specific Configurations

#### Docker Environment
```python
def setup_docker_driver(self):
    """Setup Chrome driver for Docker environment"""
    chrome_options = Options()
    chrome_options.add_argument('--headless')
    chrome_options.add_argument('--no-sandbox')
    chrome_options.add_argument('--disable-dev-shm-usage')
    chrome_options.add_argument('--disable-gpu')
    chrome_options.add_argument('--remote-debugging-port=9222')
    chrome_options.add_argument('--disable-extensions')
    chrome_options.add_argument('--disable-plugins')
    chrome_options.add_argument('--disable-images')
    
    # Use specific Chrome binary if needed
    chrome_options.binary_location = '/usr/bin/google-chrome'
    
    return webdriver.Chrome(options=chrome_options)
```

#### CI/CD Environment
```python
def setup_ci_driver(self):
    """Setup Chrome driver for CI/CD pipelines"""
    chrome_options = Options()
    chrome_options.add_argument('--headless')
    chrome_options.add_argument('--no-sandbox')
    chrome_options.add_argument('--disable-dev-shm-usage')
    chrome_options.add_argument('--disable-gpu')
    chrome_options.add_argument('--disable-extensions')
    chrome_options.add_argument('--disable-plugins')
    chrome_options.add_argument('--disable-default-apps')
    chrome_options.add_argument('--disable-background-timer-throttling')
    
    return webdriver.Chrome(options=chrome_options)
```

## Integration Examples

### Database Integration
```python
import sqlite3

def store_sic_data_in_database():
    """Store scraped SIC data in SQLite database"""
    
    # Load CSV data
    df = pd.read_csv('sic_manual_data.csv')
    
    # Connect to database
    conn = sqlite3.connect('sic_osha_data.db')
    
    # Create table
    conn.execute('''
        CREATE TABLE IF NOT EXISTS osha_sic_codes (
            sic_code TEXT PRIMARY KEY,
            description TEXT NOT NULL,
            source_url TEXT,
            scraped_date DATE DEFAULT CURRENT_DATE
        )
    ''')
    
    # Insert data
    for _, row in df.iterrows():
        conn.execute('''
            INSERT OR REPLACE INTO osha_sic_codes 
            (sic_code, description, source_url)
            VALUES (?, ?, ?)
        ''', (row['sic_code'], row['description'], row['source_url']))
    
    conn.commit()
    conn.close()
    
    print(f"Stored {len(df)} SIC codes in database")

# Usage
# store_sic_data_in_database()
```

### API Service Integration
```python
from flask import Flask, jsonify, request

app = Flask(__name__)

# Load SIC data once at startup
sic_data = pd.read_csv('sic_manual_data.csv').to_dict('records')

@app.route('/sic/<sic_code>')
def get_sic_info(sic_code):
    """API endpoint to get SIC code information"""
    
    matching_codes = [
        item for item in sic_data 
        if str(item['sic_code']) == str(sic_code)
    ]
    
    if matching_codes:
        return jsonify({
            'success': True,
            'sic_code': sic_code,
            'data': matching_codes[0]
        })
    else:
        return jsonify({
            'success': False,
            'error': f'SIC code {sic_code} not found'
        }), 404

@app.route('/sic/search')
def search_sic_codes():
    """Search SIC codes by description"""
    
    query = request.args.get('q', '').lower()
    if not query:
        return jsonify({'error': 'Query parameter "q" required'}), 400
    
    matches = [
        item for item in sic_data
        if query in item['description'].lower()
    ]
    
    return jsonify({
        'success': True,
        'query': query,
        'total_matches': len(matches),
        'results': matches[:50]  # Limit results
    })

if __name__ == '__main__':
    app.run(debug=True)
```

### Data Processing Pipeline
```python
def create_enhanced_sic_dataset():
    """Create enhanced SIC dataset with additional processing"""
    
    # Load OSHA data
    df = pd.read_csv('sic_manual_data.csv')
    
    # Add derived fields
    df['major_group'] = df['sic_code'].astype(str).str[:2]
    df['industry_group'] = df['sic_code'].astype(str).str[:3]
    df['description_length'] = df['description'].str.len()
    df['word_count'] = df['description'].str.split().str.len()
    
    # Add industry division mapping
    division_mapping = {
        '01': 'Agriculture, Forestry, Fishing',
        '10': 'Mining',
        '15': 'Construction', 
        '20': 'Manufacturing',
        '40': 'Transportation, Communications, Utilities',
        '50': 'Wholesale Trade',
        '52': 'Retail Trade',
        '60': 'Finance, Insurance, Real Estate',
        '70': 'Services',
        '80': 'Public Administration'
    }
    
    df['division'] = df['major_group'].map(division_mapping)
    
    # Create summary statistics
    summary = df.groupby('division').agg({
        'sic_code': 'count',
        'description_length': 'mean',
        'word_count': 'mean'
    }).round(2)
    
    # Save enhanced dataset
    df.to_csv('sic_manual_enhanced.csv', index=False)
    summary.to_csv('sic_division_summary.csv')
    
    print("Enhanced SIC dataset created:")
    print(summary)
    
    return df

# Usage
# enhanced_df = create_enhanced_sic_dataset()
```

## Troubleshooting

### Common Issues and Solutions

#### Chrome Driver Issues
```bash
# Clear Chrome driver cache
rm -rf ~/.wdm/drivers/chromedriver/

# Check Chrome version
google-chrome --version

# Update Chrome to latest version
# Ubuntu/Debian
sudo apt update && sudo apt upgrade google-chrome-stable

# macOS
brew upgrade google-chrome
```

#### WebDriver Timeout Errors
```python
def debug_page_load():
    """Debug page loading issues"""
    
    try:
        scraper = OSHASeleniumScraper()
        scraper.driver.get("https://www.osha.gov/data/sic-manual")
        
        # Check if page loaded
        print(f"Current URL: {scraper.driver.current_url}")
        print(f"Page title: {scraper.driver.title}")
        
        # Look for expected elements
        elements = scraper.driver.find_elements(By.CLASS_NAME, "view-content")
        print(f"Found {len(elements)} view-content elements")
        
        # Save page source for inspection
        with open('debug_page_source.html', 'w') as f:
            f.write(scraper.driver.page_source)
        
        print("Page source saved to debug_page_source.html")
        
    except Exception as e:
        print(f"Debug error: {e}")
    finally:
        scraper.driver.quit()

# Run debug
# debug_page_load()
```

#### Memory Issues
```bash
# Monitor memory usage during scraping
python -c "
import psutil, time
while True:
    mem = psutil.virtual_memory()
    print(f'Memory usage: {mem.percent}%')
    time.sleep(30)
" &

# Run scraper
uv run python SIC_data_scraper_from_OSHA.py

# Kill monitoring
pkill -f psutil
```

#### Network Connection Issues
```bash
# Test OSHA website connectivity
curl -I "https://www.osha.gov/data/sic-manual"

# Check DNS resolution
nslookup www.osha.gov

# Test with different user agent
curl -H "User-Agent: Mozilla/5.0 (compatible; Scraper/1.0)" \
     "https://www.osha.gov/data/sic-manual"
```

### Recovery from Partial Runs
```python
def resume_from_checkpoint():
    """Resume scraping from saved progress"""
    
    try:
        # Load existing progress
        with open('sic_data_progress.json', 'r') as f:
            existing_data = json.load(f)
        
        print(f"Found {len(existing_data)} existing records")
        
        # Get processed URLs to avoid duplicates
        processed_urls = set(item['source_url'] for item in existing_data)
        
        # Continue scraping with modified scraper
        scraper = OSHASeleniumScraper()
        scraper.all_data = existing_data  # Start with existing data
        
        # Modify run method to skip processed URLs
        # (Implementation would need to be added to main class)
        
    except FileNotFoundError:
        print("No checkpoint file found. Starting fresh.")
        scraper = OSHASeleniumScraper()
        scraper.run()

# Usage
# resume_from_checkpoint()
```

## Performance Optimization

### Speed Optimization
```python
class FastOSHASeleniumScraper(OSHASeleniumScraper):
    """Optimized version for faster scraping"""
    
    def setup_driver(self):
        """Setup optimized Chrome driver"""
        chrome_options = Options()
        
        # Performance optimizations
        chrome_options.add_argument('--disable-images')
        chrome_options.add_argument('--disable-plugins')
        chrome_options.add_argument('--disable-extensions')
        chrome_options.add_argument('--disable-dev-shm-usage')
        chrome_options.add_argument('--no-sandbox')
        chrome_options.add_argument('--disable-gpu')
        
        # Reduce resource usage
        chrome_options.add_experimental_option('prefs', {
            'profile.default_content_setting_values': {
                'images': 2,  # Block images
                'plugins': 2,  # Block plugins
                'popups': 2,  # Block popups
                'geolocation': 2,  # Block location sharing
                'notifications': 2,  # Block notifications
                'media_stream': 2,  # Block media stream
            }
        })
        
        self.driver = webdriver.Chrome(options=chrome_options)
        self.wait = WebDriverWait(self.driver, 10)  # Shorter timeout
    
    def random_delay(self, min_seconds=1, max_seconds=2):
        """Shorter delays for faster processing"""
        delay = random.uniform(min_seconds, max_seconds)
        time.sleep(delay)
```

### Resource Management
```python
import gc
import psutil

def monitor_resources():
    """Monitor system resources during scraping"""
    
    process = psutil.Process()
    
    print(f"Memory usage: {process.memory_info().rss / 1024 / 1024:.1f} MB")
    print(f"CPU usage: {process.cpu_percent()}%")
    
    # Force garbage collection
    gc.collect()

# Add to main scraping loop
# monitor_resources()
```

## Automation & Scheduling

### Automated Daily Updates
```bash
#!/bin/bash
# Daily OSHA SIC data update script

SCRIPT_DIR="/path/to/osha-scraper"
LOG_FILE="osha_update.log"
DATE=$(date +%Y%m%d)

cd "$SCRIPT_DIR"

echo "[$DATE] Starting OSHA SIC data update" >> "$LOG_FILE"

# Run the scraper
timeout 3600 uv run python SIC_data_scraper_from_OSHA.py >> "$LOG_FILE" 2>&1

if [ $? -eq 0 ]; then
    echo "[$DATE] ✅ OSHA scraping completed successfully" >> "$LOG_FILE"
    
    # Archive previous data
    if [ -f "sic_manual_data.csv" ]; then
        cp "sic_manual_data.csv" "archive/sic_manual_data_${DATE}.csv"
    fi
    
    # Validate data quality
    python -c "
import pandas as pd
try:
    df = pd.read_csv('sic_manual_data.csv')  
    print(f'✅ Validated {len(df)} SIC codes')
except Exception as e:
    print(f'❌ Validation failed: {e}')
    exit(1)
" >> "$LOG_FILE" 2>&1
    
    # Send success notification
    echo "OSHA SIC data updated successfully. Found $(wc -l < sic_manual_data.csv) records." | \
        mail -s "OSHA SIC Update - Success" admin@company.com
    
else
    echo "[$DATE] ❌ OSHA scraping failed" >> "$LOG_FILE"
    
    # Send failure notification  
    echo "OSHA SIC data update failed. Check logs for details." | \
        mail -s "OSHA SIC Update - FAILED" admin@company.com
fi
```

### Cron Job Setup
```bash
# Edit crontab
crontab -e

# Weekly update on Sundays at 3 AM
0 3 * * 0 cd /path/to/osha-scraper && ./weekly_update.sh

# Monthly comprehensive update (first day of month)
0 2 1 * * cd /path/to/osha-scraper && rm -f sic_data_progress.json && ./monthly_update.sh
```

## Best Practices

### Ethical Scraping
- ✅ **Respectful Delays**: Use random delays between requests (2-5 seconds)
- ✅ **Single Session**: Don't run multiple instances simultaneously
- ✅ **Off-Peak Hours**: Schedule scraping during low-traffic periods
- ✅ **Proper User-Agent**: Identify your scraper appropriately
- ✅ **Error Handling**: Don't overwhelm servers with repeated failed requests

### Data Management
- ✅ **Regular Updates**: Weekly or monthly updates are usually sufficient
- ✅ **Version Control**: Keep historical versions of scraped data
- ✅ **Quality Validation**: Always verify data integrity after scraping
- ✅ **Backup Strategy**: Store data in multiple locations

### Technical Excellence
- ✅ **Error Recovery**: Implement checkpoint system for long-running scrapes
- ✅ **Resource Monitoring**: Watch memory and CPU usage
- ✅ **Log Analysis**: Regularly review logs for optimization opportunities
- ✅ **Code Maintenance**: Keep dependencies updated for security

## Limitations & Considerations

### Technical Limitations
- **Selenium Dependency**: Requires Chrome browser and WebDriver
- **Resource Intensive**: Uses more memory and CPU than simple HTTP requests
- **Slower Processing**: Web automation is inherently slower than API calls
- **Maintenance Required**: May need updates if OSHA website structure changes

### Legal & Ethical Considerations
- **Public Data**: OSHA SIC data is public domain information
- **Terms of Service**: Comply with OSHA website terms of use
- **Rate Limiting**: Be respectful of government server resources
- **Attribution**: Acknowledge OSHA as the data source

### Data Quality Notes
- **Point-in-Time**: Data represents snapshot at time of scraping
- **Completeness**: Some SIC codes may be missing if pages fail to load
- **Accuracy**: Always validate critical data against official sources
- **Updates**: OSHA may update SIC classifications periodically

## FAQ

### Q: How often should I run the scraper?
**A:** SIC codes don't change frequently. Monthly or quarterly updates are usually sufficient unless you need the most current data for compliance purposes.

### Q: What if the scraper gets blocked?
**A:** The scraper includes anti-detection measures, but if blocked, wait several hours before retrying. Consider using a VPN or different IP address if issues persist.

### Q: Can I run this on a server without a GUI?
**A:** Yes, use the headless Chrome option. The scraper is configured to work in headless mode for server environments.

### Q: How do I customize the delays between requests?
**A:** Modify the `random_delay()` method parameters or extend the class with custom delay ranges as shown in the advanced configuration section.

### Q: What if I need only specific SIC divisions?
**A:** You can modify the `get_division_links()` method to filter for specific division URLs or implement a parameter to specify which divisions to scrape.

## License and Disclaimer

This tool is provided for educational and research purposes. **Important considerations:**

- ⚠️ **Web Scraping**: Respect OSHA website terms of service and server resources
- ⚠️ **Rate Limiting**: Be considerate with request frequency and timing
- ⚠️ **Data Accuracy**: Verify critical information independently 
- ⚠️ **Maintenance**: OSHA website structure may change without notice
- ⚠️ **Resource Usage**: Monitor system resources during execution

**User-Agent**: Update the User-Agent string to reflect your actual use case and contact information.

---

*For questions, improvements, or issues, please ensure compliance with OSHA website policies and consider official data sources for critical applications.*
