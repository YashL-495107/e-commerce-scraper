# ⚠️ SIMULATED DATA — demo replay, not real site data

books.toscrape.com is a practice sandbox: its prices and stock **never change**, so real daily
runs always report "0 changes". To show what change tracking looks like for a real catalogue,
this folder was produced by:

```
python -m scraper demo-replay --days 5 --seed 42 --fail-day 3
```

How it was made:

1. Day 0 (2026-12-01) is a **copy of the real 300-row snapshot** from `data/latest.csv`
   (the 2026-12-06 scheduled run), re-dated.
2. Days 1–5 (2026-12-02 → 2026-12-06) apply **seeded random** changes: ~5% of prices move
   5–20% per day, ~2% of products sell out, half of sold-out products restock, one product is
   delisted and relisted, and every other day one price jumps >50% to trigger the anomaly flag.
3. Each simulated day is processed by **the same code as real runs**: anomaly flags, change
   detection, the `selector_health` and `row_count` checks, history, the quality report and
   the run log.
4. **Day 3 (2026-12-04) is a simulated FAIL:** a "site redesign" leaves the price empty on 80% of
   pages, so `selector_health` fails ("price ... empty in 80% of 299 rows"). As with real runs,
   that day is **not** added to history, `latest_SIMULATED.csv` or the changes files; its report
   and run-log row say FAIL; and 2026-12-05 is compared with the last good day, 2026-12-03.

How it is labelled:

- `is_simulated = True` on every row of every CSV/Parquet file;
- `SIMULATED` in every file name;
- `"simulated": true` and a **SIMULATED DATA** banner in every report;
- `[SIMULATED]` at the start of the run log's error message (PASS rows have none, as in real logs);
- the command refuses to write into the real `data/` or `reports/` folders.

| File | Same format as |
|---|---|
| `latest_SIMULATED.csv` | `data/latest.csv` |
| `history_SIMULATED.parquet` | `data/history.parquet` |
| `changes_latest_SIMULATED.csv` | `data/changes_latest.csv` (last simulated day) |
| `changes_all_days_SIMULATED.csv` | all simulated days' changes in one file |
| `reports/` | `reports/` (one report per simulated day, including the FAIL day) |
| `reports/run_log_SIMULATED.csv` | `reports/run_log.csv` (same 18 columns; rebuilt from scratch on each replay) |
