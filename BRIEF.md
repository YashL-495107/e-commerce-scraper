# Project brief: Sample 1, a production-grade e-commerce scraper with cleaning and a daily refresh

Read this whole brief before writing any code. It is your full context; you have no other memory of how we got here.

---

## 1. Who I am and why this exists

- I'm **Fool 2nd**, a 2nd-year B.Tech AI & Data Science student in Pune, India, and a solo developer. My usual stack is FastAPI, React, Supabase, Railway and Vercel.
- My laptop runs **Windows (PowerShell)**, so run instructions must work there. You run in a Linux cloud session, and CI runs on GitHub Actions (Ubuntu), so prefer cross-platform tools and use `pathlib` for every path.
- **Goal:** earn money from global freelance clients (Upwork, Fiverr, Contra, LinkedIn) by selling skilled data work.
- **The offer:** "Python data pipelines: web scraping, cleaning and structured delivery (CSV, Google Sheets or API)."
- **The pitch:** "AI does 80% of the work fast. I make sure the last 20% is right, and I keep it running." This repo must *prove* that last 20%: reliability, validation, error reports, scheduling and clean documentation.
- **This is portfolio sample 1 of 3.** A client should be able to open this repo and within 60 seconds think: *"This person can do my job reliably."* Optimise for that.
- **Sample 3 (a separate repo, built later) is a Streamlit dashboard that reads this repo's output.** So the output file paths and columns in section 5 are a contract: keep them stable and document them in the README.

**Client story:** "I track competitor prices and stock every day and deliver clean data to your sheet or API."

---

## 2. Step 1: choose the target site with me (no code yet)

- **Propose 2–3 candidate public sites.** For each, fetch and quote the relevant `robots.txt` rules and summarise its terms of service on scraping. Show me the findings and **wait for me to choose.**
- Rules: **public pages only, no login, no personal data, respect robots.txt and rate limits.**
- Sandboxes like `books.toscrape.com` or `webscraper.io/test-sites` are fine as a *secondary* demo, but I'd prefer one realistic catalog that permits scraping. If none is clearly allowed, use the sandbox and say so in the README.
- **Network check:** this session may have restricted internet access. If you can't reach a site, tell me exactly which domain failed so I can allow it in the environment settings. Don't guess what a robots.txt says.
- **Keep it small:** aim for a few hundred products. Data gets committed to the repo daily, so a bigger crawl would bloat it within weeks.

---

## 3. Step 2: show me a plan before coding

After I pick the site, show me a short plan with the file tree, the libraries and why, and the build order, then **wait for my OK.**

---

## 4. Build order (finish each phase before the next)

**Phase 1: core pipeline (MVP)**
- Scraper, data model, cleaning, validation and quality report, CSV output, CLI, tests.

**Phase 2: running every day**
- History and change tracking, Parquet output, the GitHub Actions daily cron, quality gates.

**Phase 3: proof and docs**
- Run the pipeline several times to build up history and a visible diff, then write `sample_output/`, the README and the `marketing/` folder.

**Phase 4: optional extras (only if phases 1–3 are solid)**
- Google Sheets export, SQLite or Supabase Postgres, the proxy hook.

Commit after each small working step, with clear commit messages.

---

## 5. Requirements

### Stack
- **Python 3.11+**, with `httpx` + `selectolax` (or BeautifulSoup) for static pages.
- Use **Playwright** only if the site truly needs JavaScript. Explain the choice in the README.

### Crawling
- Pagination, retries with exponential backoff, timeouts, polite delays and a configurable concurrency limit (default low, for example 2).
- An honest User-Agent that names the project and includes a contact placeholder.
- A **proxy setting as an optional config hook**, off by default.

### Data model (pydantic)
- Fields: product id, URL, title, brand, category, price, currency, original price, discount %, stock status, rating, review count, `scraped_at` (UTC).
- Use `None` for anything the site doesn't show; never invent values.

### Cleaning layer
- Normalise prices to decimals plus an ISO currency code.
- Parse stock text into an enum: `IN_STOCK`, `LOW_STOCK`, `OUT_OF_STOCK`, `UNKNOWN`.
- Trim and standardise text.
- Deduplicate on product id.
- Flag anomalies:
  - a price of 0 or below;
  - a price change of more than 50% since the previous run;
  - a required field missing.

### Validation and quality report (every run)
- Report:
  - rows scraped;
  - rows dropped, with the reason for each;
  - null rate per field;
  - duplicates removed;
  - anomalies found.
- Save it as `reports/run_<YYYY-MM-DD>.json`, plus a short Markdown summary and a copy at `reports/latest.json`.

### History and change tracking
- Append each run to the history.
- Compute price changes (old → new, % change) and stock events (went out of stock, back in stock) between consecutive runs.

### Output contract (sample 3 depends on these paths and columns)
| File | What it holds |
|---|---|
| `data/latest.csv` | the newest clean snapshot |
| `data/history.parquet` | all runs appended, with a `run_date` column |
| `data/changes_latest.csv` | price changes and stock events from the latest run |
| `reports/latest.json` | the quality report for the latest run |

Document these columns in the README.

### Optional exports (Phase 4)
- **Google Sheets:** a service account, with credentials only from env vars and never committed.
- **SQLite or Supabase Postgres.**

### Scheduling (GitHub Actions)
- **Run daily** on cron (also allow a manual `workflow_dispatch` trigger) and commit the new data and reports. The workflow needs `permissions: contents: write`.
- **Fail loudly** (red job, non-zero exit) if quality drops, for example rows fall more than 30% below the trailing average.
  - With fewer than 7 days of history, compare against however many runs exist.
  - On the very first run, check against a configurable minimum row count instead.
- **Selector health:** keep all selectors in one config file (`selectors.yaml` or similar). Add a health check that fails with a clear message naming the broken selectors when key fields come back empty for most rows, which signals that the site's layout changed.

### CLI
- `python -m scraper run --pages 5 --out data/`
- `--dry-run` fetches and parses but writes nothing and prints a summary.

### Tests (pytest)
- Parsers, tested against saved HTML fixtures in `tests/fixtures/`.
- Cleaners and validators.
- The quality-gate logic, including the first-run and short-history cases.
- Tests must not hit the live site.

---

## 6. Code and repo rules

- **Code quality:**
  - Type hints, small modules, and `logging` (not `print`).
  - Config through `.env` plus `config.yaml`.
  - Dependencies in `pyproject.toml` or `requirements.txt`; format and lint with `ruff`.
- **Secrets:** never commit keys. Provide `.env.example`, and add `.env`, credential files and large data to `.gitignore`.
- **Don't over-engineer.** No Docker, Kubernetes or microservices. Clean and reliable beats complex.
- **Explain any decision a beginner might not follow, briefly**, in the chat and in code comments where useful.

---

## 7. Definition of done

- [ ] Runs in GitHub Actions on a schedule, and I've confirmed it runs locally on Windows. Give me exact PowerShell commands for that.
- [ ] Several runs in history, with a visible diff of price changes and stock events.
- [ ] A quality report generated every run, and the quality gates tested.
- [ ] A README with these sections:
  - a one-line pitch;
  - a screenshot or GIF placeholder;
  - problem → solution;
  - an architecture diagram (Mermaid);
  - how to run it, with Windows PowerShell commands;
  - the output contract;
  - a sample output table;
  - "what this costs a client / how I'd adapt it to your site";
  - a legal and ethics note on what data is used and that it is public;
  - "Hire me for this", with a link placeholder.
- [ ] A `sample_output/` folder with a small CSV and one quality report.
- [ ] A `marketing/` folder (section 8).

---

## 8. Marketing files (write into `marketing/` when done)

1. **`upwork_portfolio.md`:** a title, a 2–3 line description and skill tags.
2. **`fiverr_gig.md`:**
   - a title;
   - three packages (basic, standard and premium) with what each includes;
   - a short description;
   - 3 FAQs.

   Suggest price ranges but leave the final prices for me.
3. **`linkedin_post.md`:** a short case study in problem, approach, result form, with no hype.
4. **`demo_script.md`:** a 60-second demo video script listing what to show on screen, step by step.

---

## 9. Final report (exact format; I paste it into my planning chat)

```
SAMPLE: 1 — <name>
REPO: <url>
LIVE DEMO: n/a
WHAT IT DOES: <2 lines>
STACK: <libs/services>
KEY NUMBERS: <rows scraped/run, quality pass rate, runtime, etc.>
WHAT'S SOLID: <bullets>
KNOWN LIMITS: <bullets, honest>
TIME SPENT: <approx>
MARKETING FILES: <list>
OUTPUT CONTRACT FOR SAMPLE 3: <file paths + key columns>
NEXT SUGGESTED IMPROVEMENT: <1–2 bullets>
```
