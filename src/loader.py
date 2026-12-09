import csv
import logging
import os
import sqlite3

log = logging.getLogger(__name__)

PROJECT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
CLEAN_FILE = os.path.join(PROJECT_DIR, "data", "clean.csv")
DB_FILE = os.path.join(PROJECT_DIR, "data", "output.db")
SCHEMA_FILE = os.path.join(PROJECT_DIR, "create_table.sql")

INSERT = """
INSERT OR REPLACE INTO products
    (product_id, name, set_name, rarity, card_number, price,
     market_price, listings, in_stock, url, scraped_at)
VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
"""


def to_float(text):
    # an empty cell in the csv file becomes NULL in the database
    if text == "":
        return None
    return float(text)


def read_rows():
    rows = []
    with open(CLEAN_FILE, encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            rows.append((
                int(row["product_id"]),
                row["name"],
                row["set_name"],
                row["rarity"],
                row["card_number"] or None,
                to_float(row["price"]),
                to_float(row["market_price"]),
                int(row["listings"]),
                int(row["in_stock"]),
                row["url"],
                row["scraped_at"],
            ))
    return rows


def load():
    rows = read_rows()
    log.info("rows to load: %s", len(rows))

    con = sqlite3.connect(DB_FILE)
    try:
        with open(SCHEMA_FILE, encoding="utf-8") as f:
            con.executescript(f.read())

        # INSERT OR REPLACE: if the product is already in the table, its row is updated,
        # so running the pipeline every day does not create duplicates
        con.executemany(INSERT, rows)
        con.commit()

        total = con.execute("SELECT COUNT(*) FROM products").fetchone()[0]
    finally:
        con.close()

    log.info("table products now has %s rows, file %s", total, DB_FILE)
    return total


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    load()
