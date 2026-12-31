# Fuel quality report — 2026-12-30 (UTC) — ✅ PASS

| Metric | Value |
|---|---|
| Rows scraped | 36291 |
| Rows clean | 36288 |
| Rows dropped | 0 |
| Duplicates removed | 3 |
| Anomalies found | 0 |
| Fetch errors | 0 |
| URLs skipped by robots.txt | 0 |
| Duration | 6.1s |

## Changes since previous run

Compared with 2026-12-29:

- `PRICE_CHANGE`: 906
- `OUT_OF_STOCK`: 37
- `NEW`: 20
- `BACK_IN_STOCK`: 19
- `REMOVED`: 11

## Checks

| Check | Result | Message |
|---|---|---|
| source_published | ✅ | PrixCarburants_quotidien_20261230.xml downloaded |
| source_fresh | ✅ | 38.1% of prices updated on 2026-12-30, Paris time (minimum 5%) |
| price_validity | ✅ | 0 of 33319 prices outside 0.3-5.0 EUR/L (0.00%, max 1%) |
| required_fields | ✅ | 0 of 36288 rows miss postcode/city/price (0.00%, max 5%) |
| row_count | ✅ | 36288 rows vs trailing average 36307.4 over 7 run(s) (minimum allowed 25415.2, max drop 30%) |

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
| Rows validated (all of France) | 36288 |
| Rows committed (departments 13, 31, 33, 59, 69) | 4410 |
| Out-of-stock rows (all of France) | 2969 |
| Stale price share (not updated for >7 days, info only) | 24.9% |

Change counts above are for the committed departments (they are the ones with history).

## Source and licence

Source: Ministère de l'Économie (DGCCRF) – Prix des carburants en France, flux quotidien (https://www.prix-carburants.gouv.fr/rubrique/opendata/), licence: Licence Ouverte / Open Licence v2.0 (Etalab). File PrixCarburants_quotidien_20261230.xml, last updated by the publisher: Wed, 30 Dec 2026 23:27:50 GMT.
