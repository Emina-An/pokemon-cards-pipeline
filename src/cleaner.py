import logging
import os

import pandas as pd

log = logging.getLogger(__name__)

DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data")
RAW_FILE = os.path.join(DATA_DIR, "raw.json")
CLEAN_FILE = os.path.join(DATA_DIR, "clean.csv")

COLUMNS = [
    "product_id", "name", "set_name", "rarity", "card_number", "price",
    "market_price", "listings", "in_stock", "url", "scraped_at",
]


def clean_text(column):
    column = column.str.replace(r"\s+", " ", regex=True)
    column = column.str.strip()
    return column.replace("", pd.NA)


def to_price(column):
    column = column.str.replace(r"[$,]", "", regex=True)
    return pd.to_numeric(column, errors="coerce")


def to_count(column):
    column = column.str.replace(",", "")
    return pd.to_numeric(column.str.extract(r"(\d+)")[0])


def get_id(column):
    return pd.to_numeric(column.str.extract(r"/product/(\d+)")[0])


def get_rarity(column):
    return column.str.split(", #").str[0]


def get_number(column):
    return column.str.split(", #").str[1]


def clean():
    df = pd.read_json(RAW_FILE, dtype=False)
    log.info(f"raw rows: {len(df)}")

    df["name"] = clean_text(df["name"])
    df["set_name"] = clean_text(df["set_name"])
    df["rarity"] = clean_text(df["rarity"])
    df["url"] = df["url"].str.split("?").str[0]

    df["card_number"] = get_number(df["rarity"])
    df["rarity"] = get_rarity(df["rarity"])

    df["product_id"] = get_id(df["url"])
    df["price"] = to_price(df["price"])
    df["market_price"] = to_price(df["market_price"])
    df["listings"] = to_count(df["listings"])
    df["scraped_at"] = pd.to_datetime(df["scraped_at"])

    log.info(f"missing values before:\n{df.isna().sum()}")

    before = len(df)
    df = df.dropna(subset=["product_id", "name"])
    log.info(f"rows without id or name removed: {before - len(df)}")

    df["rarity"] = df["rarity"].fillna("Unknown")
    df["set_name"] = df["set_name"].fillna("Unknown")
    df["listings"] = df["listings"].fillna(0)

    df["in_stock"] = (df["listings"] > 0).astype(int)

    before = len(df)
    df = df.sort_values("scraped_at")
    df = df.drop_duplicates(subset="product_id", keep="last")
    log.info(f"duplicates removed: {before - len(df)}")

    df["product_id"] = df["product_id"].astype(int)
    df["listings"] = df["listings"].astype(int)
    df["scraped_at"] = df["scraped_at"].dt.strftime("%Y-%m-%d %H:%M:%S")
    df = df[COLUMNS].sort_values("product_id")

    if len(df) < 200:
        raise ValueError(f"only {len(df)} rows after cleaning, need at least 200")

    df.to_csv(CLEAN_FILE, index=False, encoding="utf-8")
    log.info(f"saved {len(df)} rows to {CLEAN_FILE}")
    return len(df)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    clean()
