# PROGRESS

## Done
- **Step 1 – target site chosen (by the owner):** `books.toscrape.com`, a public sandbox built specifically for scraping practice.
  - Owner checked its robots.txt and purpose before this session.
  - Re-checked from the cloud session on 2026-12-04: `https://books.toscrape.com/` returns 200 (reachable); `/robots.txt` returns 404, meaning the site publishes no crawl restrictions.
  - No login, no personal data (books: title, price, stock, rating, category).
- README stub created with the legal/ethics note recording the target choice.
- **Step 2 – plan approved** by the owner (with the 5 changes listed under Decisions).

## Decisions
- **Target = books.toscrape.com** — it explicitly invites scraping, so the portfolio carries zero legal ambiguity.
- **Demo replay mode** — the sandbox's prices never change, so a clearly labelled SIMULATED mode applies fake changes to a *copy* of real data; simulated rows are labelled everywhere and never written to `data/`.
- **Change detection proven by tests** using two hand-made fixture snapshots (day 1 vs day 2), not by waiting for the live site to change.
- **Stack:** httpx + selectolax + tenacity + pydantic v2 + pandas/pyarrow + pyyaml + python-dotenv; pytest + ruff. No Playwright — the site is static HTML.
- **argparse for the CLI** — stdlib, one less dependency.
- **Default 15 pages (~300 products)** — keeps daily commits small.
- **Bad data never replaces good data** — on a failed gate, `data/latest.csv` keeps the last good snapshot; exit code 2 = quality gate, 3 = selector health.
- **Same-day reruns are idempotent** — history keyed by `run_date`; a rerun replaces that day's rows.
- **Extra columns `stock_qty` and `anomaly_flags`** — the site shows stock quantity; per-row flags make anomalies visible in the CSV.
- **Daily cron at 06:17 UTC** — off the busy top-of-hour slot.
- **Repo growth (~10 MB/year from history.parquet) accepted** and documented in README.
- **(Owner change 1) Only GitHub Actions writes `data/` and `reports/` once daily.yml is on main.** Local/dev runs write to `out/` (gitignored); never commit `data/` from feature branches after that point.
- **(Owner change 2) Failed gate/selector health:** still commit `reports/` (`if: always()`), upload the report as an artifact, then fail the job. `data/latest.csv` stays on the last good snapshot and the failed run is NOT appended to `history.parquet`.
- **(Owner change 3) Merge daily.yml to main early in Phase 2** so real daily history accumulates during Phase 3; Claude tells the owner when to merge.
- **(Owner change 4) Runtime robots.txt check** with `urllib.robotparser`; disallowed paths are skipped and logged.
- **(Owner change 5) `run_date` is the UTC date**; stated in the README output-contract section.

## Next
- Phase 1, step 1: project skeleton (pyproject, ruff, .gitignore, .env.example, config.yaml).
