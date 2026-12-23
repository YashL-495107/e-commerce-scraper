# Fuel quality report — 2026-12-22 (UTC) — ✅ PASS

| Metric | Value |
|---|---|
| Rows scraped | 36271 |
| Rows clean | 36271 |
| Rows dropped | 0 |
| Duplicates removed | 0 |
| Anomalies found | 0 |
| Fetch errors | 0 |
| URLs skipped by robots.txt | 0 |
| Duration | 5.3s |

## Changes since previous run

Compared with 2026-12-21:

- `PRICE_CHANGE`: 1259
- `BACK_IN_STOCK`: 41
- `NEW`: 38
- `REMOVED`: 29
- `OUT_OF_STOCK`: 16

## Checks

| Check | Result | Message |
|---|---|---|
| source_published | ✅ | PrixCarburants_quotidien_20261222.xml downloaded |
| source_fresh | ✅ | 41.8% of prices updated on 2026-12-22, Paris time (minimum 5%) |
| price_validity | ✅ | 0 of 33332 prices outside 0.3-5.0 EUR/L (0.00%, max 1%) |
| required_fields | ✅ | 0 of 36271 rows miss postcode/city/price (0.00%, max 5%) |
| row_count | ✅ | 36271 rows vs trailing average 36282.7 over 7 run(s) (minimum allowed 25397.9, max drop 30%) |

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
| Rows validated (all of France) | 36271 |
| Rows committed (departments 13, 31, 33, 59, 69) | 4400 |
| Out-of-stock rows (all of France) | 2939 |
| Stale price share (not updated for >7 days, info only) | 18.4% |

Change counts above are for the committed departments (they are the ones with history).

## Source and licence

Source: Ministère de l'Économie (DGCCRF) – Prix des carburants en France, flux quotidien (https://www.prix-carburants.gouv.fr/rubrique/opendata/), licence: Licence Ouverte / Open Licence v2.0 (Etalab). File PrixCarburants_quotidien_20261222.xml, last updated by the publisher: Tue, 22 Dec 2026 23:27:03 GMT.
