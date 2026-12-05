# PROGRESS

## Done
- **Step 1 – target site chosen (by the owner):** `books.toscrape.com`, a public sandbox built specifically for scraping practice.
  - Owner checked its robots.txt and purpose before this session.
  - Re-checked from the cloud session on 2026-12-04: `https://books.toscrape.com/` returns 200 (reachable); `/robots.txt` returns 404, meaning the site publishes no crawl restrictions.
  - No login, no personal data (books: title, price, stock, rating, category).
- README stub created with the legal/ethics note recording the target choice.
- **Step 2 – plan approved** by the owner (with the 5 changes listed under Decisions).
- **Phase 1 – core pipeline: DONE** (40 tests passing, ruff clean).
  - 1.1 Project skeleton: pyproject, ruff, .gitignore, .env.example, config.yaml, typed config loader.
  - 1.2 selectors.yaml + models (RawProduct/Product) + parsers, tested on saved real pages and 2 hand-edited fixtures.
  - 1.3 Cleaning: price -> Decimal + ISO code, stock enum + qty, text normalisation, dedupe, anomaly flags.
  - 1.4 Validation + quality report (run_<date>.json/.md + latest.json/.md).
  - 1.5 Polite async HTTP client (retries/backoff, delay+jitter, semaphore, proxy hook), runtime robots.txt check, crawler.
  - 1.6 Pipeline, atomic CSV writes, CLI with --dry-run. First live run (local, into out/): 300 rows, 0 dropped, 0 errors, 0 anomalies, ~3m40s. Stock qty 14–22 on every product, so all are IN_STOCK (the sandbox never shows low/out of stock).

- **Owner's Windows test (Python 3.13, PowerShell 5.1):** 40 tests pass, dry run + 2-page run PASS (40/40 clean). Found BOM bug -> fixed (see Decisions). Suite also verified on Python 3.11 here.

- **Phase 2 (in progress):**
  - BOM fix (owner's Windows report): CSV + Markdown now `utf-8-sig`; tests check BOM on CSV/MD and none on JSON. README gained "Problems I caught" and an output-contract draft.
  - 2.1 history.parquet + change detection (PRICE_CHANGE, OUT_OF_STOCK, BACK_IN_STOCK, NEW, REMOVED) proven with two hand-made snapshot fixtures.
  - 2.2 Row-count quality gate (first run / short history / trailing 7) + selector health check naming broken selectors; failed runs leave data/ byte-identical.
  - 2.3 ci.yml (ruff + pytest on Python 3.11 and 3.13) and daily.yml (cron 06:17 UTC + manual; commits reports with if: always(); uploads failure artifact; job fails). actionlint clean. 62 tests passing.

- **Merged to main; first Daily scrape on main: SUCCESS** (owner-confirmed): 300 rows, 300 clean, 0 dropped, both checks pass, 220s scrape / 4m7s job, bot commit worked.
- Actions bumped to v7 (checkout, setup-python, upload-artifact): all run on node24; persist-credentials still default true, so the bot push is unaffected.
- **Phase 3 – proof and docs: DONE** (71 tests, ruff clean, actionlint clean).
  - 3.1 Demo replay (`python -m scraper demo-replay`): seeded SIMULATED changes on a copy of the real 300-row snapshot; 5 days, 109 events (72 price changes, 20 sell-outs, 15 restocks, 1 removed, 1 relisted, >50% jumps flagged). Labelled on every row, file name and report; refuses data/ and reports/.
  - sample_output/: real 20-row sample + real quality report from the first Actions run; simulated/ with its own README.
  - 3.2 Full README (all sections from BRIEF §7) + placeholder docs/actions_summary.png for the owner's screenshot.
  - 3.3 marketing/: upwork_portfolio.md, fiverr_gig.md, linkedin_post.md, demo_script.md.
  - README diagram redone as `flowchart TD` with 3 layers (Trigger / Pipeline / Outputs), 2–4 word boxes, details in text below. GitHub render NOT verified from the session: sandbox proxy blocks github.githubassets.com and viewscreen.githubusercontent.com (HTTP 403 on CONNECT) — owner to confirm.
- Phase 3 merged to main by owner. Placeholder links replaced: GitHub https://github.com/YashL-495107 (+ repo URL); Upwork/Fiverr kept as `<!-- TODO: Upwork/Fiverr link -->` (profiles not created yet); LinkedIn link dropped from README (none provided).
- **Phase 4 – Google Sheets export ONLY: DONE (code + tests; live export awaits owner's service account).**
  - `python -m scraper export-sheets` → tabs latest, changes_latest, run_log. 12 tests with a fake gspread client (83 total).
  - daily.yml: optional export step (only when GOOGLE_SERVICE_ACCOUNT_JSON and GOOGLE_SHEET_ID secrets exist), otherwise skipped with a ::notice. actionlint clean.
  - README: Sheets section with 8-step service-account walkthrough; SQLite/Supabase listed as "available on request".
- **Sheets export verified end to end by owner** (local export OK; manual Actions run added a 2026-12-05 row to run_log in the live sheet).
- Sheet formatting on export: bold + frozen header row, auto-fit columns on all 3 tabs (84 tests).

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
- **selectolax Lexbor backend** — selectolax 1.0 removed the old Modest engine; Lexbor is the maintained one.
- **HTTP client defaults to UTF-8** — the site sends no charset header, so '£' could otherwise decode as 'Â£' (cleaning also strips a stray 'Â' as a safety net).
- **robots.txt policy:** 404 = no rules (allow), 401/403 = disallow all, 5xx/network failure = disallow all (run then fails loudly rather than guessing).
- **Identity fields (product_id/url/title) missing -> row dropped with reason; price/currency missing -> row kept and flagged** — unidentifiable rows are useless, but a missing price is information the client should see.
- **Atomic writes (temp file + rename)** — a crash never leaves a half-written CSV for the dashboard.
- **CLI: `--out` = data folder, `--reports` = reports folder**, both default to out/… from config.yaml; Actions will pass `--out data --reports reports`.
- **httpx request logs hidden unless LOG_LEVEL=DEBUG** — keeps run logs readable.
- **Phase 1 previous-price lookup reads the previous latest.csv**; Phase 2 switches it to history.parquet (last good run).
- **(Owner) CSV + Markdown written as `utf-8-sig` (UTF-8 with BOM); JSON/Parquet unchanged** — Excel and PowerShell 5.1 misread BOM-less UTF-8; test enforces BOM on CSV/MD and none on JSON.
- **Site category labels kept as-is ("Default", "Add a comment")** — they are the site's own labels; inventing categories would be fabricating data. Documented in README output contract.
- **(Owner) ci.yml tests Python 3.11 and 3.13** — the oldest supported and the owner's local version.
- **Change events are one row per event** — a product that got cheaper and came back in stock appears twice, so filtering by change_type is trivial for the dashboard.
- **LOW_STOCK -> OUT_OF_STOCK counts as OUT_OF_STOCK; IN_STOCK <-> LOW_STOCK is not an event** — matches the brief's two stock events without noise.
- **run_date stored in Parquet as a midnight timestamp (datetime64)**, written to CSV as `YYYY-MM-DD` — plots directly in Streamlit/pandas.
- **Exit code 3 (selector health) wins over 2 (row drop)** when both fail — a broken selector is usually the root cause of the drop.
- **Workflow contact defaults to the public repo URL** (override with repo variable SCRAPER_CONTACT) — honest UA without putting personal data in the repo.
- **daily.yml uses `concurrency: daily-scrape`** — two runs can never write data/ at once.
- **(Owner) Before every PR, merge origin/main into the branch first** — the bot commits data/ and reports/ daily, so the branch must carry them to avoid conflicts.
- **Workflow actions pinned to major tags v7** — latest majors (verified via git tags + their action.yml: node24), fixing the Node 20 retirement warning.
- **Demo replay dates end today** (day 0 = real snapshot re-dated N days back) — no simulated date ever lies in the future.
- **The big simulated price jump always lands on the last day** — so the latest simulated report visibly shows the price_jump anomaly.
- **Simulated latest copies are latest_SIMULATED.*** — a simulated report can never masquerade as the real latest.json.
- **sample_output/ real files are copied from the bot's main-branch run** — the sample is real data, not a local run.
- **Fiverr prices are suggestions only** ($30–60 / $80–150 / $200–400); owner sets final prices. "30 days of fixes" in Premium is also a suggestion.
- **Mermaid: subgraphs linked to each other (T --> P --> O), not node-to-node** — Mermaid ignores a subgraph's `direction LR` when its nodes link outside it; linking whole subgraphs keeps each layer a short horizontal row.
- **(Owner) Phase 4 = Google Sheets only;** SQLite/Supabase "available on request"; no extra alerting (GitHub emails on failed scheduled runs).
- **gspread as an optional extra `[sheets]`** — core scraper stays light; daily.yml installs it only when Sheets is configured.
- **Two credential env vars:** GOOGLE_SERVICE_ACCOUNT_JSON (content, for the GitHub secret) or GOOGLE_SERVICE_ACCOUNT_FILE (path, easier in PowerShell; secrets/ gitignored).
- **GOOGLE_SHEET_ID stored as a secret, not a variable** — the repo is public; the sheet ID points at client data.
- **Sheets-only OAuth scope** (no Drive) — the robot can only touch sheets explicitly shared with it.
- **RAW value input** — prevents formula injection from scraped text (e.g. titles starting with "=").
- **Write first, shrink after** — a tab is never empty if the connection drops mid-update.
- **Export runs on PASS and FAIL** — run_log records failures; latest tab stays on the last good snapshot (data/ unchanged on FAIL).
- **Exit code 4 = Sheets export failed** (incl. not configured when called explicitly).
- **Sheet formatting = one batch_update for all tabs** (repeatCell bold, frozenRowCount 1, autoResizeDimensions) — 1 extra API call per export, re-applied each run so it survives tab re-creation.
- **(Owner change 5) `run_date` is the UTC date**; stated in the README output-contract section.

## Next
- Owner: send the view-only live sheet link -> add "Live demo: Google Sheet updated daily" to README top + marketing files; final report LIVE DEMO = that link.
- Owner: merge this branch to main.
- Optional later: Upwork/Fiverr links (search `TODO: Upwork/Fiverr link`), real Actions screenshot at docs/actions_summary.png.
