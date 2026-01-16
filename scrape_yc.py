
import requests
import json
import csv
import concurrent.futures
from bs4 import BeautifulSoup
import time
import random

# Configuration
ALGOLIA_APP_ID = "45BWZJ1SGC"
ALGOLIA_API_KEY = "MjBjYjRiMzY0NzdhZWY0NjExY2NhZjYxMGIxYjc2MTAwNWFkNTkwNTc4NjgxYjU0YzFhYTY2ZGQ5OGY5NDMxZnJlc3RyaWN0SW5kaWNlcz0lNUIlMjJZQ0NvbXBhbnlfcHJvZHVjdGlvbiUyMiUyQyUyMllDQ29tcGFueV9CeV9MYXVuY2hfRGF0ZV9wcm9kdWN0aW9uJTIyJTVEJnRhZ0ZpbHRlcnM9JTVCJTIyeWNkY19wdWJsaWMlMjIlNUQmYW5hbHl0aWNzVGFncz0lNUIlMjJ5Y2RjJTIyJTVE"
INDEX_NAME = "YCCompany_production"
TARGET_COUNT = 500
MAX_WORKERS = 10
OUTPUT_FILE = "yc_startups_data.csv"

HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8',
}

def fetch_companies_from_algolia(count=TARGET_COUNT):
    """Fetch company list from Algolia."""
    print(f"Fetching {count} companies from Algolia...")
    url = f"https://{ALGOLIA_APP_ID}-dsn.algolia.net/1/indexes/{INDEX_NAME}/query"
    
    headers = {
        "X-Algolia-Application-Id": ALGOLIA_APP_ID,
        "X-Algolia-API-Key": ALGOLIA_API_KEY,
        "Content-Type": "application/json"
    }

    companies = []
    hits_per_page = 100
    page = 0
    
    while len(companies) < count:
        data = {
            "params": f"hitsPerPage={hits_per_page}&page={page}"
        }
        try:
            response = requests.post(url, headers=headers, json=data)
            response.raise_for_status()
            results = response.json()
            hits = results.get('hits', [])
            
            if not hits:
                break
                
            companies.extend(hits)
            print(f"Fetched {len(companies)} companies so far...")
            page += 1
            
        except Exception as e:
            print(f"Error fetching from Algolia: {e}")
            break
            
    return companies[:count]

def get_company_details(company):
    """Fetch and extract founder details for a single company."""
    slug = company.get('slug')
    name = company.get('name')
    if not slug:
        return None

    url = f"https://www.ycombinator.com/companies/{slug}"
    
    # Basic info from Algolia
    company_data = {
        'Company Name': name,
        'Batch': company.get('batch', ''),
        'Short Description': company.get('one_liner') or company.get('long_description', '')[:200], # truncated for brevity if needed
        'Founder Names': '',
        'Founder LinkedIn URLs': '',
        'URL': url
    }

    try:
        # Random sleep to be nice
        time.sleep(random.uniform(0.1, 0.5))
        
        response = requests.get(url, headers=HEADERS, timeout=10)
        if response.status_code == 200:
            soup = BeautifulSoup(response.text, 'html.parser')
            element = soup.find(attrs={"data-page": True})
            
            if element:
                data_page = json.loads(element['data-page'])
                props = data_page.get('props', {})
                comp_details = props.get('company', {})
                founders = comp_details.get('founders', [])
                
                founder_names = []
                founder_linkedins = []
                
                for founder in founders:
                    if founder.get('full_name'):
                        founder_names.append(founder['full_name'])
                    if founder.get('linkedin_url'):
                        founder_linkedins.append(founder['linkedin_url'])
                
                company_data['Founder Names'] = ", ".join(founder_names)
                company_data['Founder LinkedIn URLs'] = ", ".join(founder_linkedins)
            else:
                print(f"Warning: No data-page found for {name}")
        else:
             print(f"Warning: Failed to fetch page for {name} (Status: {response.status_code})")

    except Exception as e:
        print(f"Error processing {name}: {e}")

    return company_data

def save_to_csv(data, filename):
    """Save the list of dictionaries to a CSV file."""
    if not data:
        print("No data to save.")
        return

    fieldnames = ['Company Name', 'Batch', 'Short Description', 'Founder Names', 'Founder LinkedIn URLs', 'URL']
    
    try:
        with open(filename, 'w', newline='', encoding='utf-8') as csvfile:
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            writer.writeheader()
            for row in data:
                writer.writerow(row)
        print(f"Successfully saved {len(data)} records to {filename}")
    except Exception as e:
        print(f"Error saving CSV: {e}")

def main():
    print("Starting YC Scraper...")
    
    # 1. Fetch List
    companies = fetch_companies_from_algolia(TARGET_COUNT)
    print(f"Total companies to process: {len(companies)}")
    
    enriched_data = []
    
    # 2. Enrich with Details concurrently
    with concurrent.futures.ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        future_to_company = {executor.submit(get_company_details, company): company for company in companies}
        
        count = 0
        for future in concurrent.futures.as_completed(future_to_company):
            data = future.result()
            if data:
                enriched_data.append(data)
            
            count += 1
            if count % 50 == 0:
                print(f"Processed {count}/{len(companies)}...")

    # 3. Save
    save_to_csv(enriched_data, OUTPUT_FILE)
    print("\nScraping complete!")

if __name__ == "__main__":
    main()
