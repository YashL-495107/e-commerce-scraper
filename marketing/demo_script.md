# 60-second demo video script

- Live dashboard → https://ecommerce-price-dashboard.streamlit.app/
- Live demo: Google Sheet updated daily → https://docs.google.com/spreadsheets/d/1GIk-iekEgdy5frjOGp4Mttmn1HGuIxXYijGKl3SCqFw/edit?gid=1372341159#gid=1372341159

Record at 1080p. Use a large terminal font (18pt or more) and close all other tabs.

| Time | On screen | Voice-over |
|---|---|---|
| 0:00–0:08 | The **live dashboard** | "This live dashboard reads data from a pipeline I built. Every day the pipeline pulls real fuel prices for France from the government's official open data." |
| 0:08–0:16 | GitHub **Actions → Daily scrape**, the latest run: the **books** and **fuel** jobs both green | "GitHub Actions runs it every morning at no cost. Each run validates about 36,000 station and fuel prices across all of France." |
| 0:16–0:26 | That run's **summary page** for the fuel job: the checks table, all ✅ | "Nothing is saved until the checks pass: the file was really published and is fresh, prices are plausible, fields are filled, and the row count looks normal." |
| 0:26–0:36 | The Google Sheet **`fuel_changes`** tab: scroll the price-change rows | "These are real price changes. On the 5th of December there were 919 in the five departments I store, and over the first 30 days, 25,055." |
| 0:36–0:44 | `reports/fuel/run_log.csv` in Excel: the first 30 rows, all **PASS**; then a **SKIPPED** row | "Every run gets one line in this log. The first 30 days all passed. When a day's file looks missing or stale, the day is skipped and retried the next morning instead of being saved." |
| 0:44–0:52 | VS Code: run `pytest -q` (**141 passed**) | "141 tests cover this, and none of them touch the network." |
| 0:52–0:56 | README section on the books sandbox, with the **SIMULATED** label visible | "The repo also keeps my original sandbox demo. That site never changes, so its change report is clearly labelled as simulated." |
| 0:56–1:00 | README "Hire me for this" section | "Need prices tracked from your sources? Link below." |

**Tips**
- Record the Actions screens first.
- Before recording, open the dashboard and check which data it shows. If it doesn't show the fuel data yet, use the Google Sheet's `fuel_latest` tab for the first scene instead.
- Pick a SKIPPED row that really exists in `reports/fuel/run_log.csv` on the day you record (2026-12-20 is one, but it was a false alarm: a quiet Sunday counted in UTC instead of Paris time, since fixed. Don't call that file stale). If there isn't one, cut that half of the scene.
- Say the dates as they are: the 919 and 25,055 figures are from 2026-12-05 and the first 30 days (2026-11-06 → 2026-12-05). Don't present them as today's numbers.
- Keep the word **SIMULATED** visible whenever simulated data is on screen.
