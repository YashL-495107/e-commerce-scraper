# Fuel quality report — 2026-12-08 (UTC) — ✅ PASS

| Metric | Value |
|---|---|
| Rows scraped | 36177 |
| Rows clean | 36177 |
| Rows dropped | 0 |
| Duplicates removed | 0 |
| Anomalies found | 1 |
| Fetch errors | 0 |
| URLs skipped by robots.txt | 0 |
| Duration | 6.2s |

## Changes since previous run

Compared with 2026-12-07:

- `PRICE_CHANGE`: 1261
- `NEW`: 47
- `BACK_IN_STOCK`: 46
- `REMOVED`: 26
- `OUT_OF_STOCK`: 16

## Checks

| Check | Result | Message |
|---|---|---|
| source_published | ✅ | PrixCarburants_quotidien_20261208.xml downloaded |
| source_fresh | ✅ | 33.8% of prices updated on 2026-12-08 (minimum 5%) |
| price_validity | ✅ | 0 of 33054 prices outside 0.3-5.0 EUR/L (0.00%, max 1%) |
| required_fields | ✅ | 0 of 36177 rows miss postcode/city/price (0.00%, max 5%) |
| row_count | ✅ | 36177 rows vs trailing average 36196.7 over 7 run(s) (minimum allowed 25337.7, max drop 30%) |

## Anomalies by flag

- `price_jump`: 1

## Null rate per field (fields not listed are 100% filled)

| Field | Null rate |
|---|---|
| brand | 100% |
| price | 9% |
| shortage_since | 91% |
| price_updated_at | 9% |
| department_code | 0% |
| department | 0% |
| region_code | 0% |
| region | 0% |

## Fuel specifics

| Metric | Value |
|---|---|
| Rows validated (all of France) | 36177 |
| Rows committed (departments 13, 31, 33, 59, 69) | 4381 |
| Out-of-stock rows (all of France) | 3123 |
| Stale price share (not updated for >7 days, info only) | 20.2% |

Change counts above are for the committed departments (they are the ones with history).

## Source and licence

Source: Ministère de l'Économie (DGCCRF) – Prix des carburants en France, flux quotidien (https://www.prix-carburants.gouv.fr/rubrique/opendata/), licence: Licence Ouverte / Open Licence v2.0 (Etalab). File PrixCarburants_quotidien_20261208.xml, last updated by the publisher: Tue, 08 Dec 2026 23:27:40 GMT.
