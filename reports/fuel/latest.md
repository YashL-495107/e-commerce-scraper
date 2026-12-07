# Fuel quality report — 2026-12-06 (UTC) — ✅ PASS

| Metric | Value |
|---|---|
| Rows scraped | 36304 |
| Rows clean | 36304 |
| Rows dropped | 0 |
| Duplicates removed | 0 |
| Anomalies found | 0 |
| Fetch errors | 0 |
| URLs skipped by robots.txt | 0 |
| Duration | 6.0s |

## Changes since previous run

Compared with 2026-12-05:

- `OUT_OF_STOCK`: 60
- `PRICE_CHANGE`: 53
- `NEW`: 13
- `REMOVED`: 2

## Checks

| Check | Result | Message |
|---|---|---|
| source_published | ✅ | PrixCarburants_quotidien_20261206.xml downloaded |
| source_fresh | ✅ | 7.0% of prices updated on 2026-12-06 (minimum 5%) |
| price_validity | ✅ | 0 of 32835 prices outside 0.3-5.0 EUR/L (0.00%, max 1%) |
| required_fields | ✅ | 0 of 36304 rows miss postcode/city/price (0.00%, max 5%) |
| row_count | ✅ | 36304 rows vs trailing average 36190.4 over 7 run(s) (minimum allowed 25333.3, max drop 30%) |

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
| Rows validated (all of France) | 36304 |
| Rows committed (departments 13, 31, 33, 59, 69) | 4408 |
| Out-of-stock rows (all of France) | 3469 |
| Stale price share (not updated for >7 days, info only) | 21.9% |

Change counts above are for the committed departments (they are the ones with history).

## Source and licence

Source: Ministère de l'Économie (DGCCRF) – Prix des carburants en France, flux quotidien (https://www.prix-carburants.gouv.fr/rubrique/opendata/), licence: Licence Ouverte / Open Licence v2.0 (Etalab). File PrixCarburants_quotidien_20261206.xml, last updated by the publisher: Sun, 06 Dec 2026 23:27:08 GMT.
