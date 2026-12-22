# 60-second demo video script

Live demo: Google Sheet updated daily → https://docs.google.com/spreadsheets/d/1GIk-iekEgdy5frjOGp4Mttmn1HGuIxXYijGKl3SCqFw/edit?gid=1372341159#gid=1372341159

Record at 1080p. Use a large terminal font (18pt or more) and close all other tabs.

| Time | On screen | Voice-over |
|---|---|---|
| 0:00–0:06 | The README top: title, green **Daily scrape** and **CI** badges | "This is a daily price and stock tracker. It runs by itself every morning, and it tells you when something's wrong." |
| 0:06–0:14 | GitHub **Actions → Daily scrape**, a list of green runs; click the latest one | "GitHub Actions runs it every day at no cost. Each run scrapes about 300 products in roughly four minutes." |
| 0:14–0:22 | That run's **summary page**: the quality report table and ✅ PASS checks | "Every run writes a quality report: rows scraped, rows dropped and why, null rates, anomalies, and two checks: row count and selector health." |
| 0:22–0:30 | Open the **live Google Sheet**: scroll the `latest` tab (bold, frozen header), then click `run_log` | "The clean data lands in this Google Sheet every morning: prices as numbers with a currency code, stock as a status, empty cells where the site shows nothing. The run log has one row per day, pass or fail." |
| 0:30–0:36 | Open `sample_output/simulated/changes_latest_SIMULATED.csv` and zoom in on the **is_simulated = True** column and the +66.9% row | "This is the change report. These rows are simulated, and labelled that way, because the practice site never changes. It lists price changes, sell-outs and restocks, and flags the 67 percent jump as an anomaly." |
| 0:36–0:40 | Open `sample_output/simulated/reports/run_log_SIMULATED.csv` and highlight the **FAIL** row for 2026-12-04 | "And this is a simulated red day: the site 'changed', 80 percent of prices came back empty, and the run failed instead of saving bad data." |
| 0:40–0:50 | VS Code: run `pytest -q` (137 passed). Then show the `test_redesign_names_the_broken_selectors` test | "If the site changes its layout, the run fails and names the exact broken selector, and yesterday's good data stays untouched. 137 tests cover this, without touching the live site." |
| 0:50–0:56 | PowerShell: `python -m scraper run --pages 1 --dry-run` → the summary prints | "It also runs locally on Windows with one command." |
| 0:56–1:00 | README "Hire me for this" section | "Need this for your competitors' sites? Link below." |

**Tips**
- Record the Actions screens first. The local dry run takes about 20 seconds, so trim the wait in editing.
- Keep the word **SIMULATED** visible whenever simulated data is on screen.
