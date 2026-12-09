import json
import logging
import os
import time
from datetime import datetime

from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

log = logging.getLogger(__name__)

DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data")
RAW_FILE = os.path.join(DATA_DIR, "raw.json")

URL = "https://www.tcgplayer.com/search/pokemon/product?productLineName=pokemon&view=grid&page={}"
PAGES = 13
PAUSE = 10

CARD = ".search-result"
FIELDS = {
    "name": ".product-card__title",
    "set_name": ".product-card__set-name__variant",
    "rarity": ".product-card__rarity__variant",
    "listings": ".inventory__listing-count",
    "price": ".inventory__price-with-shipping",
    "market_price": ".product-card__market-price--value",
}


def make_driver():
    options = webdriver.ChromeOptions()
    options.add_argument("--headless=new")
    options.add_argument("--window-size=1400,1000")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--lang=en-US")
    options.add_experimental_option("prefs", {"intl.accept_languages": "en-US,en"})

    if os.environ.get("CHROME_BIN"):
        options.binary_location = os.environ["CHROME_BIN"]
        return webdriver.Chrome(service=Service(os.environ["CHROMEDRIVER_PATH"]), options=options)
    return webdriver.Chrome(options=options)


def read_card(card):
    links = card.find_elements(By.CSS_SELECTOR, "a")
    if not links:
        return None

    row = {}
    for field, selector in FIELDS.items():
        found = card.find_elements(By.CSS_SELECTOR, selector)
        row[field] = found[0].get_attribute("textContent") if found else None
    row["url"] = links[0].get_attribute("href")
    row["scraped_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    return row


def scrape():
    os.makedirs(DATA_DIR, exist_ok=True)
    rows = []
    driver = make_driver()

    try:
        for page in range(1, PAGES + 1):
            driver.get(URL.format(page))

            WebDriverWait(driver, 30).until(EC.presence_of_element_located((By.CSS_SELECTOR, CARD)))
            time.sleep(2)

            for card in driver.find_elements(By.CSS_SELECTOR, CARD):
                row = read_card(card)
                if row:
                    rows.append(row)
            log.info(f"page {page}: {len(rows)} rows in total")

            time.sleep(PAUSE)
    finally:
        driver.quit()

    if len(rows) < 200:
        raise RuntimeError(f"only {len(rows)} products scraped, expected at least 200")

    with open(RAW_FILE, "w", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False, indent=1)
    log.info(f"saved {len(rows)} rows to {RAW_FILE}")
    return len(rows)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    scrape()
