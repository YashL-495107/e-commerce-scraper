# Fuel quality report — 2027-01-01 (UTC) — ✅ PASS

| Metric | Value |
|---|---|
| Rows scraped | 36359 |
| Rows clean | 36356 |
| Rows dropped | 0 |
| Duplicates removed | 3 |
| Anomalies found | 0 |
| Fetch errors | 0 |
| URLs skipped by robots.txt | 0 |
| Duration | 5.5s |

## Changes since previous run

Compared with 2026-12-31:

- `PRICE_CHANGE`: 523
- `OUT_OF_STOCK`: 13
- `NEW`: 11
- `REMOVED`: 9
- `BACK_IN_STOCK`: 2

## Checks

| Check | Result | Message |
|---|---|---|
| source_published | ✅ | PrixCarburants_quotidien_20270101.xml downloaded |
| source_fresh | ✅ | 20.3% of prices updated on 2027-01-01, Paris time (minimum 5%) |
| price_validity | ✅ | 0 of 33207 prices outside 0.3-5.0 EUR/L (0.00%, max 1%) |
| required_fields | ✅ | 0 of 36356 rows miss postcode/city/price (0.00%, max 5%) |
| row_count | ✅ | 36356 rows vs trailing average 36296.4 over 7 run(s) (minimum allowed 25407.5, max drop 30%) |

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
| Rows validated (all of France) | 36356 |
| Rows committed (departments 13, 31, 33, 59, 69) | 4416 |
| Out-of-stock rows (all of France) | 3149 |
| Stale price share (not updated for >7 days, info only) | 31.9% |

Change counts above are for the committed departments (they are the ones with history).

## Source and licence

Source: Ministère de l'Économie (DGCCRF) – Prix des carburants en France, flux quotidien (https://www.prix-carburants.gouv.fr/rubrique/opendata/), licence: Licence Ouverte / Open Licence v2.0 (Etalab). File PrixCarburants_quotidien_20270101.xml, last updated by the publisher: Fri, 01 Jan 2027 23:26:53 GMT.
