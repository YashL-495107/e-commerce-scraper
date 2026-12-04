# ⚠️ SIMULATED DATA — demo replay, not real site data

books.toscrape.com is a practice sandbox: its prices and stock **never change**, so real daily
runs always report "0 changes". To show what change tracking looks like for a real catalogue,
this folder was produced by:

```
python -m scraper demo-replay --days 5 --seed 42
```

How it was made:

1. Day 0 (2026-11-29) is a **copy of the real 300-row snapshot** from `data/latest.csv`, re-dated.
2. Days 1–5 (2026-11-30 → 2026-12-04) apply **seeded random** changes: ~5% of prices move 5–20%
   per day, ~2% of products sell out, half of sold-out products restock, one product is delisted
   and relisted, and every other day one price jumps >50% to trigger the anomaly flag.
3. Each simulated day is processed by **the same code as real runs**: anomaly flags, change
   detection, history, and the quality report.

How it is labelled:

- `is_simulated = True` on every row of every CSV/Parquet file;
- `SIMULATED` in every file name;
- `"simulated": true` and a **SIMULATED DATA** banner in every report;
- the command refuses to write into the real `data/` or `reports/` folders.

| File | Same format as |
|---|---|
| `latest_SIMULATED.csv` | `data/latest.csv` |
| `history_SIMULATED.parquet` | `data/history.parquet` |
| `changes_latest_SIMULATED.csv` | `data/changes_latest.csv` (last simulated day) |
| `changes_all_days_SIMULATED.csv` | all simulated days' changes in one file |
| `reports/` | `reports/` (one report per simulated day) |
