# Fuel quality report — 2026-12-23 (UTC) — ✅ PASS

| Metric | Value |
|---|---|
| Rows scraped | 36333 |
| Rows clean | 36333 |
| Rows dropped | 0 |
| Duplicates removed | 0 |
| Anomalies found | 1 |
| Fetch errors | 0 |
| URLs skipped by robots.txt | 0 |
| Duration | 5.4s |

## Changes since previous run

Compared with 2026-12-22:

- `PRICE_CHANGE`: 1252
- `OUT_OF_STOCK`: 39
- `NEW`: 29
- `BACK_IN_STOCK`: 17
- `REMOVED`: 11

## Checks

| Check | Result | Message |
|---|---|---|
| source_published | ✅ | PrixCarburants_quotidien_20261223.xml downloaded |
| source_fresh | ✅ | 42.4% of prices updated on 2026-12-23, Paris time (minimum 5%) |
| price_validity | ✅ | 0 of 33435 prices outside 0.3-5.0 EUR/L (0.00%, max 1%) |
| required_fields | ✅ | 0 of 36333 rows miss postcode/city/price (0.00%, max 5%) |
| row_count | ✅ | 36333 rows vs trailing average 36291.0 over 7 run(s) (minimum allowed 25403.7, max drop 30%) |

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
| Rows validated (all of France) | 36333 |
| Rows committed (departments 13, 31, 33, 59, 69) | 4418 |
| Out-of-stock rows (all of France) | 2898 |
| Stale price share (not updated for >7 days, info only) | 18.5% |

Change counts above are for the committed departments (they are the ones with history).

## Source and licence

Source: Ministère de l'Économie (DGCCRF) – Prix des carburants en France, flux quotidien (https://www.prix-carburants.gouv.fr/rubrique/opendata/), licence: Licence Ouverte / Open Licence v2.0 (Etalab). File PrixCarburants_quotidien_20261223.xml, last updated by the publisher: Wed, 23 Dec 2026 23:27:36 GMT.
