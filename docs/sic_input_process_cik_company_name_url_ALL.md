# SIC Input Processing Script

## Table of Contents

1. [Introduction](#introduction)
2. [Script Purpose](#script-purpose)
3. [Command-Line Arguments](#command-line-arguments)
4. [Detailed Script Overview](#detailed-script-overview)
   - [1. Logging Configuration](#1-logging-configuration)
   - [2. Reading and Processing JSON Data](#2-reading-and-processing-json-data)
   - [3. Reading SIC Codes](#3-reading-sic-codes)
   - [4. Fetching HTML Content](#4-fetching-html-content)
   - [5. Extracting CIK and Company Names](#5-extracting-cik-and-company-names)
   - [6. Processing All Pages](#6-processing-all-pages)
   - [7. Updating Company Data with SIC Codes](#7-updating-company-data-with-sic-codes)
   - [8. Writing Company Data to CSV](#8-writing-company-data-to-csv)
   - [9. Main Function](#9-main-function)
5. [Usage Example](#usage-example)
6. [Conclusion](#conclusion)

## Introduction

This markdown file provides an extensive review of the `sic_input_process_cik_company_name_url_ALL.py` script. The document outlines the script's purpose, the command-line arguments (CLAs) it supports, and a detailed explanation of the code's functionality. The script processes SEC (Securities and Exchange Commission) company data by matching SIC (Standard Industrial Classification) codes to companies and updating their information.

## Script Purpose

The primary purpose of this script is to:

1. **Read and process SEC company data from a JSON file.**
2. **Fetch company information from the SEC's EDGAR database using SIC codes.**
3. **Extract relevant data such as CIK (Central Index Key) numbers and company names.**
4. **Update the SEC company data with corresponding SIC codes.**
5. **Output the updated company data to a CSV file.**

The script helps maintain an up-to-date dataset of companies, their associated CIKs, and corresponding SIC codes, enabling easier analysis and categorization based on industry classification.

## Command-Line Arguments

### Command-Line Arguments Summary

The current script does not have any command-line arguments (CLAs). If the script were to be extended with CLAs, they might include options to specify input/output file paths, control verbosity levels, or customize retry logic for HTTP requests. However, in its current form, the script relies on hardcoded filenames and configuration values.

## Detailed Script Overview

### 1. Logging Configuration

The script starts by configuring the logging module:

- **Logging Levels:**
  - `INFO`: Used to log general progress, such as data loading, processing, and successful operations.
  - `WARNING`: Used to log non-critical issues, such as missing data or data that is skipped.
  - `ERROR`: Used to log critical issues that may cause the script to fail, such as HTTP request errors.

- **Logging Handlers:**
  - Logs are output to both a file (`sic_input_process.log`) and the console. This ensures that all logs are documented for future review, even if the console output is not captured.

```python
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("sic_input_process.log"),
        logging.StreamHandler()
    ]
)
```

### 2. Reading and Processing JSON Data

The `read_json_data` function is responsible for reading and processing the SEC company data from a JSON file. The JSON file contains information about companies, including their CIK, name, ticker, and exchange.

- **Exclusion of OTC Exchanges:**
  - The function filters out companies listed on the OTC (Over-The-Counter) exchange.
  
- **Data Transformation:**
  - CIK numbers have their leading zeros removed.
  - Company names have spaces replaced with underscores.
  - The function returns a dictionary mapping CIK numbers to their corresponding ticker and company name.

```python
def read_json_data(filename):
    ...
```

### 3. Reading SIC Codes

The `read_sic_codes` function reads SIC codes from a text file. The SIC codes are used to classify companies based on their industry.

- **File Reading:**
  - The function skips the header row of the file and extracts SIC codes from subsequent lines.

- **Return Value:**
  - A list of SIC codes is returned for further processing.

```python
def read_sic_codes(filename):
    ...
```

### 4. Fetching HTML Content

The `fetch_html` function handles the retrieval of HTML content from the SEC EDGAR website. It includes retry logic with exponential backoff to handle transient errors such as server overloads.

- **Headers:**
  - A `User-Agent` header is set to mimic a legitimate request from a browser.

- **Retry Logic:**
  - The function retries the request up to 5 times with increasing delays between attempts if a server error (HTTP 5xx) occurs.

- **Error Handling:**
  - If the request fails after all retries, an exception is raised.

```python
def fetch_html(url, retries=5, backoff_factor=0.5):
    ...
```

### 5. Extracting CIK and Company Names

The `extract_cik_and_name` function processes the HTML content fetched from the SEC website. It extracts the CIK numbers and company names from the HTML table.

- **HTML Parsing:**
  - The function uses BeautifulSoup to parse the HTML and locate the relevant table.

- **Data Extraction:**
  - CIK numbers have their leading zeros removed, and company names are extracted.

- **Return Value:**
  - A list of tuples containing CIK numbers and company names is returned, along with the BeautifulSoup object.

```python
def extract_cik_and_name(html_content):
    ...
```

### 6. Processing All Pages

The `process_all_pages` function handles pagination by processing all pages of results for a given SIC code URL. It follows the "Next 40" button to navigate through the pages.

- **Pagination:**
  - The function continues to fetch and process pages until no "Next 40" button is found.

- **Return Value:**
  - A list of tuples containing CIK numbers and company names across all pages is returned.

```python
def process_all_pages(base_url):
    ...
```

### 7. Updating Company Data with SIC Codes

The `update_company_data_with_sic` function updates the existing company data with SIC codes.

- **Data Matching:**
  - The function checks if the extracted CIK numbers exist in the original data and updates the SIC code accordingly.

- **Logging:**
  - The function logs whether a company was successfully updated or if a CIK was not found in the original data.

```python
def update_company_data_with_sic(companies_data, sic_code, extracted_data):
    ...
```

### 8. Writing Company Data to CSV

The `write_companies_data` function writes the updated company data to a CSV file.

- **CSV Writing:**
  - The function writes the data to a CSV file, ensuring that only companies with valid SIC codes and tickers of four characters or fewer are included.

- **Logging:**
  - The function logs each company and ticker that is written to the CSV file.

```python
def write_companies_data(cik_to_company, filename):
    ...
```

### 9. Main Function

The `main` function orchestrates the entire process by coordinating the reading, processing, updating, and writing of company and SIC data.

- **Workflow:**
  - The function reads the initial data, processes each SIC code to fetch and update company information, and finally writes the updated data to a CSV file.

- **Logging:**
  - The function logs the start and end of the process, as well as the progress for each SIC code.

```python
def main():
    ...
```

## Usage Example

To run the script, simply execute it in your terminal:

```bash
python sic_input_process_cik_company_name_url_ALL.py
```

Upon execution, the script will:

1. Read the SEC company data from the JSON file.
2. Read the SIC codes from the text file.
3. Fetch company information from the SEC website based on each SIC code.
4. Update the company data with the corresponding SIC codes.
5. Write the updated data to a CSV file.

All operations will be logged in both the console and the `sic_input_process.log` file.

## Conclusion

This script provides a robust solution for processing and updating SEC company data based on SIC codes. By leveraging structured programming, clear documentation, and comprehensive logging, the script is designed to be maintainable, extensible, and easy to debug. This document serves as a detailed reference for understanding how the script operates and how to use it effectively.
