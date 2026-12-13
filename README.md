# Pokemon Cards Pipeline: from tcgplayer.com to SQLite with Apache Airflow

This is the final project of the course *Data Collection & Preparation*, KBTU. Author: Anuarbekova Emina (23B151629).

A mini data pipeline that collects Pokemon trading card products from a JavaScript-rendered website, cleans them and saves them into a SQLite table. Apache Airflow runs the whole pipeline once a day.

```
tcgplayer.com → scraper.py → raw.json → cleaner.py → clean.csv → loader.py → output.db
```

## Website

The data source is the Pokemon product catalog of [TCGplayer](https://www.tcgplayer.com/search/pokemon/product?productLineName=pokemon&view=grid), the largest US marketplace for trading card games. The catalog has about 33,000 products, 24 per page; the page number is set at the end of the URL:

```
https://www.tcgplayer.com/search/pokemon/product?productLineName=pokemon&view=grid&page=1
```

**Why the site is dynamic.** The server returns a page without products: its only text says that the site does not work without JavaScript. The product cards are drawn by JavaScript in the browser, so a plain `requests` call gets no data. The scraper uses Selenium to control a real (headless) Chrome browser.

**robots.txt.** The catalog pages are allowed, and the site asks for a 10-second pause between requests (`Crawl-Delay: 10`). The scraper waits 10 seconds after each page.

## Project structure

```
pokemon-cards-pipeline/
│ README.md
│ requirements.txt      Python packages for running the scripts by hand
│ airflow_dag.py        Airflow DAG: scraping >> cleaning >> loading
│ create_table.sql      schema of the SQLite table
│ Dockerfile            Airflow 2.10.5 image + Chromium + Selenium
│ docker-compose.yml    runs Airflow on http://localhost:8080
├── src/
│   ├── scraper.py      step 1: collect product cards with Selenium
│   ├── cleaner.py      step 2: clean the data with pandas
│   └── loader.py       step 3: load the data into SQLite
├── data/
│   ├── raw.json        raw records as they are on the site
│   ├── clean.csv       cleaned records
│   └── output.db       SQLite database, table products
└── logs/               Airflow logs of the last successful run
```

## How the pipeline works

| Step | Code | Input | Output |
| --- | --- | --- | --- |
| 1. Scraping | `src/scraper.py` | catalog pages 1–13 | `data/raw.json` |
| 2. Cleaning | `src/cleaner.py` | `data/raw.json` | `data/clean.csv` |
| 3. Loading | `src/loader.py` + `create_table.sql` | `data/clean.csv` | `data/output.db` |

**1. Scraping.** Headless Chrome opens 13 catalog pages. On each page the scraper waits up to 30 seconds until JavaScript draws the first product card (`WebDriverWait` + `expected_conditions`), reads 6 fields of every card with CSS selectors, plus the product link and the scraping time, and pauses for 10 seconds. 13 pages × 24 cards = 312 records. If fewer than 200 records are collected, the task fails and Airflow retries it.

**2. Cleaning** (pandas):

| Cleaning step | What the code does | Example |
| --- | --- | --- |
| Text normalization | removes extra spaces and line breaks; cuts `?page=` from links; splits rarity and card number | `"Pikachu Rare, #025/128"` → `Pikachu Rare` + `025/128` |
| Type conversion | prices to float, listings and product id to int, time to datetime | `"$1.00"` → `1.0`, `"5 listings from"` → `5` |
| Missing values | drops rows without id or name; fills empty rarity and set with `Unknown` and empty listings with 0; keeps an empty price | 30 products have no price |
| Duplicates | removes repeated `product_id`, keeps the newest record | 0 in the last run |

A new column `in_stock` is 1 if the product has at least one seller and 0 if it has none.

**3. Loading.** The loader runs `create_table.sql` (`CREATE TABLE IF NOT EXISTS`) and inserts all rows with `INSERT OR REPLACE`. If a product is already in the table, its row is updated, so running the pipeline every day does not create duplicates.

## Data dictionary

Table `products` in `data/output.db`, one row = one product.

| Column | Type | Description | Nullable |
| --- | --- | --- | --- |
| product_id | INTEGER PRIMARY KEY | product id from the product link | No |
| name | TEXT NOT NULL | product name | No |
| set_name | TEXT NOT NULL | card set; `Unknown` if missing | No |
| rarity | TEXT NOT NULL | rarity; `Unknown` if missing | No |
| card_number | TEXT | number in the set, e.g. `025/128` | Yes: packs, boxes, code cards |
| price | REAL CHECK (price > 0) | lowest price with shipping, USD | Yes: out of stock |
| market_price | REAL | market price, USD | Yes |
| listings | INTEGER NOT NULL DEFAULT 0 | number of sellers | No |
| in_stock | INTEGER NOT NULL DEFAULT 1 | 1 = on sale, 0 = not | No |
| url | TEXT NOT NULL UNIQUE | link to the product page | No |
| scraped_at | TEXT NOT NULL | scraping time, `YYYY-MM-DD HH:MM:SS` | No |

## How to run scraping (without Airflow)

Requirements: Python 3.11 and Google Chrome.

```bash
pip install -r requirements.txt
python src/scraper.py    # about 4 minutes, writes data/raw.json
python src/cleaner.py    # writes data/clean.csv
python src/loader.py     # writes data/output.db
```

## How to run Airflow

Requirements: Docker Desktop. Airflow does not run on Windows directly, so it runs in a container.

```bash
docker compose up -d --build    # first start, building the image takes 10–15 minutes
```

1. Open http://localhost:8080 and log in as `admin` / `admin`.
2. The DAG `tcgplayer_pokemon_pipeline` starts paused: turn it on with the switch next to its name.
3. Trigger it with the ▶ button, or wait for the daily run.

| Action | Command |
| --- | --- |
| Stop Airflow | `docker compose stop` |
| Start it again | `docker compose start` |

DAG settings: `schedule="@daily"`, `catchup=False`, `max_active_runs=1`, `retries=2`, `retry_delay=5 minutes`. Each task writes its progress with Python `logging`; Airflow keeps a log file per task in `logs/dag_id=…/run_id=…/task_id=…/attempt=1.log`.

## Expected output

All three tasks end in the `success` state in about 5 minutes, and the logs show:

```
scraping:  page 13: 312 rows in total
           saved 312 rows to .../data/raw.json
cleaning:  raw rows: 312
           rows without id or name removed: 0
           duplicates removed: 0
           saved 312 rows to .../data/clean.csv
loading:   rows to load: 312
           table products now has 312 rows
```

Check the table:

```bash
sqlite3 data/output.db "SELECT COUNT(*) FROM products;"
```

```
312
```

First rows of the table after the last run:

| product_id | name | set_name | rarity | price | listings |
| --- | --- | --- | --- | --- | --- |
| 42405 | Ponyta | Base Set | Common | 0.45 | 6 |
| 246816 | Psyduck | SWSH07: Evolving Skies | Common | 0.40 | 10 |
| 246847 | Eevee | SWSH07: Evolving Skies | Common | 0.23 | 11 |
| 246881 | Pikachu | SWSH07: Evolving Skies | Common | 0.32 | 10 |
| 250303 | Pikachu | Celebrations | Holo Rare | 5.99 | 8 |

## Last successful run

| | |
| --- | --- |
| Run ID | `scheduled__2026-12-12T00:00:00+00:00` |
| Start – end (UTC) | 13.12.2026, 15:49:03 – 15:53:59 |
| Duration | 4 min 56 s |
| Rows scraped / cleaned / in the table | 312 / 312 / 312 |
| Dataset | 30 card sets, 14 rarity values, 30 products out of stock |

Prices on the site change every day, so the numbers in a new run will differ slightly.
