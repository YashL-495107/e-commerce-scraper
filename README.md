# e-commerce-scraper

> Work in progress — portfolio sample 1: a daily e-commerce price & stock tracker with cleaning, validation and quality reports.

## Output contract

A separate dashboard reads these files, so their paths and columns are kept stable.

| File | What it holds |
|---|---|
| `data/latest.csv` | the newest clean snapshot (one row per product) |
| `data/history.parquet` | all successful runs appended, with a `run_date` column |
| `data/changes_latest.csv` | price changes and stock events from the latest run |
| `reports/latest.json` | the quality report for the latest run |

**`run_date` is the UTC date of the run** (not your local date), and `scraped_at` is a UTC timestamp. A run at 02:00 in India (UTC+5:30) is still dated the previous day.

### `data/latest.csv` columns

| Column | Type | Notes |
|---|---|---|
| `product_id` | text | the site's UPC |
| `url` | text | product page |
| `title` | text | trimmed, whitespace-normalised |
| `brand` | text / empty | always empty here: the site shows no brand |
| `category` | text | the site's own category label, kept exactly as shown. Some books are labelled **`Default`** or **`Add a comment`** by the site itself; we keep those rather than invent a "better" category. |
| `price` | decimal | |
| `currency` | text | ISO 4217 code, e.g. `GBP` |
| `original_price` | decimal / empty | empty here: the site shows no "was" price |
| `discount_pct` | decimal / empty | only computed when both prices are shown |
| `stock_status` | text | `IN_STOCK`, `LOW_STOCK`, `OUT_OF_STOCK` or `UNKNOWN` |
| `stock_qty` | integer / empty | from "In stock (22 available)" |
| `rating` | integer / empty | 0–5 stars |
| `review_count` | integer / empty | |
| `scraped_at` | UTC timestamp | |
| `run_date` | date | UTC date of the run |
| `is_simulated` | bool | `False` for real data; `True` only in the clearly labelled demo-replay files |
| `anomaly_flags` | text | `;`-separated, e.g. `price_non_positive;price_jump`; empty = none |

Empty cells mean the site didn't show the value: nothing is guessed.

**Encoding:** CSV and Markdown files are UTF-8 **with a BOM** so Excel and Windows PowerShell 5.1 display characters like `’ — £` correctly. pandas, Python's `csv` module and Streamlit read them without any extra options. JSON is plain UTF-8.

## Problems I caught

- **`£` turning into `Â£`.** The site doesn't declare a character set in its HTTP headers, so a client can guess wrong and decode `£` as `Â£`. The HTTP client is pinned to UTF-8, and the cleaning step strips a stray `Â` as a safety net (covered by a test).
- **Garbled text in Excel and PowerShell on Windows.** Excel and Windows PowerShell 5.1 read UTF-8 files without a BOM as ANSI, so a report title showed `â€”` and `âœ…`, and Excel would show "Shakespeare’s" as "Shakespeareâ€™s". Found while testing on Windows; fixed by writing CSV and Markdown as `utf-8-sig` (UTF-8 with BOM), with a test that checks the BOM is there and that JSON has none.

## Legal & ethics note

- **Target:** [books.toscrape.com](https://books.toscrape.com), a public sandbox catalogue built specifically for people to practise web scraping. It does not publish a `robots.txt` (the URL returns 404), so no paths are disallowed; the scraper still checks robots.txt on every run and stays rate-limited and polite.
- **Data used:** only public product information (title, price, stock, rating, category, URL). No login, no accounts, no personal data.
- **Simulated data:** because the sandbox's prices never change, this repo includes a *demo replay* mode that applies **simulated** price and stock changes to a copy of the data so the change-tracking output can be shown. Anything simulated is labelled `SIMULATED` / `is_simulated = true` wherever it appears and is never mixed into the real `data/` folder.
