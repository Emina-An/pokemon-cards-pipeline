import json
import logging
import os
import re

import pandas as pd

log = logging.getLogger(__name__)

DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data")
RAW_FILE = os.path.join(DATA_DIR, "raw.json")
CLEAN_FILE = os.path.join(DATA_DIR, "clean.csv")

COLUMNS = [
    "product_id", "name", "set_name", "rarity", "card_number", "price",
    "market_price", "listings", "in_stock", "url", "scraped_at",
]


def clean_text(text):
    # removes non-breaking spaces, line breaks and extra spaces
    if text is None:
        return None
    text = str(text).replace("\xa0", " ")
    text = re.sub(r"\s+", " ", text).strip()
    if text == "":
        return None
    return text


def to_price(text):
    # "$1,234.50" -> 1234.5
    if text is None:
        return None
    text = str(text).replace("$", "").replace(",", "").strip()
    try:
        return float(text)
    except ValueError:
        return None


def to_count(text):
    # "8 listings from" -> 8
    if text is None:
        return None
    found = re.search(r"\d+", str(text).replace(",", ""))
    if found is None:
        return None
    return int(found.group())


def get_id(url):
    # https://www.tcgplayer.com/product/684332/pokemon-me03-perfect-order-poke-pad-081-088 -> 684332
    found = re.search(r"/product/(\d+)", str(url))
    if found is None:
        return None
    return int(found.group(1))


def get_rarity(text):
    # "Uncommon, #081/088" -> "Uncommon"
    if text is None:
        return None
    return text.split(", #")[0].strip()


def get_number(text):
    # "Uncommon, #081/088" -> "081/088"
    # booster packs and boxes have no number
    if text is None or ", #" not in text:
        return None
    return text.split(", #")[1].strip()


def clean():
    with open(RAW_FILE, encoding="utf-8") as f:
        raw = json.load(f)
    df = pd.DataFrame(raw)
    log.info("raw rows: %s", len(df))

    # 1. text normalization
    for column in ["name", "set_name", "rarity"]:
        df[column] = df[column].apply(clean_text)
    df["url"] = df["url"].apply(lambda url: url.split("?")[0])  # cut "?page=1" from the end

    # the site shows rarity and card number in one string, we need two columns
    df["card_number"] = df["rarity"].apply(get_number)
    df["rarity"] = df["rarity"].apply(get_rarity)

    # 2. type conversions: id, prices and counts become numbers, date becomes datetime
    df["product_id"] = df["url"].apply(get_id)
    df["price"] = df["price"].apply(to_price)
    df["market_price"] = df["market_price"].apply(to_price)
    df["listings"] = df["listings"].apply(to_count)
    df["scraped_at"] = pd.to_datetime(df["scraped_at"])

    # 3. missing values
    before = len(df)
    df = df.dropna(subset=["product_id", "name"]).copy()
    log.info("rows without id or name removed: %s", before - len(df))

    no_rarity = df["rarity"].isna().sum()
    df["rarity"] = df["rarity"].fillna("Unknown")      # packs and boxes have no rarity
    df["set_name"] = df["set_name"].fillna("Unknown")
    no_listings = df["listings"].isna().sum()
    df["listings"] = df["listings"].fillna(0)          # nobody sells this product now
    log.info("filled: rarity in %s rows, listings in %s rows", no_rarity, no_listings)

    # a product without sellers is out of stock, its price stays empty
    df["in_stock"] = (df["listings"] > 0).astype(int)

    # 4. duplicates: the order of the catalog can change while we read it,
    # so the same product can be on two pages
    before = len(df)
    df = df.sort_values("scraped_at").drop_duplicates(subset="product_id", keep="last")
    log.info("duplicates removed: %s", before - len(df))

    df["product_id"] = df["product_id"].astype(int)
    df["listings"] = df["listings"].astype(int)
    df["scraped_at"] = df["scraped_at"].dt.strftime("%Y-%m-%d %H:%M:%S")

    df = df[COLUMNS].sort_values("product_id")

    if len(df) < 200:
        raise ValueError("only %s rows after cleaning, need at least 200" % len(df))

    df.to_csv(CLEAN_FILE, index=False, encoding="utf-8")
    log.info("saved %s clean rows to %s", len(df), CLEAN_FILE)
    return len(df)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    clean()
