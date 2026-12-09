-- one row = one product from the Pokemon catalog of tcgplayer.com
CREATE TABLE IF NOT EXISTS products (
    product_id   INTEGER PRIMARY KEY,           -- id from the product url
    name         TEXT    NOT NULL,
    set_name     TEXT    NOT NULL,              -- card set, for example 'ME03: Perfect Order'
    rarity       TEXT    NOT NULL,              -- 'Unknown' if the site shows no rarity
    card_number  TEXT,                          -- number in the set, empty for packs and boxes
    price        REAL    CHECK (price > 0),     -- lowest price in USD, empty if out of stock
    market_price REAL,                          -- market price in USD
    listings     INTEGER NOT NULL DEFAULT 0,    -- how many offers from sellers
    in_stock     INTEGER NOT NULL DEFAULT 1,    -- 1 if somebody sells it, 0 if not
    url          TEXT    NOT NULL UNIQUE,
    scraped_at   TEXT    NOT NULL               -- 'YYYY-MM-DD HH:MM:SS'
);
