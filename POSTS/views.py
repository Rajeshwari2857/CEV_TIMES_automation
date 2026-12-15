from bs4 import BeautifulSoup
import re, os, requests, csv
from flask import Flask, render_template, url_for
from pathlib import Path
from datetime import datetime
import yfinance as yf
from LATEST_NEWS import main
from playwright.sync_api import sync_playwright

views = Flask(__name__, template_folder='../templates')


BASE_DIR = Path(__file__).resolve().parent
FILES_DIR = BASE_DIR / "files"
FILES_DIR.mkdir(exist_ok=True)
LAST_UPDATE_FILE = BASE_DIR / "last_update.txt"


gainers_url = 'https://www.moneycontrol.com/stocks/market-stats/top-gainers-nse'
losers_url = 'https://www.moneycontrol.com/stocks/market-stats/top-losers-nse'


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
    indices = nifty_and_sensex()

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
    
    
def read_from_json(filename):
    try:   
        with open(filename, 'r', newline='', encoding='utf-8') as file:
            data = main.json.load(file)
            
    except (OSError, main.json.JSONDecodeError) as e:
        print(f"Could not read {filename}: {e}")
        
    return data

    
def nifty_and_sensex():
    indices = []

    symbols = {
        "NIFTY 50" : "^NSEI",
        "SENSEX" : "^BSESN",
    }
    for name, symbol in symbols.items():
        try: 
            ticker = yf.Ticker(symbol)
            data = ticker.history(period="5d")
            
            closing_prices = data["Close"].dropna()
            
            latest_close = closing_prices.iloc[-1]
            previous_close = closing_prices.iloc[-2]

            change = latest_close - previous_close
            percentage = (change / previous_close) * 100

            # .2f rounds up the number to 2 decimal places
            indices.append({
                "name": name,
                "price": f"{latest_close:.2f}",
                "change": f"{change:+.2f} ({percentage:+.2f}%)"
            })
            
        # handles any other exceptions
        except Exception as e:
            print("Indices scrape failed:", e)

    return indices


def capture_poster(url):

    with sync_playwright() as p:

        browser = p.chromium.launch(headless=True)

        try:
            page = browser.new_page(
                viewport={"width": 1400, "height": 2000},
                device_scale_factor=2
            )

            page.goto(url, wait_until="load")
            # goes to posts webpage and waits for the page's load event

            page.evaluate("document.fonts.ready")
            # executes js inside chromium and waits for custom fonts to finish loading

            poster = page.locator("#poster")
            # locates the html element with id="poster"

            image = poster.screenshot(type="png")
            # takes a ss of tht particular element
            # stored as bytes in server rather than a file on server in a variable image

            return image

        finally:
            browser.close()
            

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