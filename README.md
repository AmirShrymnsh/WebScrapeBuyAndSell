# Canadian Government Procurement Contract Scraper

A Python web scraping script that collects public Canadian government procurement contract data from CanadaBuys (formerly buyandsell.gc.ca).

## Features

- Scrapes contract information including:
  - Contract title
  - Agency/Department
  - Award date
  - Contract amount
  - Vendor/Supplier
- Cleans and normalizes data (dates, amounts, text)
- Saves data to CSV format
- Includes comprehensive error handling
- Respectful scraping with request delays
- Easy to expand and customize

## Requirements

- Python 3.7 or higher
- Required packages (see `requirements.txt`)

## Installation

1. Create a virtual environment (recommended):

```bash
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

2. Install the required packages:

```bash
pip install -r requirements.txt
```

Or install individually:

```bash
pip install requests beautifulsoup4 lxml
```

## Usage

1. Activate the virtual environment (if using one):

```bash
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

2. Run the script:

```bash
python scrape_procurement.py
```

The script will:
1. Fetch procurement contract data from CanadaBuys
2. Extract and clean the data
3. Save results to `procurement_contracts.csv`

## Output

The script generates a CSV file (`procurement_contracts.csv`) with the following columns:
- `title`: Contract title
- `agency`: Government agency/department
- `date`: Award date (normalized to YYYY-MM-DD format)
- `amount`: Contract value (normalized currency format)
- `vendor`: Vendor/supplier name

## Customization

### Adjusting Selectors

If the website structure changes, you may need to update the CSS selectors in the `extract_contract_data()` function. Inspect the website HTML to find the correct selectors.

### Limiting Pages

By default, the script limits pagination to 5 additional pages. Adjust the `max_pages` variable in the `main()` function to change this.

### Request Delay

The script includes a 1-second delay between requests. Adjust `REQUEST_DELAY` constant to change this.

## Error Handling

The script includes:
- Retry logic for failed requests
- Graceful handling of missing data fields
- Timeout protection
- Keyboard interrupt handling

## Notes

- Always respect the website's terms of service and robots.txt
- Consider checking if the website offers an API before scraping
- The script is designed to be respectful with request delays
- Website structures can change, so selectors may need periodic updates

## License

This script is provided as-is for educational and research purposes.

