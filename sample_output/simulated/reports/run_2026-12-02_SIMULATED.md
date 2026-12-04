> **SIMULATED DATA** — demo replay, not real site data.

# Quality report — 2026-12-02 (UTC) — ✅ PASS

| Metric | Value |
|---|---|
| Rows scraped | 299 |
| Rows clean | 299 |
| Rows dropped | 0 |
| Duplicates removed | 0 |
| Anomalies found | 1 |
| Fetch errors | 0 |
| URLs skipped by robots.txt | 0 |
| Duration | 0.0s |

## Changes since previous run

Compared with 2026-12-01:

- `PRICE_CHANGE`: 14
- `OUT_OF_STOCK`: 5
- `BACK_IN_STOCK`: 3

## Checks

| Check | Result | Message |
|---|---|---|
| row_count | ✅ | 299 rows vs trailing average 299.7 over 3 run(s) (minimum allowed 209.8, max drop 30%) |

## Anomalies by flag

- `price_jump`: 1

## Null rate per field (fields not listed are 100% filled)

| Field | Null rate |
|---|---|
| brand | 100% |
| original_price | 100% |
| discount_pct | 100% |
