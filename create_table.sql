CREATE TABLE IF NOT EXISTS products (
    product_id   INTEGER PRIMARY KEY,
    name         TEXT    NOT NULL,
    set_name     TEXT    NOT NULL,
    rarity       TEXT    NOT NULL,
    card_number  TEXT,
    price        REAL    CHECK (price > 0),
    market_price REAL,
    listings     INTEGER NOT NULL DEFAULT 0,
    in_stock     INTEGER NOT NULL DEFAULT 1,
    url          TEXT    NOT NULL UNIQUE,
    scraped_at   TEXT    NOT NULL
);
