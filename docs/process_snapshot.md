# Process Snapshot Script Documentation

A Bash script that analyzes stock market data by filtering companies based on Standard Industrial Classification (SIC) codes. This tool helps identify and analyze stocks within specific industry sectors.

## Overview

The `process_snapshot.sh` script performs automated stock analysis by:
1. **Generating stock snapshots** from market data
2. **Filtering by industry** using SIC codes
3. **Analyzing sector concentration** and company distribution
4. **Producing clean output** for further analysis or trading decisions

This is particularly useful for sector-based investment strategies, industry analysis, and portfolio construction.

## Features

- 🎯 **Industry-Focused Analysis**: Filter stocks by specific SIC industry codes
- 📊 **Automated Data Processing**: Handles large CSV datasets efficiently
- 🔄 **Flexible Input/Output**: Configurable directories and file names
- 📈 **Market Snapshot Integration**: Works with live market data feeds
- 🧹 **Clean Temporary Management**: Automatic cleanup of processing files
- 📋 **Detailed Logging**: Timestamped progress tracking
- ⚡ **Fast Processing**: Optimized awk/grep operations for large datasets

## Prerequisites

### Required Commands
The script automatically checks for these system commands:
- `python` - For market snapshot generation
- `sort` - Data sorting operations
- `tail` - Data filtering
- `awk` - Text processing and field extraction
- `grep` - Pattern matching and filtering
- `csvcut` - CSV column manipulation
- `uniq` - Duplicate removal

### Required Files

#### Input Directory Structure
```
input/
├── sec_data_complete_20241116_101944.csv    # SEC company data
└── sic_code_list_from_sec.txt               # SIC code descriptions
```

#### External Dependencies
- `${HOME}/autotrade/snapshot.old.py` - Market snapshot generation script

## Installation

### System Requirements
```bash
# Ubuntu/Debian
sudo apt update
sudo apt install gawk grep coreutils csvkit python3

# macOS (using Homebrew)
brew install gawk grep coreutils csvkit python3

# CentOS/RHEL
sudo yum install gawk grep coreutils python3
pip install csvkit
```

### Setup
```bash
# Make script executable
chmod +x process_snapshot.sh

# Create required directories
mkdir -p input output

# Verify all dependencies
./process_snapshot.sh --help
```

## Usage

### Basic Syntax
```bash
./process_snapshot.sh [OPTIONS]
```

### Command Line Options

| Option | Long Form | Required | Description | Default |
|--------|-----------|----------|-------------|---------|
| `-s` | `--sic` | No | SIC number to filter | `2834` (Pharmaceuticals) |
| `-o` | `--output` | No | Output file path | `output/sic_NUMBER.lis` |
| `-i` | `--input-dir` | No | Input directory path | `./input` |
| `-h` | `--help` | No | Show help message | - |

### Examples

#### Basic Usage (Pharmaceutical Companies)
```bash
# Analyze pharmaceutical companies (SIC 2834)
./process_snapshot.sh
```

#### Technology Companies
```bash
# Analyze computer manufacturers (SIC 3571)
./process_snapshot.sh -s 3571
```

#### Custom Output Location
```bash
# Save results to specific file
./process_snapshot.sh -s 2834 -o reports/pharma_analysis.txt
```

#### Custom Input Directory
```bash
# Use different data source
./process_snapshot.sh -i /data/market_data -s 3674 -o semiconductor_stocks.lis
```

#### Complete Custom Analysis
```bash
# Full customization for financial services analysis
./process_snapshot.sh \
    --sic 6021 \
    --input-dir /market_data/current \
    --output reports/banks_$(date +%Y%m%d).lis
```

## Input File Formats

### SEC Data CSV Format
The script expects pipe-delimited (`|`) CSV data:
```csv
Field1|Field2|"STOCK_SYMBOL"|Field4|"SIC_CODE"|...
Company1|Data|"AAPL"|Info|"3571"|...
Company2|Data|"JNJ"|Info|"2834"|...
```

**Key Fields:**
- **Field 3**: Stock symbol (quoted)
- **Field 5**: SIC code (quoted)

### SIC Code List Format
Tab-delimited file with SIC descriptions:
```
2834    Office of Life Sciences    PHARMACEUTICAL PREPARATIONS
3571    Office of Technology       ELECTRONIC COMPUTERS
6021    Office of Finance         NATIONAL COMMERCIAL BANKS
```

**Format:**
- **Column 1**: SIC code
- **Column 2**: SEC reviewing office
- **Column 3**: Industry description

## Output

### Primary Output File
Contains filtered stock symbols, one per line:
```
ABBV
JNJ
PFE
MRNA
GILD
```

### Console Output
Real-time analysis summary:
```
[2024-12-28 10:15:30] Starting analysis for SIC number: 2834
[2024-12-28 10:15:31] Generating initial snapshot...
[2024-12-28 10:15:33] Extracting stock symbols from CSV...
[2024-12-28 10:15:34] Processing snapshot data...
[2024-12-28 10:15:35] Filtering by SIC number: 2834
    47 Office of Life Sciences
[2024-12-28 10:15:36] Analysis complete. Output saved to: output/sic_2834.lis
```

The summary shows:
- **Count**: Number of companies found
- **Office**: SEC reviewing office for this industry

## How It Works

### Processing Pipeline

```mermaid
graph TD
    A[Market Snapshot] --> B[Extract Symbols]
    C[SEC Data CSV] --> B
    B --> D[Filter by SIC]
    D --> E[Count by Industry]
    E --> F[Generate Output]
    G[SIC Descriptions] --> F
```

### Step-by-Step Process

1. **Snapshot Generation**
   ```bash
   python snapshot.old.py | sort -k3n | tail -500
   ```
   - Generates current market snapshot
   - Sorts by volume/activity
   - Takes top 500 most active stocks

2. **Symbol Extraction**
   ```bash
   awk -F"|" '{print $3}' sec_data.csv | sed 's/"//g'
   ```
   - Extracts stock symbols from SEC data
   - Removes quotation marks
   - Creates clean symbol list

3. **SIC Code Matching**
   ```bash
   awk -F',' 'NR==FNR {patterns[$1]; next} ($1 in patterns) {count[$2]++}'
   ```
   - Matches snapshot symbols with SIC codes
   - Counts companies per industry
   - Builds frequency distribution

4. **Industry Filtering**
   ```bash
   grep -wf snapshot.lis symbols_sic.csv | awk -F',' -v sic="2834" '($2 == sic)'
   ```
   - Filters for specific SIC code
   - Extracts matching stock symbols
   - Creates final output list

## Common SIC Codes

| Code | Industry | Description |
|------|----------|-------------|
| `2834` | Pharmaceuticals | Drug manufacturers, biotech |
| `3571` | Technology | Computer hardware manufacturers |
| `3674` | Semiconductors | Chip manufacturers, processors |
| `6021` | Banking | National commercial banks |
| `7372` | Software | Prepackaged software companies |
| `2911` | Energy | Petroleum refining |
| `3711` | Automotive | Motor vehicle manufacturers |
| `5912` | Retail | Drug stores, pharmacies |

## Troubleshooting

### Common Issues

#### Script Won't Execute
```bash
# Check permissions
ls -la process_snapshot.sh
chmod +x process_snapshot.sh

# Verify shebang
head -1 process_snapshot.sh
```

#### Missing Dependencies
```bash
# Check for missing commands
./process_snapshot.sh --help

# Install missing tools
sudo apt install csvkit  # Ubuntu/Debian
brew install csvkit      # macOS
```

#### Input Files Not Found
```bash
# Verify input directory structure
ls -la input/
# Should show:
# sec_data_complete_20241116_101944.csv
# sic_code_list_from_sec.txt

# Check file permissions
ls -la input/*.csv input/*.txt
```

#### Empty Output
```bash
# Check if SIC code exists in data
grep "^2834" input/sic_code_list_from_sec.txt

# Verify data format
head -5 input/sec_data_complete_20241116_101944.csv

# Test with more common SIC code
./process_snapshot.sh -s 6021  # Banks
```

#### Snapshot Script Issues
```bash
# Check if snapshot script exists
ls -la ${HOME}/autotrade/snapshot.old.py

# Test snapshot script directly
python ${HOME}/autotrade/snapshot.old.py | head -10

# Check Python environment
which python
python --version
```

### Debug Mode
Add debug output to troubleshoot:
```bash
# Add to script for debugging
set -x  # Enable debug tracing
set +x  # Disable debug tracing

# Check intermediate files
ls -la /tmp/tmp.*/  # Temporary files location
```

## Performance Optimization

### For Large Datasets
```bash
# Use parallel processing
export PARALLEL_JOBS=4

# Increase memory for sort operations
export LC_ALL=C
export LANG=C
```

### Batch Processing
```bash
#!/bin/bash
# Process multiple SIC codes
SIC_CODES=(2834 3571 3674 6021 7372)

for sic in "${SIC_CODES[@]}"; do
    echo "Processing SIC: $sic"
    ./process_snapshot.sh -s "$sic" -o "output/sic_${sic}_$(date +%Y%m%d).lis"
done
```

## Integration Examples

### With Trading Systems
```bash
#!/bin/bash
# Daily sector analysis
./process_snapshot.sh -s 2834 -o daily/pharma.lis
./process_snapshot.sh -s 3571 -o daily/tech.lis

# Alert on sector concentration
pharma_count=$(wc -l < daily/pharma.lis)
if [[ $pharma_count -gt 50 ]]; then
    echo "High pharma activity: $pharma_count companies"
    # Send alert or trigger strategy
fi
```

### With Data Pipelines
```python
# Python integration
import subprocess
import pandas as pd

def get_sector_stocks(sic_code):
    """Get stocks for specific sector"""
    result = subprocess.run([
        './process_snapshot.sh', 
        '-s', str(sic_code),
        '-o', f'temp_sic_{sic_code}.lis'
    ], capture_output=True, text=True)
    
    if result.returncode != 0:
        raise Exception(f"Analysis failed: {result.stderr}")
    
    # Read results
    with open(f'temp_sic_{sic_code}.lis') as f:
        stocks = [line.strip() for line in f]
    
    return stocks

# Usage
pharma_stocks = get_sector_stocks(2834)
tech_stocks = get_sector_stocks(3571)
```

## Automation

### Cron Job Setup
```bash
# Edit crontab
crontab -e

# Add daily analysis at 9:30 AM
30 9 * * 1-5 cd /path/to/script && ./process_snapshot.sh -s 2834 -o reports/pharma_$(date +\%Y\%m\%d).lis >> logs/analysis.log 2>&1

# Weekly sector sweep
0 10 * * 1 cd /path/to/script && for sic in 2834 3571 3674; do ./process_snapshot.sh -s $sic -o weekly/sic_${sic}.lis; done
```

### Systemd Service
```ini
# /etc/systemd/system/sector-analysis.service
[Unit]
Description=Daily Sector Analysis
After=network.target

[Service]
Type=oneshot
User=trader
WorkingDirectory=/opt/trading/scripts
ExecStart=/opt/trading/scripts/process_snapshot.sh -s 2834
```

## Best Practices

### Data Management
- ✅ **Regular Updates**: Keep SEC data current
- ✅ **Backup Results**: Archive daily outputs
- ✅ **Version Control**: Track script changes
- ✅ **Monitoring**: Log analysis results

### Performance
- ✅ **Clean Temp Files**: Script handles cleanup automatically
- ✅ **Optimize Filters**: Use specific SIC codes
- ✅ **Batch Operations**: Process multiple sectors efficiently
- ✅ **Resource Limits**: Monitor memory usage with large datasets

### Security
- ✅ **File Permissions**: Restrict access to sensitive data
- ✅ **Input Validation**: Verify SIC code format
- ✅ **Error Handling**: Graceful failure management
- ✅ **Logging**: Track all operations

## License and Disclaimer

**Author**: JJ Oravetz (jjoravet@gmail.com)  
**Date**: October 28, 2024

This script is provided for educational and research purposes. When using for trading or investment decisions:

- ⚠️ **Market Risk**: Stock analysis involves financial risk
- ⚠️ **Data Accuracy**: Verify all data sources independently  
- ⚠️ **Compliance**: Ensure regulatory compliance for your use case
- ⚠️ **No Warranty**: Script provided as-is without guarantees

---

*For support, questions, or contributions, contact: jjoravet@gmail.com*
