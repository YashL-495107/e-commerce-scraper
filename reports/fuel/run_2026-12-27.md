# Fuel quality report — 2026-12-27 (UTC) — ✅ PASS

| Metric | Value |
|---|---|
| Rows scraped | 36398 |
| Rows clean | 36398 |
| Rows dropped | 0 |
| Duplicates removed | 0 |
| Anomalies found | 1 |
| Fetch errors | 0 |
| URLs skipped by robots.txt | 0 |
| Duration | 8.9s |

## Changes since previous run

Compared with 2026-12-26:

- `OUT_OF_STOCK`: 65
- `PRICE_CHANGE`: 43
- `NEW`: 14
- `REMOVED`: 3

## Checks

| Check | Result | Message |
|---|---|---|
| source_published | ✅ | PrixCarburants_quotidien_20261227.xml downloaded |
| source_fresh | ✅ | 16.3% of prices updated on 2026-12-27, Paris time (minimum 5%) |
| price_validity | ✅ | 0 of 32663 prices outside 0.3-5.0 EUR/L (0.00%, max 1%) |
| required_fields | ✅ | 0 of 36398 rows miss postcode/city/price (0.00%, max 5%) |
| row_count | ✅ | 36398 rows vs trailing average 36318.1 over 7 run(s) (minimum allowed 25422.7, max drop 30%) |

## Anomalies by flag

- `price_jump`: 1

## Null rate per field (fields not listed are 100% filled)

| Field | Null rate |
|---|---|
| brand | 100% |
| price | 10% |
| shortage_since | 90% |
| price_updated_at | 10% |
| department_code | 0% |
| department | 0% |
| region_code | 0% |
| region | 0% |

## Fuel specifics

| Metric | Value |
|---|---|
| Rows validated (all of France) | 36398 |
| Rows committed (departments 13, 31, 33, 59, 69) | 4426 |
| Out-of-stock rows (all of France) | 3735 |
| Stale price share (not updated for >7 days, info only) | 27.6% |

Change counts above are for the committed departments (they are the ones with history).

## Source and licence

Source: Ministère de l'Économie (DGCCRF) – Prix des carburants en France, flux quotidien (https://www.prix-carburants.gouv.fr/rubrique/opendata/), licence: Licence Ouverte / Open Licence v2.0 (Etalab). File PrixCarburants_quotidien_20261227.xml, last updated by the publisher: Sun, 27 Dec 2026 23:27:17 GMT.
