# Upwork portfolio item

## Title
Daily Competitor Price & Stock Tracker — Python Scraper with Data Quality Checks

## Description (2–3 lines)
A Python pipeline that scrapes ~300 products every day, cleans them into typed columns (decimal price + ISO currency, stock status enum) and tracks price changes and stock events between runs. Every run produces a quality report, and the job fails loudly (with the broken selector named) if rows drop >30% or the site's layout changes — so bad data never reaches your sheet. Runs free on GitHub Actions; 137 automated tests.

## Skill tags
Python · Web Scraping · Data Extraction · Data Cleaning · Data Validation · ETL Pipeline · pandas · httpx · Pydantic · GitHub Actions · Automation · Google Sheets API · CSV · Parquet · Price Monitoring · Competitor Analysis

## Links
Live demo: Google Sheet updated daily → https://docs.google.com/spreadsheets/d/1GIk-iekEgdy5frjOGp4Mttmn1HGuIxXYijGKl3SCqFw/edit?gid=1372341159#gid=1372341159
Repo: https://github.com/YashL-495107/e-commerce-scraper

## Suggested images (in order)
1. The live Google Sheet (`latest` tab, then `run_log`)
2. `docs/actions_summary.png` — the Actions run summary (quality report + PASS)
3. Screenshot of `data/changes_latest.csv` / the SIMULATED changes table open in Excel (label it "simulated demo")
4. The Mermaid architecture diagram from the README

## Profiles

- GitHub: https://github.com/YashL-495107
- Upwork / Fiverr: not created yet <!-- TODO: Upwork/Fiverr link -->
