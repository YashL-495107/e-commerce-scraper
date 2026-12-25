# Fuel quality report — 2026-12-24 (UTC) — ✅ PASS

| Metric | Value |
|---|---|
| Rows scraped | 36352 |
| Rows clean | 36352 |
| Rows dropped | 0 |
| Duplicates removed | 0 |
| Anomalies found | 1 |
| Fetch errors | 0 |
| URLs skipped by robots.txt | 0 |
| Duration | 5.2s |

## Changes since previous run

Compared with 2026-12-23:

- `PRICE_CHANGE`: 1279
- `OUT_OF_STOCK`: 35
- `BACK_IN_STOCK`: 19
- `REMOVED`: 19
- `NEW`: 11

## Checks

| Check | Result | Message |
|---|---|---|
| source_published | ✅ | PrixCarburants_quotidien_20261224.xml downloaded |
| source_fresh | ✅ | 43.4% of prices updated on 2026-12-24, Paris time (minimum 5%) |
| price_validity | ✅ | 0 of 33417 prices outside 0.3-5.0 EUR/L (0.00%, max 1%) |
| required_fields | ✅ | 0 of 36352 rows miss postcode/city/price (0.00%, max 5%) |
| row_count | ✅ | 36352 rows vs trailing average 36303.6 over 7 run(s) (minimum allowed 25412.5, max drop 30%) |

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
| Rows validated (all of France) | 36352 |
| Rows committed (departments 13, 31, 33, 59, 69) | 4410 |
| Out-of-stock rows (all of France) | 2935 |
| Stale price share (not updated for >7 days, info only) | 19.7% |

Change counts above are for the committed departments (they are the ones with history).

## Source and licence

Source: Ministère de l'Économie (DGCCRF) – Prix des carburants en France, flux quotidien (https://www.prix-carburants.gouv.fr/rubrique/opendata/), licence: Licence Ouverte / Open Licence v2.0 (Etalab). File PrixCarburants_quotidien_20261224.xml, last updated by the publisher: Thu, 24 Dec 2026 23:27:39 GMT.
