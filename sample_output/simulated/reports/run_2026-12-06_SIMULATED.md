> **SIMULATED DATA** — demo replay, not real site data.

# Quality report — 2026-12-06 (UTC) — ✅ PASS

| Metric | Value |
|---|---|
| Rows scraped | 300 |
| Rows clean | 300 |
| Rows dropped | 0 |
| Duplicates removed | 0 |
| Anomalies found | 1 |
| Fetch errors | 0 |
| URLs skipped by robots.txt | 0 |
| Duration | 0.0s |

## Changes since previous run

Compared with 2026-12-05:

- `PRICE_CHANGE`: 15
- `OUT_OF_STOCK`: 7
- `BACK_IN_STOCK`: 6

## Checks

| Check | Result | Message |
|---|---|---|
| selector_health | ✅ | all key fields filled (checked product_id, title, price, stock on 300 rows) |
| row_count | ✅ | 300 rows vs trailing average 299.8 over 4 run(s) (minimum allowed 209.8, max drop 30%) |

## Anomalies by flag

- `price_jump`: 1

## Null rate per field (fields not listed are 100% filled)

| Field | Null rate |
|---|---|
| brand | 100% |
| original_price | 100% |
| discount_pct | 100% |
