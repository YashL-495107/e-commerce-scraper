# E-commerce price & stock tracker

**A daily Python pipeline that scrapes a product catalogue, cleans and validates it, tracks price and stock changes, and fails loudly when data quality drops.**

[![Daily scrape](https://github.com/YashL-495107/e-commerce-scraper/actions/workflows/daily.yml/badge.svg)](https://github.com/YashL-495107/e-commerce-scraper/actions/workflows/daily.yml)
[![CI](https://github.com/YashL-495107/e-commerce-scraper/actions/workflows/ci.yml/badge.svg)](https://github.com/YashL-495107/e-commerce-scraper/actions/workflows/ci.yml)

**See this data as a live dashboard: https://ecommerce-price-dashboard.streamlit.app/**

**Live demo: [Google Sheet updated daily](https://docs.google.com/spreadsheets/d/1GIk-iekEgdy5frjOGp4Mttmn1HGuIxXYijGKl3SCqFw/edit?gid=1372341159#gid=1372341159)** (view-only: `latest`, `changes_latest` and `run_log` tabs, refreshed by every scheduled run)

![GitHub Actions run summary: quality report and PASS](docs/actions_summary.png)

> AI does 80% of the work fast. I make sure the last 20% is right, and I keep it running.
> This repo is that last 20%: validation, quality reports, change tracking, scheduling and loud failures.

---

## Source A: real daily fuel prices in France (v2)

The second source tracks **real prices that really change every day**: about 36,000 station + fuel prices across France, from the French government's official open data. Every run checks all of France. It commits detailed rows for 5 departments (13 Bouches-du-Rhône, 31 Haute-Garonne, 33 Gironde, 59 Nord, 69 Rhône; configurable) and a summary of every department.

> **Source and licence (attribution):** *Prix des carburants en France – flux quotidien*, Ministère de l'Économie (DGCCRF), published at [prix-carburants.gouv.fr/rubrique/opendata](https://www.prix-carburants.gouv.fr/rubrique/opendata/) under the [Licence Ouverte / Open Licence v2.0 (Etalab)](https://www.etalab.gouv.fr/wp-content/uploads/2017/04/ETALAB-Licence-Ouverte-v2.0.pdf). The date the publisher last updated each file (its HTTP `Last-Modified`) is recorded in every report (`reports/fuel/latest.md`, `source.last_modified` in `latest.json`) and in the Google Sheet `fuel_source` tab. Data processed by this project: cleaned, validated, filtered to the departments above and aggregated.

**How it's fetched.**
- **Download:** one request a day for the official daily ZIP file, `https://donnees.roulez-eco.fr/opendata/jour/<YYYYMMDD>`.
- **Not scraped:** no web pages, and no API key.
- **robots.txt:** that host publishes none (HTTP 404). The pipeline still checks it on every run.
- **Station names and brands** are not in the open data (the publisher excludes them on purpose). So `brand` is empty, and `title` is a **label we derive** from published fields, for example `Gazole · 13001 Marseille · #13001004`. It is not a real station name.

### Run it (Windows PowerShell)

```powershell
python -m scraper fuel run --dry-run                 # yesterday's file: download + all checks, writes nothing
python -m scraper fuel run --date 2026-12-05         # one day, into out\data\fuel and out\reports\fuel
python -m scraper fuel daily                         # every missing recent day (first time: the last 30 days)
python -m scraper fuel export-sheets                 # optional: fuel_latest, fuel_changes, fuel_source tabs
```

In GitHub Actions, the `fuel` job in `daily.yml` runs `python -m scraper fuel daily --out data/fuel --reports reports/fuel`.
- It runs **independently of the books job**: either one can fail without blocking the other.
- **First run:** it back-fills the last 30 daily files as normal runs (same checks, same rules), so there's a month of real history and real price changes from day one.
- **Later runs:** each one processes yesterday's file and retries any missing day among the last 3. That covers a file published late.

**A late file is not a failure.** If the source hasn't published a day's file yet, or republished a stale one:
- the run is **`SKIPPED`**, recorded with that status in `reports/fuel/run_log.csv` and its report;
- the job shows a **yellow warning** and stays green, because the next morning's run retries that day automatically;
- the job only goes **red** when the newest day we hold is more than 2 days old (`max_data_age_days` in `config.yaml`), i.e. two days in a row are missing.

A robots.txt block is never just skipped: it's a real failure.

Exit codes for the fuel commands:
- `0`: OK, including a skipped day;
- `1`: crash;
- `2`: quality check failed;
- `4`: Sheets export failed;
- `5`: data too old (or, for `--dry-run`, that day's file isn't published).

### Checks on every run

| Check | Fails when | Why |
|---|---|---|
| `robots_txt` | the host's robots.txt disallows the file | we only fetch what the publisher allows |
| `source_published` → **SKIPPED** | the file for that date isn't a ZIP holding `PrixCarburants_quotidien_<date>.xml` | the server answers **HTTP 200 with an HTML page** for unpublished days, so a status check alone would miss it |
| `source_fresh` → **SKIPPED** | fewer than 5% of prices were updated on that date, **in Paris time** (the day the file covers) | catches a stale re-publication of an old file, which scores 0%. Quiet Sundays pass, because many stations update just after midnight Paris time |
| `price_validity` | more than 1% of prices are outside 0.30–5.00 €/L | many outliers at once mean the format changed (e.g. thousandths instead of euros) |
| `required_fields` | more than 5% of rows miss postcode, city, or a price on an in-stock row | out-of-stock rows legitimately have no price, so they don't count |
| `row_count` | all-France rows fall more than 30% below the trailing 7-run average (first run: minimum 20,000) | same gate as the books source |
| `stale_price_share` | never (information only) | share of prices not updated for more than 7 days, about 20% on a normal day |

Per-row `anomaly_flags`:
- `price_non_positive`;
- `price_out_of_range`;
- `missing_required:<field>`;
- `price_jump`: a move of more than 20% since the previous run. Only the committed departments have history, so only they can get this flag.

A failed or skipped day writes its report and its `run_log.csv` row, but **never touches `data/fuel/`**.

**Two jobs, one branch.** The books and fuel jobs run in parallel, and both push to `main`, so the second push would be rejected. Each job therefore rebases its commit onto the newest `main` before pushing, up to 3 tries. The two jobs never write the same files, so the rebase can't conflict. Two whole "Daily scrape" runs never overlap: a `concurrency` group queues the second one. Only runs on `main` commit data; a manual run on another branch is a test run.

### Fuel output contract (`data/fuel/`, `reports/fuel/`)

| File | What it holds |
|---|---|
| `data/fuel/latest.csv` | newest clean snapshot, committed departments, one row per station + fuel |
| `data/fuel/changes_latest.csv` | events between the newest run and the one before: `PRICE_CHANGE`, `OUT_OF_STOCK`, `BACK_IN_STOCK`, `NEW`, `REMOVED` |
| `data/fuel/history/<YYYY-MM-DD>.parquet` | one immutable compact file per run date |
| `data/fuel/history/index.json` | **manifest** of those files (date, file name, row count, size), rewritten on every run, because raw.githubusercontent.com can't list a folder |
| `data/fuel/summary_latest.csv` + `summary/<YYYY-MM-DD>.parquet` | **all of France**: one row per department + fuel |
| `reports/fuel/latest.json` / `.md`, `run_<date>.*`, `run_log.csv` | quality report per run, with source attribution; one run-log row per run |

`latest.csv` columns:
- **Identity and label:**
  - `product_id` (`<station_id>-<fuel>`), `station_id`;
  - `title` (derived label);
  - `brand` (always empty);
  - `category` (fuel as published: Gazole, SP95, SP98, E10, E85, GPLc).
- **Price and stock:**
  - `price` (€ per litre, 3 decimals), `currency` (`EUR`), `unit` (`litre`);
  - `stock_status`: `IN_STOCK`, or `OUT_OF_STOCK` during a temporary shortage (`price` is then empty);
  - `shortage_since`;
  - `price_updated_at` (when the station last changed the price; UTC, converted from Paris time).
- **Location:**
  - `address`, `postcode`, `city`;
  - `department_code`, `department`, `region_code`, `region`: derived from the postcode, with Corsica as 2A/2B and overseas as 97x; names from INSEE in `scraper/fuel/departments.csv`;
  - `latitude`, `longitude`;
  - `road_type` (`motorway` / `road`), `station_closed`.
- **Run:**
  - `scraped_at` (UTC download time);
  - `run_date`: **the day the official file covers**, i.e. yesterday for a morning run. This differs from books, where `run_date` is the UTC run date.
  - `anomaly_flags`.

`changes_latest.csv`:
- the same columns as the books changes file;
- plus `category`, `department_code`, `department`;
- `pct_change` in %;
- `is_simulated` is always false here: this is real data.

**`data/fuel/history/index.json`** (plain UTF-8 JSON, no BOM). It is rebuilt from the files actually in the folder at the end of **every** fuel run: PASS, FAIL, a skipped (unpublished) day, a back-fill, or an "already up to date" morning. It never lists a day that has no file. Row counts come from each Parquet file's footer, so building it loads no data.

```json
{
  "version": 1,
  "generated_at": "2026-12-07T06:21:04Z",
  "description": "Fuel price history: one Parquet file per run date ...",
  "count": 30,
  "first_date": "2026-11-06",
  "last_date": "2026-12-05",
  "total_rows": 131465,
  "files": [
    {"date": "2026-11-06", "file": "2026-11-06.parquet", "rows": 4361, "bytes": 63908},
    {"date": "2026-12-05", "file": "2026-12-05.parquet", "rows": 4397, "bytes": 62356}
  ]
}
```

| Field | Notes |
|---|---|
| `version` | manifest format version (currently `1`); bumped only if a field changes meaning |
| `generated_at` | UTC time the manifest was written |
| `count`, `first_date`, `last_date`, `total_rows` | totals over the listed files (`first_date`/`last_date` are `null` when there are none) |
| `files[].date` | the day the file covers (same as its `run_date`), `YYYY-MM-DD`, oldest first |
| `files[].file` | file name, **relative to the `history/` folder** |
| `files[].rows`, `files[].bytes` | rows in that file and its size on disk |

Reading all history from GitHub (e.g. in the dashboard):

```python
import pandas as pd, requests

base = "https://raw.githubusercontent.com/YashL-495107/e-commerce-scraper/main/data/fuel/history/"
index = requests.get(base + "index.json", timeout=30).json()
history = pd.concat(pd.read_parquet(base + f["file"]) for f in index["files"])
```

Locally, read only the Parquet files: `pd.concat(pd.read_parquet(p) for p in sorted(Path("data/fuel/history").glob("*.parquet")))`. A plain `pd.read_parquet("data/fuel/history/")` no longer works, because pyarrow would also try to read `index.json` as Parquet.

History files keep only `run_date, product_id, station_id, category, department_code, postcode, city, price, stock_status, shortage_since, price_updated_at, anomaly_flags`. Join on `station_id` with `latest.csv` for address and coordinates.

**Why one small file per day:**
- git stores every version of a file in full. Rewriting one growing `history.parquet` daily would grow the repo quadratically; a new ~62 KB file a day grows it by about 23 MB a year.
- `latest.csv` (~1.1 MB, ~4,400 rows) is rewritten daily. That adds roughly 150 KB a day of compressed git history.
- To store all of France instead, add departments in `config.yaml`. Each one adds a few hundred rows a day.

---

## Problem → solution

**Problem.** You want to know every day what competitors charge and what is in stock. A quick scraper works once, then quietly breaks: the site changes its layout, half the rows come back empty, a price parses as `0`, and nobody notices until a wrong decision has been made.

**Solution.** A small, boring, reliable pipeline:

| Need | How this repo handles it |
|---|---|
| Fresh data every day | GitHub Actions runs at 06:17 UTC and commits the new data. No server to pay for. |
| Clean, typed columns | Prices → decimal + ISO currency (`GBP`); stock text → `IN_STOCK` / `LOW_STOCK` / `OUT_OF_STOCK` / `UNKNOWN`; text trimmed; deduplicated on product id. |
| Never invent data | Anything the site doesn't show stays empty, and the report shows the null rate per field. |
| See what changed | `changes_latest.csv`: price changes (old → new, %), sold out, back in stock, new, removed. |
| Catch bad data | Rows with no id are dropped *with a reason*; price ≤ 0, >50% price jumps and missing prices are flagged. |
| Know when it breaks | Job goes **red** if rows fall >30% below the trailing average, or if key selectors come back empty (names the broken selector). Bad data never overwrites the last good snapshot. |
| Be a good citizen | robots.txt checked at runtime, honest User-Agent, 2 requests at a time, polite delays, retries with backoff. |

## Architecture

```mermaid
flowchart TD
    subgraph T["1 · Trigger"]
        direction LR
        cron["Daily cron"] --> cli["CLI run"]
    end

    subgraph P["2 · Pipeline"]
        direction LR
        robots["robots.txt check"] --> crawl["Polite crawl"] --> parse["Parse HTML"]
        parse --> clean["Clean + dedupe"] --> flags["Anomaly flags"] --> gate{"Quality gate"}
    end

    subgraph O["3 · Outputs"]
        direction LR
        data["PASS: data/ files"] --> dash["Dashboard / Sheets"]
        reports["Always: reports/"]
        fail["FAIL: red job"]
    end

    T --> P --> O
```

**1 · Trigger.** GitHub Actions runs `daily.yml` at 06:17 UTC (or on demand via *Run workflow*), which calls `python -m scraper run --out data --reports reports`.

**2 · Pipeline** (`scraper/`):

- **robots.txt check:** loaded once per run with `urllib.robotparser`; disallowed URLs are skipped and logged.
- **Polite crawl:** async `httpx`, honest User-Agent, 2 requests at a time, 1–1.5 s pauses, retries with exponential backoff, optional proxy.
- **Parse HTML:** `selectolax` with every selector from `selectors.yaml`.
- **Clean + dedupe:** decimal price + ISO currency, stock enum, trimmed text, one row per product id; unidentifiable rows dropped *with a reason*.
- **Anomaly flags:** price ≤ 0, >50% price jump vs the last good run, missing price/currency.
- **Quality gate:** row count vs the trailing average, plus selector health (key fields empty for most rows = layout changed).

**3 · Outputs:**

- **PASS:** `data/latest.csv`, `data/history.parquet` and `data/changes_latest.csv` are updated and committed, ready for the dashboard (sample 3), Google Sheets or an API.
- **Always:** a row is appended to `reports/run_log.csv` (even on a crash), and `reports/run_<date>.json/.md` and `reports/latest.json` are committed and shown on the Actions job summary page, whether the run passed or failed.
- **FAIL:** the job goes red, and the report and log are uploaded as an artifact. `data/` is left exactly as it was after the last good run, and the failed run is not added to history.

**Why no Playwright?** The target pages are plain server-rendered HTML; every field is in the first response. A real browser would be ~10× slower and heavier for zero gain. `httpx` + `selectolax` is enough. For a JavaScript-heavy client site, Playwright would replace only the fetch step.

## Run it on Windows (PowerShell)

Requires Python 3.11+ ([python.org](https://www.python.org/downloads/), tick "Add python.exe to PATH").

```powershell
git clone https://github.com/YashL-495107/e-commerce-scraper.git
cd e-commerce-scraper
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

If activation says scripts are disabled, run this once, then activate again:

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

Install, configure, test, run:

```powershell
pip install -e ".[dev]"
Copy-Item .env.example .env        # then put your email/website in SCRAPER_CONTACT
pytest -q                           # 141 tests, no network needed
python -m scraper run --pages 1 --dry-run   # fetch + parse, write nothing, print summary
python -m scraper run --pages 5             # writes to out\data and out\reports
python -m scraper demo-replay --source out\data\latest.csv --out out\simulated   # SIMULATED demo
```

On macOS/Linux use `python3 -m venv .venv` and `source .venv/bin/activate`; everything else is the same.

| Command | What it does |
|---|---|
| `python -m scraper run` | Full run with `config.yaml` defaults (15 pages ≈ 300 products, ~4 min). |
| `--pages N` | Listing pages to crawl (20 products each). |
| `--out DIR` / `--reports DIR` | Output folders. Default `out/data` and `out/reports` (gitignored). GitHub Actions passes `--out data --reports reports`. |
| `--dry-run` | Fetch and parse, write nothing, print the summary. |
| `demo-replay --days 5 --seed 42 [--fail-day 3]` | **SIMULATED** changes on a copy of real data, with one simulated FAIL day (`--fail-day 0` for none; see below). |
| `export-sheets --data DIR --reports DIR` | Push the outputs to a Google Sheet (optional, see below). |

**Exit codes:** `0` OK · `1` crash · `2` quality gate failed (too few rows) · `3` selector health failed (site layout probably changed) · `4` Google Sheets export failed.

> Only GitHub Actions writes `data/` and `reports/`. Local runs write to `out/`. Note that a local run with fewer pages than usual against the real history will (correctly) fail the row-count gate.

## Configuration

| File | Holds |
|---|---|
| `config.yaml` | Pages, concurrency (2), delays, timeouts, retries, low-stock threshold (5), anomaly threshold (50%), quality-gate settings, output folders. |
| `selectors.yaml` | **Every** CSS selector. A site redesign means editing this one file. |
| `.env` (from `.env.example`) | `SCRAPER_CONTACT` (shown in the User-Agent), optional `SCRAPER_PROXY_URL` (off by default), `LOG_LEVEL`, and the optional Google Sheets settings (below). Never committed. |

In GitHub Actions, `SCRAPER_CONTACT` comes from a repository variable (falls back to this repo's URL); `SCRAPER_PROXY_URL`, `GOOGLE_SERVICE_ACCOUNT_JSON` and `GOOGLE_SHEET_ID` come from repository secrets.

## Google Sheets delivery (optional)

`python -m scraper export-sheets` pushes the outputs to a Google Sheet. In GitHub Actions it runs after every daily run, but only if the two secrets below exist; otherwise the step is skipped with a notice.

| Tab | Contents |
|---|---|
| `latest` | `data/latest.csv` (same columns) |
| `changes_latest` | `data/changes_latest.csv` |
| `run_log` | one row per run date, PASS **and** FAIL, with the same columns as [`reports/run_log.csv`](#reportsrun_logcsv-columns) (a same-day rerun replaces that date's row; the CSV keeps every run) |

On a failed run, `run_log` records the FAIL while `latest` keeps showing the last good data.

**Design choices:**
- Credentials come only from environment variables or GitHub secrets, never from the repo.
- The service account gets the Sheets-only scope (no Drive access), so it can only touch sheets you explicitly share with it.
- Values are written RAW, so a scraped title like `=HYPERLINK(…)` stays text and never runs as a formula.
- Each tab is written first and shrunk afterwards, so it is never left empty mid-update.
- Every tab gets a bold, frozen header row and auto-fitted column widths, sent as **one** API call per export. Formatting is cosmetic: if it fails, the export logs a warning and still succeeds. A header-only tab (e.g. no changes today) keeps one blank row under the header, because Google won't freeze a sheet's only row.

### Setup (about 10 minutes, free)

**1. Create a Google Cloud project.**
- Open [console.cloud.google.com](https://console.cloud.google.com) and sign in with your Google account.
- In the project picker at the top, choose **New project**, name it (e.g. `scraper-sheets`) and create it.
- Make sure the new project is selected.

**2. Enable the Google Sheets API.**
- Go to **APIs & Services → Library**, search for **Google Sheets API**, and click **Enable**.

**3. Create the service account** (a robot Google account for the scraper).
- Go to **IAM & Admin → Service Accounts → Create service account**.
- Name it, e.g. `sheets-writer`, and click **Create and continue**.
- Skip the optional "grant access" steps (it needs no project roles) and click **Done**.

**4. Create a JSON key.**
- Click the new service account, open the **Keys** tab, then **Add key → Create new key → JSON → Create**.
- A `.json` file downloads. **Treat it like a password.**
- If key creation is blocked ("Service account key creation is disabled"), your Google organisation forbids keys. A personal Gmail account normally doesn't.

**5. Create the sheet and share it with the robot.**
- Create a blank sheet at [sheets.new](https://sheets.new).
- Copy its ID: the long part of the URL between `/d/` and `/edit`.
- Click **Share** and paste the service account's email. It's the `client_email` in the key file, something like `sheets-writer@scraper-sheets.iam.gserviceaccount.com`.
- Give it **Editor**, untick "Notify people", and click **Share**.

**6. Test locally (PowerShell, from the repo folder).** This uses the real data the bot already committed, so no scrape is needed:

```powershell
git pull
pip install -e ".[sheets]"
New-Item -ItemType Directory -Force secrets | Out-Null
Move-Item "$HOME\Downloads\scraper-sheets-*.json" secrets\service_account.json
notepad .env     # set GOOGLE_SHEET_ID=<your sheet ID>
                 # and GOOGLE_SERVICE_ACCOUNT_FILE=secrets/service_account.json
python -m scraper export-sheets --data data --reports reports
```

The sheet should now have `latest`, `changes_latest` and `run_log` tabs. `secrets/` is gitignored, so the key can't be committed by accident.

**7. Add the GitHub secrets.**
- In the repo, go to **Settings → Secrets and variables → Actions → New repository secret**.
- `GOOGLE_SERVICE_ACCOUNT_JSON`: paste the **whole** key file. To copy it in PowerShell:
  `Get-Content secrets\service_account.json -Raw | Set-Clipboard`
- `GOOGLE_SHEET_ID`: the sheet ID from step 5.

**8. Check it.**
- Go to **Actions → Daily scrape → Run workflow**.
- The **Export to Google Sheets (optional)** step should be green, and the `run_log` tab gets a new row.

**If the key ever leaks:** go to Google Cloud → the service account → **Keys**, delete it, and create a new one (step 4). The old key stops working immediately.

## More delivery options (available on request)

- **SQLite:** a single-file database for local analysis.
- **Supabase / PostgreSQL:** a hosted database with an instant REST API.
- **A small JSON API** in front of either.

The pipeline already produces typed, validated tables, so each of these is a thin export step like the Sheets one.

## Quality gates

Run on every scrape; results are in the report and the Actions job summary.

- **Row count.**
  - First ever run: at least `min_rows_first_run` (50).
  - Fewer than 7 previous runs: compared with the average of however many exist.
  - Otherwise: compared with the trailing 7-run average.
  - Fails if rows drop more than 30%.
- **Selector health.** If a key field (`product_id`, `title`, `price`, `stock`) is empty for more than 50% of rows, the run fails with a message like:
  `price (detail.price = 'div.product_main p.price_color') empty in 100% of 300 rows`.
- **On failure:** the report is still committed, the report and log are uploaded as an Actions artifact, the job goes red, and `data/latest.csv`, `history.parquet` and `changes_latest.csv` stay exactly as they were after the last good run. A failed run is never appended to history.

## Output contract

A separate dashboard reads these files, so their paths and columns are kept stable.

| File | What it holds |
|---|---|
| `data/latest.csv` | the newest clean snapshot (one row per product) |
| `data/history.parquet` | all successful runs appended, with a `run_date` column |
| `data/changes_latest.csv` | price changes and stock events from the latest run |
| `reports/latest.json` | the quality report for the latest run (also `latest.md`, and `run_<YYYY-MM-DD>.json/.md` per run) |
| `reports/run_log.csv` | one row per run (PASS, FAIL **or crash**), append-only |

**`run_date` is the UTC date of the run** (not your local date), and `scraped_at` is a UTC timestamp. A run at 02:00 in India (UTC+5:30) is still dated the previous day. In `history.parquet`, `run_date` is stored as a midnight timestamp so it plots directly; in CSV files it is `YYYY-MM-DD`.

### `data/latest.csv` and `data/history.parquet` columns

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
| `stock_status` | text | `IN_STOCK`, `LOW_STOCK` (≤ 5 left), `OUT_OF_STOCK` or `UNKNOWN` |
| `stock_qty` | integer / empty | from "In stock (22 available)" |
| `rating` | integer / empty | 0–5 stars |
| `review_count` | integer / empty | |
| `scraped_at` | UTC timestamp | |
| `run_date` | date | UTC date of the run |
| `is_simulated` | bool | `False` for real data; `True` only in the clearly labelled demo-replay files |
| `anomaly_flags` | text | `;`-separated: `price_non_positive`, `price_jump`, `missing_required:price`, `missing_required:currency`; empty = none |

Empty cells mean the site didn't show the value: nothing is guessed.

### `data/changes_latest.csv` columns

| Column | Notes |
|---|---|
| `run_date`, `prev_run_date` | this run and the last successful run it was compared with (UTC dates) |
| `product_id`, `title` | |
| `change_type` | `PRICE_CHANGE`, `OUT_OF_STOCK`, `BACK_IN_STOCK`, `NEW` or `REMOVED` |
| `old_price`, `new_price`, `pct_change` | `pct_change` only for `PRICE_CHANGE` (e.g. `-17.82`) |
| `old_stock`, `new_stock` | stock status before / after |
| `is_simulated` | `False` for real data |

One row per event: a product that got cheaper *and* came back in stock appears twice. On the first run (nothing to compare with) the file has only the header.

### `reports/run_log.csv` columns

One row is appended at the end of **every** run, including runs that fail a check or crash halfway (the append runs in a `finally` block, and the workflow commits `reports/` with `if: always()`). Past rows are never rewritten. A same-day rerun adds a new row. Dry runs add nothing. The Google Sheet `run_log` tab uses exactly these columns.

| Column | Notes |
|---|---|
| `run_date` | UTC date of the run |
| `status` | `PASS` or `FAIL` (a crash is a `FAIL` whose `error_message` starts with `crash:`) |
| `rows_scraped`, `rows_clean`, `rows_dropped`, `duplicates_removed`, `anomalies_found` | as in the quality report |
| `PRICE_CHANGE`, `OUT_OF_STOCK`, `BACK_IN_STOCK`, `NEW`, `REMOVED` | change counts vs the last good run. On a `FAIL` row they describe the **rejected** data (e.g. a 20-row run shows `REMOVED=280`), which helps explain the failure; `data/` was not changed. |
| `failed_checks` | e.g. `row_count, selector_health`; empty on PASS |
| `duration_seconds` | |
| `exported_at_utc` | when the row was pushed to Google Sheets; **always empty in the CSV** (the export runs after the row is written), filled in the Sheet |
| `started_at`, `finished_at` | UTC ISO timestamps, e.g. `2026-12-05T06:17:00Z` |
| `error_message` | empty on PASS; the failed checks' messages, or `crash: <Error>: <message>` |

When the file doesn't exist yet, it is first **seeded from the per-run reports already in `reports/`** (`run_<date>.json`, never simulated ones), so it starts with the real past runs (2026-12-04 and 2026-12-05) instead of empty. A run that crashes before the pipeline starts (e.g. an unreadable `config.yaml`) or a hard kill of the runner can't write a row; the red job still shows it.

### `reports/latest.json` key fields

`run_date`, `status` (`PASS`/`FAIL`), `simulated`, `rows_scraped`, `rows_clean`, `rows_dropped`, `dropped_by_reason`, `duplicates_removed`, `null_rate` (per field, 0–1), `anomalies_found`, `anomalies_by_flag`, `anomalies` (list), `changes_by_type`, `prev_run_date`, `checks` (name / passed / message / details), `fetch_errors`, `urls_skipped_by_robots`, `duration_seconds`.

**Encoding:** CSV and Markdown files are UTF-8 **with a BOM** so Excel and Windows PowerShell 5.1 display characters like `’ — £` correctly. pandas, Python's `csv` module and Streamlit read them without any extra options. JSON is plain UTF-8.

## Sample output

**Real data** (`data/latest.csv`, first scheduled run on 2026-12-04, selected columns):

| product_id | title | category | price | currency | stock_status | stock_qty | rating |
|:--|:--|:--|--:|:--|:--|--:|--:|
| a897fe39b1053632 | A Light in the Attic | Poetry | 51.77 | GBP | IN_STOCK | 22 | 3 |
| 90fa61229261140a | Tipping the Velvet | Historical Fiction | 53.74 | GBP | IN_STOCK | 20 | 1 |
| 6957f44c3847a760 | Soumission | Fiction | 50.10 | GBP | IN_STOCK | 20 | 1 |
| e00eb4fd7b871a48 | Sharp Objects | Mystery | 47.82 | GBP | IN_STOCK | 20 | 4 |
| 4165285e1663650f | Sapiens: A Brief History of Humankind | History | 54.23 | GBP | IN_STOCK | 20 | 5 |

Real quality report: 300 rows scraped, 300 clean, 0 dropped, 0 duplicates, 0 anomalies, both checks PASS, 220 s scrape. See [`sample_output/quality_report_sample.md`](sample_output/quality_report_sample.md).

**⚠️ SIMULATED changes** (demo replay, `sample_output/simulated/changes_latest_SIMULATED.csv`):

| run_date | title | change_type | old_price | new_price | pct_change | old_stock | new_stock | is_simulated |
|:--|:--|:--|--:|--:|--:|:--|:--|:--|
| 2026-12-06 | Poems That Make Grown Women Cry | PRICE_CHANGE | 14.19 | 23.68 | 66.88 ⚠️ `price_jump` | IN_STOCK | IN_STOCK | True |
| 2026-12-06 | The Four Agreements | PRICE_CHANGE | 17.66 | 14.50 | -17.89 | IN_STOCK | IN_STOCK | True |
| 2026-12-06 | Luckiest Girl Alive | PRICE_CHANGE | 49.83 | 41.08 | -17.56 | IN_STOCK | IN_STOCK | True |
| 2026-12-06 | Twenty Yawns | OUT_OF_STOCK | 22.08 | 22.08 | | IN_STOCK | OUT_OF_STOCK | True |
| 2026-12-06 | Worlds Elsewhere: Journeys Around Shakespeare’s Globe | BACK_IN_STOCK | 40.30 | 40.30 | | OUT_OF_STOCK | IN_STOCK | True |

**⚠️ SIMULATED run log** (`sample_output/simulated/reports/run_log_SIMULATED.csv`, selected columns). Day 4 is a simulated **site redesign**, so you can see what a red run looks like:

| run_date | status | rows_clean | failed_checks | error_message |
|:--|:--|--:|:--|:--|
| 2026-12-03 | PASS | 299 | | |
| 2026-12-04 | **FAIL** | 299 | `selector_health` | [SIMULATED] selector_health: site layout probably changed — broken selectors: price (detail.price = 'div.product_main p.price_color') empty in 80% of 299 rows |
| 2026-12-05 | PASS | 300 | | |

### Why simulated data, and how it's kept separate

books.toscrape.com is a practice sandbox: its prices and stock **never change**, so real runs always report 0 changes. To show what change tracking looks like on a live catalogue, `python -m scraper demo-replay` copies a real snapshot and applies **seeded random** price and stock changes over 5 simulated days (109 change events: 71 price changes, 23 sell-outs, 13 restocks, 1 removal, 1 relisting).

Each simulated day goes through the **same** anomaly, change-detection, `selector_health` and `row_count` code as real runs. One day (`--fail-day`, default 3) simulates a site redesign: the price is missing on 80% of pages, so `selector_health` fails with the real message. The **real failure rules** then apply:
- that day's data is not added to the simulated history, latest snapshot or changes;
- its report and run-log row say `FAIL`;
- the next day is compared with the last good day (here 2026-12-05 vs 2026-12-03).

Simulated data is labelled everywhere: `is_simulated = True` on every row, `SIMULATED` in every file name, a banner and `"simulated": true` in every report, and a `[SIMULATED]` prefix on the run log's error message. The run log keeps the real 18-column schema; a simulated PASS row has an empty error message, as a real one does, and is labelled by its file name. The command refuses to write into `data/` or `reports/`. Change detection itself is also proven without simulation, by tests over two hand-made snapshots (`tests/fixtures/snapshot_day1.csv` / `snapshot_day2.csv`) that cover every change type.

## Tests

```powershell
pytest -q        # 141 tests
ruff check .     # lint
```

- Parsers run against real saved pages in `tests/fixtures/`, plus hand-edited "out of stock" and "site redesigned" copies.
- Cleaning and validation: prices, currencies, stock text, dedupe, dropped-row reasons, null rates and anomaly flags.
- Change detection: two-snapshot fixtures, history idempotency and Parquet round trips.
- The quality gate: first run, short history, the trailing 7-run window, and zero rows.
- Selector health: names the broken selectors.
- Crawler: pagination, retries, no retry on 404, robots.txt skipping and the concurrency limit, all through `httpx.MockTransport`. **No test touches the live site.**
- Failure path: a failed run leaves `data/` byte-for-byte unchanged and still writes the report.
- Run log: PASS, gate-FAIL and mid-run crash each append exactly one row; past bytes untouched, BOM written once; seeded from real reports (never simulated); dry runs write nothing.
- Encoding: a BOM on CSV and Markdown, none on JSON.
- Demo replay: labelling, dates, determinism, the refusal to write into real folders, the same checks as real reports, and a FAIL day that follows the real failure rules (not appended, FAIL in report and run log, next day compares with the last good day).
- Google Sheets export, through a fake client so no network or keys are needed: tabs, number and empty-cell handling, formula-like text kept as text, write-then-shrink, `run_log` upsert, and clear errors for missing or bad credentials.

CI runs the suite on Python 3.11 and 3.13 on every push.

## Problems I caught

- **`£` turning into `Â£`.** The site doesn't declare a character set in its HTTP headers, so a client can guess wrong and decode `£` as `Â£`. The HTTP client is pinned to UTF-8, and the cleaning step strips a stray `Â` as a safety net (covered by a test).
- **Garbled text in Excel and PowerShell on Windows.** Excel and Windows PowerShell 5.1 read UTF-8 files without a BOM as ANSI, so a report title showed `â€”` and `âœ…`, and Excel would show "Shakespeare’s" as "Shakespeareâ€™s". Found while testing on Windows; fixed by writing CSV and Markdown as `utf-8-sig` (UTF-8 with BOM), with a test that checks the BOM is there and that JSON has none.
- **Odd category labels.** 47 of the 300 books (about 1 in 6) sit in the site's catch-all `Default` category, and 12 in `Add a comment`. They are real labels from the site, so they are kept and documented instead of being silently "fixed".
- **Mixed-type columns.** An early version produced a `pct_change` column mixing numbers and `None`, which breaks sorting in pandas and dashboards. It is now always numeric, and a test enforces that.

## What this costs a client / how I'd adapt it to your site

**Running cost: about $0/month.**
- A public repository gets unlimited GitHub Actions minutes.
- A private repository uses about 4 minutes a day (≈ 125 min/month), well inside the 2,000 free minutes on GitHub Free.
- There is no server, database or proxy to pay for unless your site needs one.

**Adapting it to your site:**

1. **Check the site** (robots.txt, terms, public pages only) and agree on the fields you need.
2. **Write new selectors** in `selectors.yaml`, and adjust the parser if the page structure is very different. Save a few of your pages as test fixtures.
3. **Tune the config:** pages or URLs, currency, the low-stock threshold, the anomaly thresholds and the schedule.
4. **Choose a delivery format:** CSV in the repo (as here), Google Sheets (built in, see above), or on request a database (SQLite or Postgres/Supabase) or a small API.
5. **Maintenance:** when the site changes, the selector health check turns the job red and names the selector, so a fix is usually a one-line change in `selectors.yaml`.

A static site like this one takes 1–3 days, including tests and docs. JavaScript-heavy sites (Playwright), logins or anti-bot protection take longer and are quoted separately.

## Legal & ethics note

- **Target:** [books.toscrape.com](https://books.toscrape.com) is a public sandbox catalogue built specifically for people to practise web scraping. It publishes no `robots.txt` (the URL returns 404), so no paths are disallowed. The scraper still checks robots.txt on every run and skips any disallowed URL.
- **Data used:** only public product information (title, price, stock, rating, category and URL). No login, no accounts and no personal data.
- **Politeness:**
  - an honest User-Agent naming the project and a contact;
  - at most 2 requests at a time, with a 1–1.5 s pause after each;
  - retries with exponential backoff, which also respect `Retry-After`;
  - about 300 products a day.
- **Fuel prices (Source A):** official open data under the Licence Ouverte / Open Licence v2.0 (Etalab), which allows reuse, including commercial reuse, with attribution. The source and the file's last-update date are credited in this README, in every fuel report and in the Sheet's `fuel_source` tab. The project downloads one official file a day and never scrapes the government website. Station addresses are business locations, not personal data, and the open data contains no names or brands.
- **Simulated data:** the demo-replay output is fake by design. It is labelled `SIMULATED` / `is_simulated = true` wherever it appears and is never mixed into the real `data/` folder.
- **For client work:** I only scrape public pages, I respect robots.txt and rate limits, and I don't collect personal data. Whether a site's terms allow scraping is checked before any work starts.

## Project structure

```
scraper/            pipeline code (config, http, robots, crawler, parsers, cleaning,
                    validation, quality_gate, selector_health, history, report, storage,
                    pipeline, demo_replay, sheets, __main__ = CLI)
scraper/fuel/       Source A: fetch, parser, cleaning, checks, storage, report, pipeline,
                    sheets, cli + departments.csv (INSEE department/region names)
tests/              128 pytest tests + fixtures/ (saved HTML, hand-made snapshots,
                    fuel/ = excerpts of the real official daily files)
data/  reports/     real output, written only by GitHub Actions (fuel: data/fuel, reports/fuel)
sample_output/      real sample + simulated/ demo replay
marketing/          portfolio and gig copy
.github/workflows/  ci.yml (tests), daily.yml (scheduled books + fuel jobs),
                    reachability.yml (manual check that Actions can reach the fuel source)
config.yaml  selectors.yaml  .env.example  pyproject.toml
```

**Repo growth:** `history.parquet` is rewritten daily (~45 KB now), so the repo grows by roughly 10–20 MB a year. That's fine for a demo. For a long-running client job I'd move history to a database or object storage.

## Hire me for this

I build and maintain Python data pipelines: web scraping, cleaning and structured delivery (CSV, Google Sheets or an API), with tests, quality reports and scheduling like the above.

**→ GitHub: [github.com/YashL-495107](https://github.com/YashL-495107)** · Upwork / Fiverr: profiles coming soon <!-- TODO: Upwork/Fiverr link -->
