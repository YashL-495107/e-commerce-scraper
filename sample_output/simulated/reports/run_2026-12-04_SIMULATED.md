> **SIMULATED DATA** — demo replay, not real site data.

# Quality report — 2026-12-04 (UTC) — ❌ FAIL

| Metric | Value |
|---|---|
| Rows scraped | 299 |
| Rows clean | 299 |
| Rows dropped | 0 |
| Duplicates removed | 0 |
| Anomalies found | 240 |
| Fetch errors | 0 |
| URLs skipped by robots.txt | 0 |
| Duration | 0.0s |

## Changes since previous run

Compared with 2026-12-03:

- `OUT_OF_STOCK`: 5
- `PRICE_CHANGE`: 3
- `BACK_IN_STOCK`: 3

## Checks

| Check | Result | Message |
|---|---|---|
| selector_health | ❌ | site layout probably changed — broken selectors: price (detail.price = 'div.product_main p.price_color') empty in 80% of 299 rows |
| row_count | ✅ | 299 rows vs trailing average 299.7 over 3 run(s) (minimum allowed 209.8, max drop 30%) |

## Anomalies by flag

- `missing_required:price`: 239
- `price_jump`: 1

## Null rate per field (fields not listed are 100% filled)

| Field | Null rate |
|---|---|
| brand | 100% |
| price | 80% |
| original_price | 100% |
| discount_pct | 100% |
