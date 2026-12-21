# Fuel quality report — 2026-12-20 (UTC) — ⚠️ SKIPPED

| Metric | Value |
|---|---|
| Rows scraped | 36367 |
| Rows clean | 36367 |
| Rows dropped | 0 |
| Duplicates removed | 0 |
| Anomalies found | 0 |
| Fetch errors | 0 |
| URLs skipped by robots.txt | 0 |
| Duration | 6.0s |

## Changes since previous run

Compared with 2026-12-19:

- `PRICE_CHANGE`: 72
- `OUT_OF_STOCK`: 61
- `REMOVED`: 6
- `NEW`: 5

## Checks

| Check | Result | Message |
|---|---|---|
| source_published | ✅ | PrixCarburants_quotidien_20261220.xml downloaded |
| source_fresh | ❌ | 4.4% of prices updated on 2026-12-20 (minimum 5%) — the source didn't really publish that day |
| price_validity | ✅ | 0 of 33074 prices outside 0.3-5.0 EUR/L (0.00%, max 1%) |
| required_fields | ✅ | 0 of 36367 rows miss postcode/city/price (0.00%, max 5%) |
| row_count | ✅ | 36367 rows vs trailing average 36271.1 over 7 run(s) (minimum allowed 25389.8, max drop 30%) |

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
| Rows validated (all of France) | 36367 |
| Rows committed (departments 13, 31, 33, 59, 69) | 4416 |
| Out-of-stock rows (all of France) | 3293 |
| Stale price share (not updated for >7 days, info only) | 19.8% |

Change counts above are for the committed departments (they are the ones with history).

## Source and licence

Source: Ministère de l'Économie (DGCCRF) – Prix des carburants en France, flux quotidien (https://www.prix-carburants.gouv.fr/rubrique/opendata/), licence: Licence Ouverte / Open Licence v2.0 (Etalab). File PrixCarburants_quotidien_20261220.xml, last updated by the publisher: Sun, 20 Dec 2026 23:26:09 GMT.
