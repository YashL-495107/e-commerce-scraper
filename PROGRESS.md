# PROGRESS

## Final status (2026-12-06, v2): Source A live; Source B + price alerts DEFERRED

| Item | State |
|---|---|
| Books (v1) daily job | Live on main; real runs 12-04, 12-05, 12-06 all PASS (300 rows/run, 0 dropped) |
| Fuel (v2 Source A) daily job | Live on main. First run on main = run 47670690674 (2026-12-06, workflow_dispatch on c329578): **books + fuel jobs both green**, both commits + both Sheets exports OK. 30-day back-fill 2026-11-06 -> 2026-12-05, 30/30 PASS |
| Real PRICE_CHANGE (fuel, 2026-12-05 vs 12-04, committed depts 13/31/33/59/69) | **919** (median move 0.51%, max 32.15%); plus 47 OUT_OF_STOCK, 7 BACK_IN_STOCK, 12 NEW, 17 REMOVED. 25,055 PRICE_CHANGE over the 30-day history |
| Fuel history manifest | `data/fuel/history/index.json` (date, file, rows, bytes), rewritten every fuel run; real content: 30 files, 131,465 rows |
| Dashboard (sample 3) | live at https://ecommerce-price-dashboard.streamlit.app/ (linked near top of README) |
| Source B (web-scraping.dev) | **Deferred: revisit if client demand appears** (not built) |
| Price alerts | **Deferred: revisit if client demand appears** (not built; no scope written) |
| Tests / CI | 141 tests, ruff clean |
| Marketing | Rewritten for v2 (2026-12-22): all 4 files lead with the real fuel source; books + simulated secondary |
| Open items | Upwork/Fiverr links still TODO |

**Standing rules for any future session:**
- Only GitHub Actions writes `data/` and `reports/`. Local runs go to `out/`.
- Merge `origin/main` into the branch before every PR.
- Keep the output-contract paths and columns stable (sample 3 depends on them).
- Never commit `.env`, `secrets/` or key files.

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
- Sheet formatting on export: bold + frozen header row, auto-fit columns on all 3 tabs, one batch_update per export.
- Review fix (before merge): header-only tabs (changes_latest on a no-change day — the normal case here) now keep one written-blank row, because Sheets rejects freezing a sheet's only row; formatting errors are warnings, not export failures (86 tests).
- Live demo link (view-only sheet) added to README top + all 4 marketing files.
- **reports/run_log.csv** (owner request): one row appended at the end of every run (PASS / FAIL / crash, via `finally`), 18-column schema shared with the Sheet run_log tab (15 sheet columns + started_at, finished_at, error_message), UTF-8 BOM, append-only; auto-seeded from the real run_*.json reports when the file is missing. Verified live (1-page local run -> FAIL row, exit 2). 94 tests.
- Bot's first run after merge created reports/run_log.csv (seeded 12-04, 12-05 + 12-06 row) — seeding works on main.
- **Demo replay improved:** simulated reports run the real selector_health check (on reconstructed raw text) + row_count; one simulated FAIL day (default day 3, `--fail-day`) where 80% of prices are missing -> real selector_health message; it follows the real rules (not appended to simulated history/latest/changes, FAIL in report + run_log_SIMULATED.csv, next day compares with last good day). sample_output/simulated/ regenerated from the 2026-12-06 real snapshot (FAIL on 2026-12-04). 99 tests.

- **v2 (BRIEF_V2.md) – Step A0 research: BLOCKED on network (2026-12-06, no code written).**
  - `data.gov.in` and `api.data.gov.in`: the session proxy allows the host, but the server end resets the connection during the TLS handshake (`ws_closed_mid_exchange`), every time (4 tries over ~10 min, robots.txt, home page and the mandi resource URL).
  - `agmarknet.gov.in`: reachable, but the site itself answers HTTP 403 to every path, robots.txt included (served via Google's front end).
  - Denied by this session's network policy: `www.data.gov.in`, `www.agmarknet.gov.in`, `api.agmarknet.gov.in`.
  - So robots.txt, terms, rate limits and freshness were NOT verified; nothing guessed.
  - **Retried 2026-12-06 08:31 UTC (new session), still BLOCKED, no code written:**
    - `data.gov.in`, `api.data.gov.in`: connection reset during TLS (curl error 35), same as before.
    - `www.data.gov.in`: the session proxy now lets it through, but the site's CDN (Akamai, `errors.edgesuite.net`) answers HTTP 503 on `/`, `/robots.txt` and `/terms-use`.
    - `agmarknet.gov.in`, `www.agmarknet.gov.in`, `api.agmarknet.gov.in`: HTTP 403 from the site (Google front end) on every path, robots.txt included.
    - `enam.gov.in` (possible alternative source): denied by this session's network policy (CONNECT 403).
    - Pattern (all three government hosts refuse a non-Indian cloud IP in different ways) points to geo/IP blocking at the sites, not the sandbox; unconfirmed.

- **v2 Source A switched to French fuel prices (owner decision, 2026-12-06).** Mandi dropped; BRIEF_V2.md Source A rewritten.
- **v2 Step A0 (fuel) – research DONE, awaiting owner OK (no pipeline code written).** Checked 2026-12-06 ~08:35 UTC from this session:
  - `donnees.roulez-eco.fr` (official ZIP/XML feeds): reachable. robots.txt = 404 (no rules). `jour` = PrixCarburants_quotidien_20261205.xml, Last-Modified 05 Dec 23:26 UTC, 1.14 MB zip / 14.4 MB XML; `jour/20261204` works (30-day back-fill is documented); `instantane_ruptures` Last-Modified 06:50 UTC; `instantane` 08:20 UTC. Cache-Control max-age=300; no rate limit published.
  - Official page https://www.prix-carburants.gouv.fr/rubrique/opendata/ (allowed by its robots.txt): data "libre et gratuite (Open data)" under the "Licence ouverte / Open licence"; lists the feed URLs; daily file available "chaque jour à partir de 5h"; FAQ Q5: station names and brands are NOT published.
  - `www.prix-carburants.gouv.fr/robots.txt`: `User-agent: * / Disallow: /opendata/`. That applies to that host's /opendata/ path, not to donnees.roulez-eco.fr. We never fetch that path.
  - `data.economie.gouv.fr` (Opendatasoft): dataset metadata = "Licence Ouverte v2.0 (Etalab)", publisher DGCCRF, accrualperiodicity "continuous", 9,835 records (one per station, wide format), includes departement/region. Headers X-RateLimit-Limit 50000/day. robots.txt has `User-agent: * / Disallow: /api/` (and /explore/dataset/*/download). Connection resets on about half of its /api/ requests from this session.
  - Real numbers (daily files): 2026-12-05 = 9,953 stations, 33,279 prices; 2026-12-04 = 9,955 / 33,439. Between them: 6,193 PRICE_CHANGE (median 0.51%, 13 above 10%), 326 went OUT_OF_STOCK, 123 BACK_IN_STOCK, 164 NEW, 324 REMOVED. Prices 0.60–2.999 EUR/L, none <= 0. A fuel in temporary shortage has NO price row (2,995 such pairs). 6,640 prices (20%) not updated for >7 days. 54 stations temporarily closed.
  - Size test: full-France latest.csv ~6.8 MB/day (~0.7 MB gzipped, too big for daily commits); 5 departments (13, 31, 33, 59, 69) = ~4,000 rows ~0.8 MB csv; slim daily parquet ~35 KB (5 depts) vs ~211 KB (all France).
  - **Blocked by this session's network policy:** `www.etalab.gouv.fr` (the licence PDF), so the licence text itself isn't quoted, only the publishers' statements naming it.
  - Added `.github/workflows/reachability.yml` (workflow_dispatch + push of that file only; read-only, commits nothing) to prove GitHub Actions can reach the feeds.
  - **Reachability from GitHub Actions: PASS** (run 47628956718, 2026-12-06): roulez-eco `jour` HTTP 200, 1,139,044 bytes (quotidien_20261205.xml); `instantane_ruptures` HTTP 200, 1,226,642 bytes; ODS API HTTP 200. (The first run failed on a bug in my script, not the network: grep with no Last-Modified header under `set -e`. Fixed.)

- **v2 A0 approved by owner** (route = roulez-eco daily ZIP; mapping + derived label; departments 13/31/33/59/69; one Parquet per day) with additions: 30-day back-fill, Licence Ouverte attribution, fuel as its own job.
- **v2 Source A (fuel) – BUILT on branch, awaiting merge + first green run on main** (129 tests, ruff clean):
  - scraper/fuel/: fetch (ZIP validation), parser, cleaning (Paris->UTC, postcode->department incl. 2A/2B/97x, derived label), checks, storage (latest/changes/summary CSV + daily compact Parquet), report (attribution), pipeline (run + daily back-fill/catch-up), cli, sheets (fuel_latest, fuel_changes, fuel_source).
  - daily.yml: independent `fuel` job (no needs:), commits data/fuel + reports/fuel only.
  - README: "Source A: real daily fuel prices" section (attribution, PowerShell, checks, contract); legal note + project structure updated.
  - **Local rehearsal of the first Actions run** (`fuel daily` into out/, real network): 30/30 days PASS (2026-11-06..12-05), ~3.5 min; ~36k rows validated/day, ~4,300–4,400 committed/day; PRICE_CHANGE per day 46–1,526 (Sundays low); history 1.9 MB + summary 0.6 MB for 30 days. It found a CLI crash after the loop (iterating DailyResult) -> fixed + CLI test.
  - Edge case found: an unpublished date returns HTTP 200 + HTML (not 404) -> ZIP/filename validation, test.
  - origin/main merged into the branch before PR.

- **Pre-merge fixes (owner request):**
  - Push race: both commit steps now `git pull --rebase origin main` + `git push origin HEAD:main`, 3 tries (5/10/15 s), `rebase --abort` between tries; data is committed only on runs from main; concurrency group kept, comment clarified. Proven with a local bare-repo race (plain push rejected "fetch first"; loop rebased and pushed, both commits on main).
  - Unpublished/stale day = SKIPPED (warning annotation, job green, SKIPPED row in run_log); red (exit 5) only if newest data > max_data_age_days (2). robots block = real FAIL (`robots_txt` check). 134 tests.

- **v2 Source A green on main (stop point 2):** run 47670690674, `scrape` (books) and `fuel` jobs both success; fuel run_date 2026-12-05: 36,274 rows validated (all France), 4,397 committed (5 depts), 5 checks PASS, **919 real PRICE_CHANGE** (median 0.51%, max 32.15%), 47 OUT_OF_STOCK, 7 BACK_IN_STOCK, 12 NEW, 17 REMOVED; run log 30/30 PASS, 25,055 PRICE_CHANGE over 30 days.
- **Fuel history manifest** `data/fuel/history/index.json`: written by `write_history_index()` in run_fuel's `finally` (every outcome) and by run_daily when nothing was due; built from the files on disk, rows from Parquet footers. Checked on a scratch copy of the real 30 files (131,465 rows, 3.9 KB). 3 new tests + 2 updated (137 total). README fuel contract documents it.
- README: "See this data as a live dashboard: https://ecommerce-price-dashboard.streamlit.app/" near the top.
- **marketing/ rewritten for v2 (BRIEF_V2 step 5, 2026-12-22):** upwork_portfolio, fiverr_gig, linkedin_post and demo_script lead with the real fuel source; only the v2 report's numbers (≈36,000 rows validated/day, 919 PRICE_CHANGE on 2026-12-05 and 25,055 over the first 30 days, both for the 5 stored departments, 30/30 PASS for those 30 days, 137 tests, books ≈300 products), each dated; Google Sheet + live dashboard links; books + simulated secondary. Each claim checked against reports/fuel/run_log.csv (first 30 rows all PASS, sum 25,055; 12-05 = 919; real SKIPPED day 2026-12-20, later found to be a false positive, see next item).
- **source_fresh false positive fixed (2026-12-22):** 2026-12-20 (Sunday) was genuine but SKIPPED at 4.4%.
  - Cause: the file covers a Paris day but updates were counted by UTC date, so everything stamped 00:00-00:59 Paris time counted for the day before. National share on real files, UTC -> Paris: Sundays 11-29 7.25 -> 17.49%, 12-06 7.02 -> 17.09%, 12-13 7.00 -> 17.09%, **12-20 4.38 -> 14.24%**. A file republished as the next day scores 0.00% (all 44 history days + 6 real files checked).
  - 4 new tests (141 total): Paris day in winter/summer, quiet Sunday passes, Saturday's file republished as Sunday SKIPs, skipped Sunday re-processed by a later daily run.
  - Rehearsed `fuel daily` on a scratch copy of the real data: 12-20 PASS (4,416 rows, 72 PRICE_CHANGE), 12-21 PASS, exit 0. The real `data/` was not touched.
  - Demo script no longer calls the 12-20 file stale.
- **Source B and price alerts: Deferred: revisit if client demand appears** (owner, 2026-12-06). Marked in BRIEF_V2.md (Source B section, order list, "Deferred items" table). Nothing built.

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
- **Header-only tab keeps a blank row, written as ""** — Sheets refuses "freeze all visible rows"; writing "" (not just keeping the row) also wipes a stale row from the previous day.
- **Formatting failure = warning, not exit 4** — the data is already delivered when formatting runs; a cosmetic error shouldn't turn the daily job red.
- **run_log.csv is seeded by the code, not committed from the branch** — owner rule: only Actions writes reports/. When the file is missing, the pipeline seeds it from the bot's real run_<date>.json reports (2026-12-04, 2026-12-05) before appending; the bot's next run on main creates it.
- **Shared schema lives in scraper/runlog.py (RUN_LOG_COLUMNS)**; new columns appended at the END so existing Sheet rows stay aligned.
- **exported_at_utc kept in the CSV but always empty** — the owner asked for exactly the Sheet's columns; the CSV row is written before the export runs and is append-only, so it can't be filled later.
- **Crash = status FAIL + error_message "crash: <Type>: <msg>"** — keeps status to PASS/FAIL like the Sheet; crash vs gate failure is told apart by error_message/failed_checks.
- **Sheet run_log takes the LAST run_log.csv row** (fallback: latest.json) — a crash writes no latest.json, so this is the only way the Sheet sees crashes.
- **Sheet tab = latest row per run_date; CSV = every run** — same schema, different granularity (documented).
- **Change counts on FAIL rows describe the rejected data** (e.g. REMOVED=280 on a 20-row run) — kept as a diagnostic, documented in README.
- **Limits:** a crash before the pipeline starts (bad config) or a hard kill (SIGKILL) can't append a row; the red job still shows it.
- **Simulated run log keeps the real 18-column schema (no is_simulated column)** — the real run_log.csv already exists on main with that header and is append-only; simulated rows are labelled by the file name run_log_SIMULATED.csv and a "[SIMULATED] " prefix on error_message (PASS rows stay empty, like real ones).
- **Simulated fail day = default day 3 (middle)** — so the demo shows a red day AND the recovery that compares against the last good day; `--fail-day 0` disables it.
- **Simulated "site" keeps evolving on the fail day; only the scrape is broken** — so the day after a failure shows two days of accumulated changes, like a real outage.
- **Replay regenerates its folder from scratch (deletes old *_SIMULATED.* files first)** — dates move with today's date; append-only applies to the real run log only.
- **(Owner change 5) `run_date` is the UTC date**; stated in the README output-contract section.

- **(v2) A0 stopped at the network block instead of using another fetch route** — BRIEF_V2 + CLAUDE.md: name the blocked domain, don't work around it or guess robots/terms.
- **(Owner, v2) Mandi source dropped** — Indian gov sites (data.gov.in, agmarknet.gov.in) refuse non-Indian cloud IPs, so a daily GitHub Actions run couldn't reach them.
- **(Owner, v2) New Source A = French fuel prices** (Licence Ouverte/Etalab, official DGCCRF data); official data only, never scrape prix-carburants.gouv.fr pages.
- **(Proposed, v2) Route = roulez-eco daily ZIP `jour/<yesterday>`** — no robots.txt rules on that host, no key, 1 request/day, stable "yesterday" file, 30-day back-fill for real history on day one; the ODS API's robots.txt disallows /api/ for generic bots and was flaky here.
- **(Proposed, v2) Reachability workflow also triggers on a push of its own file** — so it runs once on the feature branch now; workflow_dispatch alone only appears once the file is on main.
- **(Owner) Fuel route = roulez-eco daily ZIP `jour/<YYYYMMDD>`** — official, no key, no robots rules, stable full-day file, 30-day back-fill.
- **(Owner) Derived display label `<fuel> · <postcode> <city> · #<station_id>`** — open data has no station names; documented as derived; brand always None.
- **(Owner) OUT_OF_STOCK rows (temporary shortage) have price None and are exempt from missing-price flag/check** — the feed drops the price during a shortage.
- **(Owner) stale_price_share** (prices not updated >7 days) in every report — informational, never fails (~20% normal).
- **(Owner) Commit departments 13, 31, 33, 59, 69 (configurable); validate all of France** — repo stays small, scale still proven.
- **(Owner) One immutable Parquet per day for fuel history** — git keeps every version of a rewritten file; daily files grow the repo linearly.
- **Fuel history files are compact (12 columns, zstd 19): ~62 KB/day vs ~194 KB with all columns** — station details live in latest.csv; title is rebuilt from postcode/city/station_id.
- **Fuel run_date = the day the official file covers** (yesterday for a morning run), unlike books (UTC run date) — makes back-fill and reruns unambiguous.
- **Timestamps converted from Paris time to UTC; `tzdata` dependency on Windows only** — zoneinfo has no built-in time-zone database on Windows.
- **Department from postcode (2A if <20200, 2B otherwise; 97x overseas) + committed INSEE name table** — the XML only has postcodes; small border errors accepted and documented.
- **Permanent and untyped shortages are not rows** — the fuel is no longer sold; untyped ones all date from before 2018.
- **price_validity check (>1% outside 0.30–5.00 €/L = FAIL)** — the fuel equivalent of selector health (catches a format change like thousandths).
- **Fuel price_jump threshold 20%** (config) — fuel moves less than books; observed max ~32%.
- **compute_changes gained price_decimals (fuel 3, books 2)** — 1.995 -> 1.999 is a real fuel change; books behaviour unchanged.
- **`fuel daily`: first run back-fills 30 days, later runs retry missing days among the last 3** — a file published late heals itself the next morning.
- **latest.* files/reports only refreshed when run_date >= newest** — re-running an old day never replaces newer data.
- **Fuel exit codes: 0/1/2/4 as books, 5 = source not published/stale** — newest day's code wins, else any older failure.
- **Change counts in the report are for committed departments only** — only they have history; all-France counts are rows/summary.
- **Sheets: separate fuel_source tab for attribution** — keeps row 1 = header on data tabs (filters/freeze keep working).
- **Report example lists capped at 200 (counts complete)** — keeps run JSON small with 36k rows.
- **actionlint not run this time** — installing the binary was refused by the session's safety check; YAML validated with Python, structure copied from the books job.
- **(Owner) Push = rebase on origin/main then push HEAD:main, 3 tries** — parallel books/fuel jobs; disjoint paths so rebases can't conflict.
- **Data commits only from runs on main** — pushing to main from a branch run would put untested branch code's output on main.
- **(Owner) Unpublished day = SKIPPED, warning only; red when newest data > 2 days old** — the 3-day retry covers late files; two missing days in a row is a real problem.
- **source_fresh failures are SKIPPED too** — a stale republication is "not really published", same as a late file.
- **source_fresh counts the Paris day, floor stays 5% every day** (2026-12-22) — fixes the cause, so no Sunday/holiday calendar or weekday median is needed: quietest real day seen 14%, republished file 0%.
- **robots.txt block = FAIL, not SKIPPED** — it's a rule change, retrying won't fix it.
- **Annotations written to stdout only in GitHub Actions (GITHUB_ACTIONS=true)** — workflow commands must be on stdout; logging stays the normal channel.
- **(Owner) Manifest at exactly `data/fuel/history/index.json`** — raw.githubusercontent.com can't list folders. Trade-off: `pd.read_parquet("data/fuel/history/")` now fails (pyarrow reads index.json too); documented recipe = glob `*.parquet` or read via the manifest. No code here used the folder read (one test did; updated). Alternative if ever needed: `_index.json` (pyarrow skips `_` files), but that changes the agreed path.
- **Manifest built from the folder, not from the run's result** — always exactly what's on disk, after PASS, FAIL, SKIPPED, back-fill or an up-to-date morning; never lists a missing day.
- **Manifest rows from Parquet footer metadata** — no data loaded, cheap even with years of files.
- **Manifest `generated_at` changes every run** — so it is a real daily rewrite (one small extra diff per day, ~4 KB).
- **(Owner) Source B and price alerts deferred, not cancelled** — revisit if client demand appears; price alerts have no written scope, so one must be written and approved first.
- **Test counts in README/marketing updated to 137** — factual numbers only.
- **Marketing numbers are dated, never "today's"** — 919 / 25,055 / 30/30 are from 2026-12-05 and the first 30 days; later runs include a SKIPPED row (2026-12-20, a false positive since fixed), so no "every run passed" claim.
- **919 and 25,055 always say "in the 5 stored departments"** — change counts exist only for committed departments; all-France is ~36,000 rows validated, not changes tracked.
- **Demo script doesn't claim what the dashboard shows** — it was never opened from a session; a tip says to check it before recording.

## Next
- **Merge the source_fresh fix before the daily run of 2026-12-23 at the latest** (ideally before the 12-22 one): 2026-12-20 is only retried while it is among the last 3 days. After that, set `catch_up_days` in config.yaml high enough to reach 12-20 for one run on main. Then check that `data/fuel/history/2026-12-20.parquet` exists.
- After 2026-12-25 and 2027-01-01, check the source_fresh share of those holidays (no Christmas data seen yet).
- **Paused.** Source A is live; Source B and price alerts are **Deferred: revisit if client demand appears**.
- Dashboard repo (don't touch from here): can now read fuel history via `data/fuel/history/index.json` (recipe in README fuel contract).
- Owner, optional: Upwork/Fiverr links (search `TODO: Upwork/Fiverr link`).
- Before any new work: read this file, merge origin/main, run `pytest -q`.
