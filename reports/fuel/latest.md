# Fuel quality report — 2026-12-11 (UTC) — ✅ PASS

| Metric | Value |
|---|---|
| Rows scraped | 36243 |
| Rows clean | 36243 |
| Rows dropped | 0 |
| Duplicates removed | 0 |
| Anomalies found | 0 |
| Fetch errors | 0 |
| URLs skipped by robots.txt | 0 |
| Duration | 6.7s |

## Changes since previous run

Compared with 2026-12-10:

- `PRICE_CHANGE`: 1242
- `OUT_OF_STOCK`: 25
- `NEW`: 22
- `BACK_IN_STOCK`: 12
- `REMOVED`: 4

## Checks

| Check | Result | Message |
|---|---|---|
| source_published | ✅ | PrixCarburants_quotidien_20261211.xml downloaded |
| source_fresh | ✅ | 35.6% of prices updated on 2026-12-11 (minimum 5%) |
| price_validity | ✅ | 0 of 33370 prices outside 0.3-5.0 EUR/L (0.00%, max 1%) |
| required_fields | ✅ | 0 of 36243 rows miss postcode/city/price (0.00%, max 5%) |
| row_count | ✅ | 36243 rows vs trailing average 36211.0 over 7 run(s) (minimum allowed 25347.7, max drop 30%) |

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
| Rows validated (all of France) | 36243 |
| Rows committed (departments 13, 31, 33, 59, 69) | 4414 |
| Out-of-stock rows (all of France) | 2873 |
| Stale price share (not updated for >7 days, info only) | 18.6% |

Change counts above are for the committed departments (they are the ones with history).

## Source and licence

Source: Ministère de l'Économie (DGCCRF) – Prix des carburants en France, flux quotidien (https://www.prix-carburants.gouv.fr/rubrique/opendata/), licence: Licence Ouverte / Open Licence v2.0 (Etalab). File PrixCarburants_quotidien_20261211.xml, last updated by the publisher: Fri, 11 Dec 2026 23:26:21 GMT.
