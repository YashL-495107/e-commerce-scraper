# Upwork portfolio item

## Title
Daily Price-Change Tracker on Real Open Data: Python Pipeline with Quality Checks

## Description (2–3 lines)
A Python pipeline that validates about 36,000 real fuel prices across France every day (official open data, Licence Ouverte), tracks price changes and shortages, and delivers clean data to a Google Sheet and a live dashboard. On 2026-12-05 it recorded 919 real price changes in the 5 departments it stores, and 25,055 over its first 30 days, all 30 of which passed every quality check. Runs free on GitHub Actions, fails loudly instead of saving bad data, and has 141 automated tests.

## Skill tags
Python · Data Pipelines · ETL · Open Data · Data Cleaning · Data Validation · Data Quality · Price Monitoring · Web Scraping · pandas · Parquet · Pydantic · httpx · GitHub Actions · Automation · Google Sheets API · Streamlit · CSV

## Links
- Live dashboard: https://ecommerce-price-dashboard.streamlit.app/
- Live demo: Google Sheet updated daily → https://docs.google.com/spreadsheets/d/1GIk-iekEgdy5frjOGp4Mttmn1HGuIxXYijGKl3SCqFw/edit?gid=1372341159#gid=1372341159
- Repo: https://github.com/YashL-495107/e-commerce-scraper

## What the project shows (for the longer description field, if needed)
- **Real, changing data at scale:** about 36,000 station + fuel prices validated per day across all of France, from the French government's official daily file. Detailed rows are kept for 5 departments, plus a per-department summary for the whole country.
- **Real change tracking:** price changes, shortages (out of stock / back in stock), and new or removed station + fuel pairs. In the 5 stored departments: 919 real price changes on 2026-12-05, and 25,055 over the first 30 days (2026-11-06 → 2026-12-05).
- **Checks on every run:** the source was really published, the data is fresh, prices are plausible, required fields are filled, and the row count is in line with recent days. Its first 30 days: 30/30 PASS. A missing or stale daily file is marked SKIPPED and retried the next morning, never saved as bad data.
- **Delivery:** CSV and Parquet files in the repo, Google Sheet tabs refreshed daily, and a live dashboard built on the same files.
- **Also in the repo (secondary):** the original sandbox demo on books.toscrape.com (about 300 products a day), with a clearly labelled *simulated* replay, because that practice site's prices never change.

## Suggested images (in order)
1. The live dashboard
2. The Google Sheet `fuel_changes` tab (real price changes)
3. `docs/actions_summary.png`: the Actions run summary (quality report + PASS)
4. The Mermaid architecture diagram from the README

## Profiles

- GitHub: https://github.com/YashL-495107
- Upwork / Fiverr: not created yet <!-- TODO: Upwork/Fiverr link -->
