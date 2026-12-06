# Fuel quality report — 2026-12-05 (UTC) — ✅ PASS

| Metric | Value |
|---|---|
| Rows scraped | 36274 |
| Rows clean | 36274 |
| Rows dropped | 0 |
| Duplicates removed | 0 |
| Anomalies found | 1 |
| Fetch errors | 0 |
| URLs skipped by robots.txt | 0 |
| Duration | 5.1s |

## Changes since previous run

Compared with 2026-12-04:

- `PRICE_CHANGE`: 919
- `OUT_OF_STOCK`: 47
- `REMOVED`: 17
- `NEW`: 12
- `BACK_IN_STOCK`: 7

## Checks

| Check | Result | Message |
|---|---|---|
| source_published | ✅ | PrixCarburants_quotidien_20261205.xml downloaded |
| source_fresh | ✅ | 20.4% of prices updated on 2026-12-05 (minimum 5%) |
| price_validity | ✅ | 0 of 33279 prices outside 0.3-5.0 EUR/L (0.00%, max 1%) |
| required_fields | ✅ | 0 of 36274 rows miss postcode/city/price (0.00%, max 5%) |
| row_count | ✅ | 36274 rows vs trailing average 36187.1 over 7 run(s) (minimum allowed 25331.0, max drop 30%) |

## Anomalies by flag

- `price_jump`: 1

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
| Rows validated (all of France) | 36274 |
| Rows committed (departments 13, 31, 33, 59, 69) | 4397 |
| Out-of-stock rows (all of France) | 2995 |
| Stale price share (not updated for >7 days, info only) | 20.0% |

Change counts above are for the committed departments (they are the ones with history).

## Source and licence

Source: Ministère de l'Économie (DGCCRF) – Prix des carburants en France, flux quotidien (https://www.prix-carburants.gouv.fr/rubrique/opendata/), licence: Licence Ouverte / Open Licence v2.0 (Etalab). File PrixCarburants_quotidien_20261205.xml, last updated by the publisher: Sat, 05 Dec 2026 23:26:15 GMT.
