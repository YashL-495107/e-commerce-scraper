# Sample 1 v2: real changing data + hard-site techniques

Read `CLAUDE.md`, `BRIEF.md`, `PROGRESS.md` and this file before doing anything. Sample 1 (books.toscrape.com) is finished and live. **Don't break it:** the daily job, the output contract, the Google Sheet and the dashboard (sample 3, which reads `data/` and `reports/` from `main`) must keep working exactly as they do now.

## Why v2 exists

A senior reviewer's criticism of v1:
1. books.toscrape.com is the "hello world" of scraping, and its prices never change, so change tracking only appears in simulated form.
2. It doesn't show the hard parts clients pay for: JavaScript-loaded content, hidden data feeds, token- and anti-bot-protected endpoints, rate limits, and scale.

v2 fixes both by adding two new sources to the same pipeline.

## Source A: real daily price changes, at scale (priority 1)

**Data:** Indian wholesale market ("mandi") daily commodity prices from AGMARKNET, published as open government data (Open Government License, India). Each record has a commodity, variety, market, district and state, plus min, max and modal price per quintal (INR) and an arrival date.

### Step A0: research only, then stop for my OK
- Find a **permitted, working** access route, and tell me which you recommend and why. Options:
  - a data.gov.in API (it probably needs a free API key);
  - official CSV downloads;
  - the agmarknet.gov.in pages.
- For each option, report:
  - its robots.txt and terms of use, quoting the relevant parts;
  - its rate limits;
  - whether it needs a key;
  - how fresh the data is (does it really update daily?);
  - how many rows a day you'd realistically get.
- If any domain is blocked from this session, name it and stop. Don't guess what a robots.txt or terms page says.
- Propose a **scope:** for example 10–20 commodities across all markets, enough for thousands of rows a day while staying polite.

### After my OK
- Add it as a new source in its **own outputs**: `data/mandi/` and `reports/mandi/`, never mixed with the books files.
- **Keep the same pipeline stages:** fetch → parse → clean → validate → quality gate → history → changes → report → run log.
- **Map it into a documented contract.** For example:
  - product_id = a hash of market + commodity + variety;
  - price = modal price, currency = INR, with the unit (per quintal) recorded in a column;
  - stock fields are N/A; never invent them.
- **Change tracking:** PRICE_CHANGE events, plus NEW and REMOVED market-commodity pairs.
- **Quality checks that fit this data:**
  - row-count gate;
  - required fields filled;
  - min ≤ modal ≤ max;
  - prices above 0;
  - day-over-day jumps flagged above a configurable % (commodities move more than books, so the threshold must be configurable);
  - a stale-data check (the source didn't publish today).
- **Run it daily from `daily.yml`, each source independent.** If the mandi source fails, the books job still runs and commits, and the reverse. Each source has its own exit code and report.
- **Secrets:** any API key goes in a GitHub secret and `.env`, never committed. The step skips cleanly if the secret is missing.
- **Google Sheet:** add a `mandi_latest` tab and a `mandi_changes` tab (optional, behind the same secrets).

## Source B: hard-site techniques on web-scraping.dev (priority 2)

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
3. **Source B plan**, then stop for my OK.
4. **Source B build.**
5. **README and marketing**, then the final report in the same format as before.

**Don't touch the dashboard repo.** If the dashboard needs a change to show mandi data, write me the exact request to paste into its own session.
