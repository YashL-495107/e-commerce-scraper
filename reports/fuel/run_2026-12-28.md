# Fuel quality report — 2026-12-28 (UTC) — ✅ PASS

| Metric | Value |
|---|---|
| Rows scraped | 36107 |
| Rows clean | 36107 |
| Rows dropped | 0 |
| Duplicates removed | 0 |
| Anomalies found | 1 |
| Fetch errors | 0 |
| URLs skipped by robots.txt | 0 |
| Duration | 5.4s |

## Changes since previous run

Compared with 2026-12-27:

- `PRICE_CHANGE`: 708
- `REMOVED`: 74
- `BACK_IN_STOCK`: 52
- `OUT_OF_STOCK`: 35
- `NEW`: 6

## Checks

| Check | Result | Message |
|---|---|---|
| source_published | ✅ | PrixCarburants_quotidien_20261228.xml downloaded |
| source_fresh | ✅ | 36.3% of prices updated on 2026-12-28, Paris time (minimum 5%) |
| price_validity | ✅ | 0 of 32710 prices outside 0.3-5.0 EUR/L (0.00%, max 1%) |
| required_fields | ✅ | 0 of 36107 rows miss postcode/city/price (0.00%, max 5%) |
| row_count | ✅ | 36107 rows vs trailing average 36322.6 over 7 run(s) (minimum allowed 25425.8, max drop 30%) |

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
| Rows validated (all of France) | 36107 |
| Rows committed (departments 13, 31, 33, 59, 69) | 4358 |
| Out-of-stock rows (all of France) | 3397 |
| Stale price share (not updated for >7 days, info only) | 24.7% |

Change counts above are for the committed departments (they are the ones with history).

## Source and licence

Source: Ministère de l'Économie (DGCCRF) – Prix des carburants en France, flux quotidien (https://www.prix-carburants.gouv.fr/rubrique/opendata/), licence: Licence Ouverte / Open Licence v2.0 (Etalab). File PrixCarburants_quotidien_20261228.xml, last updated by the publisher: Mon, 28 Dec 2026 23:27:59 GMT.
