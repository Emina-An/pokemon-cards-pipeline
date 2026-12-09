import logging
import os
import sqlite3

import pandas as pd

log = logging.getLogger(__name__)

PROJECT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
CLEAN_FILE = os.path.join(PROJECT_DIR, "data", "clean.csv")
DB_FILE = os.path.join(PROJECT_DIR, "data", "output.db")
SCHEMA_FILE = os.path.join(PROJECT_DIR, "create_table.sql")

COLUMNS = [
    "product_id", "name", "set_name", "rarity", "card_number", "price",
    "market_price", "listings", "in_stock", "url", "scraped_at",
]

INSERT = """
INSERT OR REPLACE INTO products
    (product_id, name, set_name, rarity, card_number, price,
     market_price, listings, in_stock, url, scraped_at)
VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
"""


def load():
    df = pd.read_csv(CLEAN_FILE, dtype={"card_number": str})
    log.info(f"rows to load: {len(df)}")

    df = df.astype(object).where(df.notna(), None)
    rows = df[COLUMNS].values.tolist()

    con = sqlite3.connect(DB_FILE)
    try:
        with open(SCHEMA_FILE, encoding="utf-8") as f:
            con.executescript(f.read())

        con.executemany(INSERT, rows)
        con.commit()

        total = con.execute("SELECT COUNT(*) FROM products").fetchone()[0]
    finally:
        con.close()

    log.info(f"table products now has {total} rows, file {DB_FILE}")
    return total


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    load()
