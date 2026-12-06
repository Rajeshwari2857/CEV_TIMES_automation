from bs4 import BeautifulSoup
import re, os, requests, csv
from flask import Flask, render_template, url_for
from pathlib import Path
from datetime import datetime
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeoutError   #to handle playwright-specific timeout exceptions


views = Flask(__name__, template_folder='../templates')

BASE_DIR = Path(__file__).resolve().parent
FILES_DIR = BASE_DIR / "files"
FILES_DIR.mkdir(exist_ok=True)
LAST_UPDATE_FILE = BASE_DIR / "last_update.txt"


gainers_url = 'https://www.moneycontrol.com/stocks/market-stats/top-gainers-nse'
losers_url = 'https://www.moneycontrol.com/stocks/market-stats/top-losers-nse'


# THIS IS TEMPORARY, ONLY UNTIL IM NOT EXECUTING IN APP.PY
@views.route('/')
def home():
    gainers = read_from_csv(FILES_DIR/ 'gainers.csv')
    losers = read_from_csv(FILES_DIR/ 'losers.csv')
    indices = read_from_csv(FILES_DIR/ 'indices.csv')
    print("Read from CSV:", indices)
    return render_template('posts.html', gainers=gainers, losers=losers, indices=indices)


def scraping_of_companies(url):
    
    companies = []

    try:
        # html content stored in companies
        response = requests.get(url, timeout=15)
        #wait till 15 seconds for the server to respond, then raise a TIMEOUT exception, if it doesnt respond
        
        response.raise_for_status() 
        #checks the status code and prevents the scraper from parsing an error page as if it were data 
        
        soup = BeautifulSoup(response.content, 'lxml')
        # companies.content -> raw bytes 
        # lxml -> parser
        
        table = soup.find(
            'table',
            class_=re.compile(r'^MarketStatsTableWeb_tableEl')
        )

        rows = table.select('tbody tr')
        
        for row in rows[:5]:
            cells = row.select('td')

            # First column: company name
            name_tag = cells[0].select_one('h4 a')

            # Third column: current price
            price_tag = cells[2].select_one('p[class*="stkVal"]')
            
            # Inside third column: price change
            price_change_tag = cells[2].select_one('span')

            if name_tag and price_tag:
                name = name_tag.get_text(strip=True)
                price = price_tag.find(string=True, recursive=False).strip() 
                # Extract only the direct text, excluding nested daily change
                price_change = price_change_tag.get_text(' ', strip=True)

                companies.append({
                    'name': name,
                    'price': price,
                    'change': price_change,
                } 
                )

    except requests.exceptions.Timeout:
        print("This website took too long to respond")
        
    except requests.exceptions.RequestException as e:
        print("Request failed: ", e)
        
    return companies


def update_market_data():
    gainers = scraping_of_companies(gainers_url)
    losers = scraping_of_companies(losers_url)
    indices = nifty_and_sensex(gainers_url)

    save_to_csv(gainers, FILES_DIR / "gainers.csv")
    save_to_csv(losers, FILES_DIR / "losers.csv")
    
    # in case the scraping fails, previously collected data shouldnt be destroyed
    if indices:
        save_to_csv(indices, FILES_DIR / "indices.csv")
    else:
        print("Indices update failed. Previous data retained.")
    
    return None


def read_from_csv(filename):
    companies = []
    
    with open(filename, 'r', newline='', encoding='utf-8') as file:
        reader = csv.DictReader(file)
        
        for row in reader:
            companies.append(row)
            
    return companies
    
    
def nifty_and_sensex(url):
    indices = []

    try:
        # starts playwright and assigns its instance to the variable p, conceptually similar to 
            # with open("data.json", "r") as f:
        with sync_playwright() as p:
            
            # launching a Chromium browser instance (playwright supports 3 browser engines: Chromium, Firefox, Webkit)
            browser = p.chromium.launch(headless=False)
            # headless decides whether the browser window is visible 
            # headless=False: a visible browser opens on screen, 
            # headless=True: browser runs in the bg without opening a visible window
            
            # create a new browser page, like opening a new tab in chrome
            page = browser.new_page()
            # page object allows navigation of websites, execution of javascript and extraction of content programically
            
            page.goto(url, wait_until='domcontentloaded')
            # asks plyawright to wait until the initial HTML document has been parsed, no guarantee that nifty and sensex values have been loaded
            page.wait_for_timeout(5000)
            
            response = page.goto(url, wait_until="domcontentloaded")

            if page.title().strip().lower() == "access denied":
                raise RuntimeError("Moneycontrol denied browser access")
            # prevents the scraper from unnecessarily waiting 10 secs if access has already been denied
            
            if response and response.status >= 400:
                raise RuntimeError(f"HTTP error: {response.status}")
            
            page.wait_for_selector(
                'div[class*="IndicesTicker_web_flexItm"]',
                state="attached",
                timeout=20000
            )
            # wait until a matching element becomes visible
            # playwright uses CSS selectors in wait_for_selector():
                # [class*="abc"]: contains abc
                # [class^="abc"]: starts with abc
                # [class*="^abc"]: contains the literal string "^abc"
            
            html = page.content()
            # requests.get() retrieves server's original response
            # page.content() retrieves the updated HTML, including changes made by JavaScript
            browser.close()
        
        
        soup = BeautifulSoup(html, 'lxml')
        items = soup.find_all(
            'div', 
            class_=re.compile(r'^IndicesTicker_web_flexItm')
        )
        
        print("Matched items:", len(items))

        for item in items:
            name_tag = item.find("span")
            price_tag = item.find(
                "span",
                class_=re.compile(r"^IndicesTicker_web_hl")
            )
            change_tag = item.find(
                "span",
                class_=re.compile(r"^IndicesTicker_web_upDnVal")
            )

            if name_tag and price_tag and change_tag:
                indices.append({
                    "name": name_tag.get_text(strip=True),
                    "price": price_tag.get_text(strip=True),
                    "change": change_tag.get_text(" ", strip=True),
                })

    # handles request related exceptions such as HTTP errors, connection failures or timeout
    except PlaywrightTimeoutError as e:
        print("Request failed:", e)

    # handles any other exceptions
    except Exception as e:
        print("Indices scrape failed:", e)

    print("Freshly scraped indices:", indices)
    return indices


def save_to_csv(companies, filename):
    with open(filename, 'w', newline='', encoding='utf-8') as file:
        # 'w' means write/override
        
        writer = csv.DictWriter(
            file,
            fieldnames=[
                'name', 
                'price',
                'change'
            ] #these names will be extracted from companies dictionary, so 'name', 'price' and 'change' need to be exactly same 
        )
        
        writer.writeheader()
        writer.writerows(companies)
        
        
if __name__ == '__main__':
    views.run(debug=True)