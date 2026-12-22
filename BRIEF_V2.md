# Sample 1 v2: real changing data + hard-site techniques

Read `CLAUDE.md`, `BRIEF.md`, `PROGRESS.md` and this file before doing anything. Sample 1 (books.toscrape.com) is finished and live. **Don't break it:** the daily job, the output contract, the Google Sheet and the dashboard (sample 3, which reads `data/` and `reports/` from `main`) must keep working exactly as they do now.

## Why v2 exists

A senior reviewer's criticism of v1:
1. books.toscrape.com is the "hello world" of scraping, and its prices never change, so change tracking only appears in simulated form.
2. It doesn't show the hard parts clients pay for: JavaScript-loaded content, hidden data feeds, token- and anti-bot-protected endpoints, rate limits, and scale.

v2 fixes both by adding two new sources to the same pipeline.

## Source A: real daily price changes, at scale (priority 1)

**Data:** French fuel prices, official open data from the Ministère de l'Économie (DGCCRF, "Prix des carburants" system), under the **Licence Ouverte / Open Licence v2.0 (Etalab)**. About 9,800–9,950 stations and 6 fuels (Gazole, SP95, SP98, E10, E85, GPLc): roughly **33,300 station + fuel prices**, plus fuel shortages (ruptures) and station closures. The official open data has **no station names or brands**: the publisher excludes them on purpose (official FAQ, question 5).

> **Replaced (2026-12-06):** the first Source A was Indian mandi prices (AGMARKNET / data.gov.in). It was dropped because those sites refuse non-Indian cloud IPs, so GitHub Actions couldn't run it daily. See PROGRESS.md.

### Step A0: research only, then stop for my OK
- Compare the official access routes and recommend one: the **Opendatasoft API/export** on data.economie.gouv.fr (dataset `prix-des-carburants-en-france-flux-instantane-v2`) vs the **official ZIP/XML feeds** on donnees.roulez-eco.fr (`instantane`, `instantane_ruptures`, `jour`, `jour/AAAAMMJJ`, `annee`).
- **Official data only:** never scrape station names or anything else from prix-carburants.gouv.fr pages.
- For each route, report and quote:
  - the licence, terms and robots.txt rules;
  - the rate limits;
  - freshness and the real row count per day.
- Propose the contract mapping and a daily scope that keeps the repo small.
- Add a tiny `workflow_dispatch` **reachability check** (`.github/workflows/reachability.yml`) that fetches the chosen endpoint from GitHub Actions and prints status + byte count. This proves Actions can reach it before anything is built.
- If any domain is blocked from this session, name it. Don't guess.

### Proposed in A0 (awaiting OK; see PROGRESS.md for the evidence)
- **Route:** `https://donnees.roulez-eco.fr/opendata/jour/<yesterday AAAAMMJJ>`, the official daily file, one ZIP of about 1.1 MB per day.
- **Contract mapping:**
  - `product_id` = `<station_id>-<fuel>`;
  - `price` = price per litre, `currency` = EUR, `unit` = litre;
  - `category` = fuel;
  - `brand` and `title` = None (not published);
  - department code from the postcode, plus department and region names from a small committed lookup table;
  - a temporary shortage → `OUT_OF_STOCK` (price None), which gives OUT_OF_STOCK / BACK_IN_STOCK events;
  - a definitive shortage = fuel no longer sold → REMOVED.
- **Scope:** validate all of France every day (~33k rows: gates, nulls, anomalies). Commit detailed rows only for a configurable list of departments (proposed 13, 31, 33, 59, 69 = ~4,000 rows/day), plus a small national summary per department + fuel.

### After my OK
- Add it as a new source in its **own outputs**: `data/fuel/` and `reports/fuel/`, never mixed with the books files.
- **Keep the same pipeline stages:** fetch → parse → clean → validate → quality gate → history → changes → report → run log.
- **Map it into the documented contract above.** Stock fields come only from the published shortages; never invent them.
- **Change tracking:**
  - PRICE_CHANGE events;
  - OUT_OF_STOCK / BACK_IN_STOCK events from shortages;
  - NEW and REMOVED station + fuel pairs.
- **Quality checks that fit this data:**
  - row-count gate;
  - required fields filled;
  - prices above 0 and within a plausible range per litre;
  - day-over-day jumps flagged above a configurable %;
  - a stale-data check (the feed's file date isn't yesterday, or almost no prices were updated).
- **Run it daily from `daily.yml`, each source independent.** If the fuel source fails, the books job still runs and commits, and the reverse. Each source has its own exit code and report.
- **No API key is needed** for the recommended route. If a later route needs one, it goes in a GitHub secret and `.env`, never committed, and the step skips cleanly without it.
- **Google Sheet:** add a `fuel_latest` tab and a `fuel_changes` tab (optional, behind the same secrets).

## Source B: hard-site techniques on web-scraping.dev (priority 2)

> **Deferred: revisit if client demand appears.** (Owner decision, 2026-12-06.) Not cancelled: the plan below stays as written, but nothing is built until a client need appears.

web-scraping.dev is Scrapfly's test site, built for practising advanced scraping. Pick **4–5 scenarios** that show distinct skills, and for each one show the technique and explain it in the README:
- **Hidden web data:** read the JSON embedded in `/product/1` instead of parsing visible HTML.
- **Background API:** call the GraphQL endpoint behind `/reviews` directly, and compare its speed with clicking "Load more" in a browser.
- **Endless scroll with a secret token:** `/testimonials` via its background request, including the `X-Secret-Token` header.
- **JavaScript-only content:** `/js-links`, using Playwright. Explain when a real browser is truly needed and when it isn't.
- **Rate limit:** `/rate-limited`, honouring `Retry-After`.
- **Optional:** `/antibot/easy`, only because this is a test site built for it. The README must say we only do this with a site owner's permission.

### Rules for source B
- Respect `/robots-disallowed` and `Crawl-delay`, and prove it with a test.
- This source is a **demo of techniques**: run it on demand (`python -m scraper demo-hard-site`), not daily.
- **Add a README section, "Hard sites: techniques"**, with a table showing each scenario, the technique used, why it matters to a client, and a measured result such as time per item for browser vs API.

## README and positioning
- **Lead with the real-data source.** Live, changing, real prices go first. Books becomes "the original sandbox demo".
- **Add an ethics stance in one short paragraph:** "I don't scrape sites whose terms forbid it. Real changing data comes from an openly licensed source; hard-site techniques are shown on a test site built for that."
- **Update `marketing/`** with the new numbers. Don't inflate them.

## Order and stop points
1. **A0 research**, then stop for my OK.
2. **Source A, phase by phase.** Stop after it runs green on `main` for one real daily run, and show me a real PRICE_CHANGE count.
3. ~~**Source B plan**, then stop for my OK.~~ **Deferred: revisit if client demand appears.**
4. ~~**Source B build.**~~ **Deferred: revisit if client demand appears.**
5. **README and marketing**, then the final report in the same format as before.

## Deferred items (owner decision, 2026-12-06)

These are deferred, not cancelled. **Don't build them** unless the owner reopens them.

| Item | Status |
|---|---|
| Source B: hard-site techniques on web-scraping.dev (`demo-hard-site`, "Hard sites: techniques" README section) | **Deferred: revisit if client demand appears.** |
| Price alerts | **Deferred: revisit if client demand appears.** Raised by the owner; no scope has been written yet, so write one and get the owner's OK before building anything. |

**Don't touch the dashboard repo.** If the dashboard needs a change to show fuel data, write me the exact request to paste into its own session.
