#!/usr/bin/env python3
"""
Canadian Government Procurement Contract Scraper

This script scrapes public procurement contract data from CanadaBuys
(formerly buyandsell.gc.ca) and saves it to a CSV file.

Author: Auto-generated
Date: 2025
"""

import requests
from bs4 import BeautifulSoup
import csv
import re
from datetime import datetime
from typing import List, Dict, Optional
import time
import sys


# Configuration constants
BASE_URL = 'https://canadabuys.canada.ca'
AWARD_NOTICES_URL = f'{BASE_URL}/en/tender-opportunities/award-notice'
OUTPUT_FILE = 'procurement_contracts.csv'

# Headers to mimic a browser request (helps avoid blocking)
HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
    'Accept-Language': 'en-US,en;q=0.5',
    'Accept-Encoding': 'gzip, deflate',
    'Connection': 'keep-alive',
}

# Delay between requests (in seconds) to be respectful to the server
REQUEST_DELAY = 1.0


def fetch_page(url: str, max_retries: int = 3) -> Optional[BeautifulSoup]:
    """
    Fetch a webpage and return a BeautifulSoup object.
    
    Args:
        url: The URL to fetch
        max_retries: Maximum number of retry attempts
        
    Returns:
        BeautifulSoup object if successful, None otherwise
    """
    for attempt in range(max_retries):
        try:
            response = requests.get(url, headers=HEADERS, timeout=30)
            response.raise_for_status()  # Raise exception for bad status codes
            
            # Check if we got valid HTML content
            if 'text/html' not in response.headers.get('Content-Type', ''):
                print(f"Warning: Unexpected content type for {url}")
            
            return BeautifulSoup(response.text, 'html.parser')
            
        except requests.exceptions.Timeout:
            print(f"Timeout error fetching {url} (attempt {attempt + 1}/{max_retries})")
            if attempt < max_retries - 1:
                time.sleep(REQUEST_DELAY * (attempt + 1))  # Exponential backoff
                
        except requests.exceptions.RequestException as e:
            print(f"Error fetching {url}: {e}")
            if attempt < max_retries - 1:
                time.sleep(REQUEST_DELAY * (attempt + 1))
            else:
                return None
    
    return None


def clean_text(text: str) -> str:
    """
    Clean and normalize text by removing extra whitespace and special characters.
    
    Args:
        text: Raw text string
        
    Returns:
        Cleaned text string
    """
    if not text:
        return ''
    
    # Remove extra whitespace and newlines
    text = ' '.join(text.split())
    
    # Remove leading/trailing whitespace
    text = text.strip()
    
    return text


def parse_amount(amount_str: str) -> Optional[float]:
    """
    Parse and normalize monetary amounts from various formats.
    
    Args:
        amount_str: String containing amount (e.g., "$1,234.56", "CAD 1000")
        
    Returns:
        Float value of the amount, or None if parsing fails
    """
    if not amount_str:
        return None
    
    # Remove currency symbols and text
    amount_str = re.sub(r'[CAD$€£¥,\s]', '', amount_str, flags=re.IGNORECASE)
    
    # Extract numeric value
    match = re.search(r'(\d+\.?\d*)', amount_str)
    if match:
        try:
            return float(match.group(1))
        except ValueError:
            return None
    
    return None


def parse_date(date_str: str) -> Optional[str]:
    """
    Parse and normalize date strings to a standard format (YYYY-MM-DD).
    
    Args:
        date_str: Date string in various formats
        
    Returns:
        Date string in YYYY-MM-DD format, or None if parsing fails
    """
    if not date_str:
        return None
    
    # Common date formats to try
    date_formats = [
        '%Y-%m-%d',
        '%m/%d/%Y',
        '%d/%m/%Y',
        '%B %d, %Y',
        '%b %d, %Y',
        '%Y-%m-%d %H:%M:%S',
    ]
    
    date_str = clean_text(date_str)
    
    for fmt in date_formats:
        try:
            parsed_date = datetime.strptime(date_str, fmt)
            return parsed_date.strftime('%Y-%m-%d')
        except ValueError:
            continue
    
    # If no format matches, return cleaned original string
    return date_str


def extract_contract_data(soup: BeautifulSoup) -> List[Dict[str, str]]:
    """
    Extract contract data from a BeautifulSoup parsed page.
    
    This function looks for common HTML patterns used in government procurement sites.
    It's designed to be flexible and handle variations in page structure.
    
    Args:
        soup: BeautifulSoup object of the page to scrape
        
    Returns:
        List of dictionaries containing contract information
    """
    contracts = []
    
    # Try multiple selectors to find contract listings
    # These are common patterns used in government procurement sites
    selectors = [
        'div.views-row',
        'div.contract-item',
        'article.contract',
        'div.award-notice',
        'tr.contract-row',
        'div[class*="contract"]',
    ]
    
    contract_elements = []
    for selector in selectors:
        elements = soup.select(selector)
        if elements:
            contract_elements = elements
            print(f"Found {len(elements)} contracts using selector: {selector}")
            break
    
    # If no contracts found with common selectors, try to find any structured data
    if not contract_elements:
        # Look for tables or lists that might contain contract data
        tables = soup.find_all('table')
        if tables:
            print("Found table structure, attempting to extract from table rows")
            contract_elements = tables[0].find_all('tr')[1:]  # Skip header row
    
    # Extract data from each contract element
    for element in contract_elements:
        try:
            contract = {}
            
            # Extract title - try multiple common patterns
            title_selectors = ['h2', 'h3', '.title', '[class*="title"]', 'a.title']
            title = None
            for selector in title_selectors:
                title_elem = element.select_one(selector)
                if title_elem:
                    title = clean_text(title_elem.get_text())
                    break
            
            # Extract agency/department
            agency_selectors = [
                '[class*="agency"]',
                '[class*="department"]',
                '[class*="organization"]',
                '.field-agency',
            ]
            agency = None
            for selector in agency_selectors:
                agency_elem = element.select_one(selector)
                if agency_elem:
                    agency = clean_text(agency_elem.get_text())
                    break
            
            # Extract date - look for time tags or date fields
            date_selectors = ['time', '[class*="date"]', '[class*="award-date"]']
            date = None
            for selector in date_selectors:
                date_elem = element.select_one(selector)
                if date_elem:
                    date_text = date_elem.get('datetime') or date_elem.get_text()
                    date = parse_date(date_text)
                    break
            
            # Extract amount/value
            amount_selectors = [
                '[class*="amount"]',
                '[class*="value"]',
                '[class*="contract-value"]',
            ]
            amount = None
            for selector in amount_selectors:
                amount_elem = element.select_one(selector)
                if amount_elem:
                    amount_text = clean_text(amount_elem.get_text())
                    amount_parsed = parse_amount(amount_text)
                    if amount_parsed:
                        amount = f"${amount_parsed:,.2f}"
                    else:
                        amount = amount_text
                    break
            
            # Extract vendor/supplier
            vendor_selectors = [
                '[class*="vendor"]',
                '[class*="supplier"]',
                '[class*="contractor"]',
            ]
            vendor = None
            for selector in vendor_selectors:
                vendor_elem = element.select_one(selector)
                if vendor_elem:
                    vendor = clean_text(vendor_elem.get_text())
                    break
            
            # Only add contract if we have at least a title
            if title:
                contract = {
                    'title': title or 'N/A',
                    'agency': agency or 'N/A',
                    'date': date or 'N/A',
                    'amount': amount or 'N/A',
                    'vendor': vendor or 'N/A',
                }
                contracts.append(contract)
                
        except Exception as e:
            print(f"Error extracting contract data: {e}")
            continue
    
    return contracts


def find_pagination_links(soup: BeautifulSoup) -> List[str]:
    """
    Find pagination links to scrape additional pages.
    
    Args:
        soup: BeautifulSoup object of the current page
        
    Returns:
        List of URLs for additional pages
    """
    pagination_urls = []
    
    # Look for common pagination patterns
    pagination_selectors = [
        'a.pager-next',
        'a[class*="next"]',
        'a[rel="next"]',
        '.pagination a',
    ]
    
    for selector in pagination_selectors:
        links = soup.select(selector)
        for link in links:
            href = link.get('href', '')
            if href:
                # Convert relative URLs to absolute
                if href.startswith('/'):
                    href = BASE_URL + href
                elif not href.startswith('http'):
                    href = BASE_URL + '/' + href
                pagination_urls.append(href)
    
    return pagination_urls


def save_to_csv(contracts: List[Dict[str, str]], filename: str = OUTPUT_FILE) -> None:
    """
    Save contract data to a CSV file.
    
    Args:
        contracts: List of dictionaries containing contract data
        filename: Output CSV filename
    """
    if not contracts:
        print("No contracts to save.")
        return
    
    # Define CSV columns
    fieldnames = ['title', 'agency', 'date', 'amount', 'vendor']
    
    try:
        with open(filename, 'w', newline='', encoding='utf-8') as csvfile:
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            
            # Write header row
            writer.writeheader()
            
            # Write data rows
            writer.writerows(contracts)
        
        print(f"\n✓ Successfully saved {len(contracts)} contracts to {filename}")
        
    except IOError as e:
        print(f"Error writing to CSV file: {e}")
        sys.exit(1)


def main():
    """
    Main function to orchestrate the scraping process.
    """
    print("=" * 60)
    print("Canadian Government Procurement Contract Scraper")
    print("=" * 60)
    print(f"\nTarget URL: {AWARD_NOTICES_URL}")
    print(f"Output file: {OUTPUT_FILE}\n")
    
    all_contracts = []
    
    # Fetch the initial page
    print("Fetching initial page...")
    soup = fetch_page(AWARD_NOTICES_URL)
    
    if not soup:
        print("Failed to fetch the initial page. Please check:")
        print("1. Your internet connection")
        print("2. The website URL is accessible")
        print("3. The website structure hasn't changed")
        sys.exit(1)
    
    # Extract contracts from the initial page
    print("Extracting contract data...")
    contracts = extract_contract_data(soup)
    all_contracts.extend(contracts)
    print(f"Found {len(contracts)} contracts on the initial page")
    
    # Check for pagination and scrape additional pages
    print("\nChecking for additional pages...")
    pagination_urls = find_pagination_links(soup)
    
    if pagination_urls:
        print(f"Found {len(pagination_urls)} additional page(s) to scrape")
        max_pages = 5  # Limit to prevent excessive scraping (adjust as needed)
        
        for i, url in enumerate(pagination_urls[:max_pages], 1):
            print(f"\nScraping page {i + 1}...")
            time.sleep(REQUEST_DELAY)  # Be respectful to the server
            
            page_soup = fetch_page(url)
            if page_soup:
                page_contracts = extract_contract_data(page_soup)
                all_contracts.extend(page_contracts)
                print(f"Found {len(page_contracts)} contracts on page {i + 1}")
    else:
        print("No additional pages found (or pagination not detected)")
    
    # Save all collected data to CSV
    if all_contracts:
        print(f"\nTotal contracts collected: {len(all_contracts)}")
        save_to_csv(all_contracts)
    else:
        print("\n⚠ Warning: No contracts were extracted.")
        print("This might indicate:")
        print("1. The website structure has changed")
        print("2. There are no contracts currently listed")
        print("3. The selectors need to be updated")
        print("\nYou may need to inspect the website HTML and update the selectors in extract_contract_data()")


if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nScraping interrupted by user.")
        sys.exit(0)
    except Exception as e:
        print(f"\nUnexpected error: {e}")
        sys.exit(1)

