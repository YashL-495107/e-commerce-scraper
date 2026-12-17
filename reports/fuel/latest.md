# Fuel quality report — 2026-12-16 (UTC) — ✅ PASS

| Metric | Value |
|---|---|
| Rows scraped | 36245 |
| Rows clean | 36245 |
| Rows dropped | 0 |
| Duplicates removed | 0 |
| Anomalies found | 0 |
| Fetch errors | 0 |
| URLs skipped by robots.txt | 0 |
| Duration | 6.0s |

## Changes since previous run

Compared with 2026-12-15:

- `PRICE_CHANGE`: 1103
- `NEW`: 25
- `BACK_IN_STOCK`: 19
- `OUT_OF_STOCK`: 17
- `REMOVED`: 11

## Checks

| Check | Result | Message |
|---|---|---|
| source_published | ✅ | PrixCarburants_quotidien_20261216.xml downloaded |
| source_fresh | ✅ | 32.2% of prices updated on 2026-12-16 (minimum 5%) |
| price_validity | ✅ | 0 of 33411 prices outside 0.3-5.0 EUR/L (0.00%, max 1%) |
| required_fields | ✅ | 0 of 36245 rows miss postcode/city/price (0.00%, max 5%) |
| row_count | ✅ | 36245 rows vs trailing average 36234.0 over 7 run(s) (minimum allowed 25363.8, max drop 30%) |

## Null rate per field (fields not listed are 100% filled)

| Field | Null rate |
|---|---|
| brand | 100% |
| price | 8% |
| shortage_since | 92% |
| price_updated_at | 8% |
| department_code | 0% |
| department | 0% |
| region_code | 0% |
| region | 0% |

## Fuel specifics

| Metric | Value |
|---|---|
| Rows validated (all of France) | 36245 |
| Rows committed (departments 13, 31, 33, 59, 69) | 4407 |
| Out-of-stock rows (all of France) | 2834 |
| Stale price share (not updated for >7 days, info only) | 18.4% |

Change counts above are for the committed departments (they are the ones with history).

## Source and licence

Source: Ministère de l'Économie (DGCCRF) – Prix des carburants en France, flux quotidien (https://www.prix-carburants.gouv.fr/rubrique/opendata/), licence: Licence Ouverte / Open Licence v2.0 (Etalab). File PrixCarburants_quotidien_20261216.xml, last updated by the publisher: Wed, 16 Dec 2026 23:28:20 GMT.
