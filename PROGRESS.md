# PROGRESS

## Done
- **Step 1 – target site chosen (by the owner):** `books.toscrape.com`, a public sandbox built specifically for scraping practice.
  - Owner checked its robots.txt and purpose before this session.
  - Re-checked from the cloud session on 2026-12-04: `https://books.toscrape.com/` returns 200 (reachable); `/robots.txt` returns 404, meaning the site publishes no crawl restrictions.
  - No login, no personal data (books: title, price, stock, rating, category).
- README stub created with the legal/ethics note recording the target choice.

## Decisions
- **Target = books.toscrape.com** — it explicitly invites scraping, so the portfolio carries zero legal ambiguity.
- **Demo replay mode is planned** — the sandbox's prices never change, so a clearly labelled SIMULATED mode will apply fake changes to a *copy* of real data to show what a diff looks like; simulated rows are labelled everywhere and never written to `data/`.
- **Change detection is proven by tests** using two hand-made fixture snapshots (day 1 vs day 2), not by waiting for the live site to change.

## Next
- Step 2: plan (file tree, libraries, build order) shown to owner — **waiting for OK before writing code.**
