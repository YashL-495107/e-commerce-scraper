# Fiverr gig

## Title
I will build a reliable Python data pipeline that tracks prices daily, with quality checks

## Short description
I build Python data pipelines that keep working. You get clean, structured data (CSV, Excel, Google Sheets or an API) with typed prices, stock status and a quality report for every run, so you can trust the numbers. Need it daily? I schedule it on GitHub Actions (free to run), track price and stock changes, and make it fail loudly, saying exactly what broke, instead of saving bad data.

**Live example:** a pipeline that validates about 36,000 real fuel prices across France every day (official open data). On 2026-12-05 it recorded 919 real price changes in the 5 departments it stores, and 25,055 over its first 30 days, all 30 of which passed every quality check. The results update a Google Sheet and a live dashboard every day.

- Live dashboard → https://ecommerce-price-dashboard.streamlit.app/
- Live demo: Google Sheet updated daily → https://docs.google.com/spreadsheets/d/1GIk-iekEgdy5frjOGp4Mttmn1HGuIxXYijGKl3SCqFw/edit?gid=1372341159#gid=1372341159
- Code, with 137 automated tests → https://github.com/YashL-495107/e-commerce-scraper

Public data only. I check robots.txt, the licence and the site's terms before starting, and I collect data politely.

## Packages

> Prices below are **suggestions** based on typical ranges for this kind of gig. The final prices are yours to set.

| | **Basic** — One-time extract | **Standard** — Clean + validated | **Premium** — Daily tracker |
|---|---|---|---|
| What you get | One-time extract from one public site or open-data feed, up to ~500 items, delivered as CSV/Excel | Up to ~2,000 items, cleaned and deduplicated (prices → numbers + currency, stock → status), plus a quality report (rows, dropped rows with reasons, null rates, anomalies) | Everything in Standard, plus a scheduled daily run (GitHub Actions), a history file, a price and stock change report, quality checks that fail loudly, and delivery to Google Sheets or CSV |
| Source code | — | ✅ Python script | ✅ Full repo with tests and README |
| Revisions | 1 | 2 | 3 |
| Delivery | 2 days | 4 days | 7 days |
| Suggested price | $30–60 | $80–150 | $200–400 (+ optional monthly maintenance $20–50) |

## FAQ

**1. Which data sources can you work with?**
Public web pages that don't need a login, and open-data files or APIs, where robots.txt, the licence and the terms of service allow it. I check them before I accept the order, and I don't collect personal data. Sites that need JavaScript rendering (Playwright) or have heavy anti-bot protection may need a custom quote.

**2. What happens when the source changes or is late?**
Every run checks the data before saving it. If key fields suddenly come back empty, prices look implausible, or the row count drops sharply, the run fails, says why, and keeps your last good data untouched. If a source publishes late or republishes stale data, the run is marked as skipped and retried the next day. Premium includes 30 days of fixes, and monthly maintenance is optional after that.

**3. How do I receive the data?**
As CSV or Excel files, a Google Sheet that updates automatically, a dashboard, or a JSON file or simple API for your developers. Every delivery includes a short quality report, so you can see how complete the data is.

## Profiles

- GitHub: https://github.com/YashL-495107
- Upwork / Fiverr: not created yet <!-- TODO: Upwork/Fiverr link -->
