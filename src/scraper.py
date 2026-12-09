import json
import logging
import os
import time
from datetime import datetime

from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait

log = logging.getLogger(__name__)

DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data")
RAW_FILE = os.path.join(DATA_DIR, "raw.json")

# Pokemon catalog of the TCGplayer marketplace, there are 24 products on one page
URL = "https://www.tcgplayer.com/search/pokemon/product?productLineName=pokemon&view=grid&page={page}"
PAGES = 13   # 13 pages * 24 products = 312 products
PAUSE = 10   # robots.txt of the site asks to wait 10 seconds between requests (Crawl-Delay: 10)

CARD = ".search-result"
TITLE = ".product-card__title"
SET_NAME = ".product-card__set-name__variant"
RARITY = ".product-card__rarity__variant"
LISTINGS = ".inventory__listing-count"
PRICE = ".inventory__price-with-shipping"
MARKET_PRICE = ".product-card__market-price--value"


def make_driver():
    options = webdriver.ChromeOptions()
    options.add_argument("--headless=new")
    options.add_argument("--window-size=1400,1000")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    # the site formats numbers by the browser language, with English we always get "1,234.50"
    options.add_argument("--lang=en-US")
    options.add_experimental_option("prefs", {"intl.accept_languages": "en-US,en"})

    # in Docker chromium comes from apt, so its path is passed in env variables
    chrome_bin = os.environ.get("CHROME_BIN")
    driver_path = os.environ.get("CHROMEDRIVER_PATH")
    if chrome_bin:
        options.binary_location = chrome_bin
    if driver_path:
        return webdriver.Chrome(service=Service(driver_path), options=options)
    return webdriver.Chrome(options=options)


def get_text(card, selector):
    found = card.find_elements(By.CSS_SELECTOR, selector)
    if len(found) == 0:
        return None
    return found[0].get_attribute("textContent")


def read_card(card):
    link = card.find_elements(By.CSS_SELECTOR, "a")
    if len(link) == 0:
        return None

    # everything is saved as it is on the site, cleaning is done in cleaner.py
    return {
        "name": get_text(card, TITLE),
        "set_name": get_text(card, SET_NAME),
        "rarity": get_text(card, RARITY),
        "listings": get_text(card, LISTINGS),
        "price": get_text(card, PRICE),
        "market_price": get_text(card, MARKET_PRICE),
        "url": link[0].get_attribute("href"),
        "scraped_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }


def scrape():
    os.makedirs(DATA_DIR, exist_ok=True)
    rows = []

    driver = make_driver()
    try:
        for page in range(1, PAGES + 1):
            driver.get(URL.format(page=page))

            # The server sends an empty page, the cards are added later by JavaScript.
            # So we wait until the first card appears.
            WebDriverWait(driver, 30).until(lambda d: len(d.find_elements(By.CSS_SELECTOR, CARD)) > 0)
            time.sleep(2)  # give the page a moment to draw all the cards

            cards = driver.find_elements(By.CSS_SELECTOR, CARD)
            for card in cards:
                row = read_card(card)
                if row is not None:
                    rows.append(row)
            log.info("page %s: %s cards, %s rows in total", page, len(cards), len(rows))

            time.sleep(PAUSE)
    finally:
        driver.quit()

    # if the site gave almost nothing, fail the task so Airflow retries it
    if len(rows) < 200:
        raise RuntimeError("only %s products scraped, expected at least 200" % len(rows))

    with open(RAW_FILE, "w", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False, indent=1)

    log.info("saved %s raw rows to %s", len(rows), RAW_FILE)
    return len(rows)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    scrape()
