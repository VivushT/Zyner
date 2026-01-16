# YC Startup Scraper

## Approach
This project uses a hybrid approach to scrape YC startup data efficiently:
1. **Discovery**: Utilizes the connection to YC's Algolia search index (`YCCompany_production`) to quickly fetch the list of companies, ensuring accurate coverage and handling pagination seamlessly.
2. **Enrichment**: Since founder details are not in the search index, the script concurrently fetches individual company profile pages. It parses the embedded JSON data (found in the `data-page` attribute used by the Inertia.js frontend) to reliably extract Founder names and LinkedIn URLs without complex HTML parsing.

## Prerequisites
- Python 3.x
- Libraries: `requests`, `beautifulsoup4`

```bash
pip install requests beautifulsoup4
```

## Usage
Run the script to scrape the data:

```bash
python3 scrape_yc.py
```

This will generate `yc_startups_data.csv` containing approximately 500 startups with the following fields:
- Company Name
- Batch
- Short Description
- Founder Names
- Founder LinkedIn URLs
