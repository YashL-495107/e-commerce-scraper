# LinkedIn post (case study)

---

**A scraper that works once is easy. One that you can trust every day is the actual job.**

I built a small daily price-and-stock tracker as a portfolio project. Here's what it took.

**Problem**
Teams that watch competitor prices usually start with a quick script. It runs fine for a while, then the site changes its layout and the script quietly returns empty or wrong values. Nobody notices until a decision has already been made on bad data.

**Approach**
• Python (httpx + selectolax). It scrapes about 300 products from a public practice catalogue (books.toscrape.com), checks robots.txt, sends at most 2 requests at a time and waits between them.
• It cleans every row into typed columns: prices become a decimal plus a currency code, and stock text becomes a status. Anything the site doesn't show stays empty instead of being guessed.
• It writes a quality report every run: rows scraped, rows dropped (with the reason), null rate per field, and flagged anomalies such as a price of 0 or a price jump over 50%.
• It compares each run with the last good run and lists price changes, sell-outs and restocks.
• The job fails loudly when something is off:
  – rows drop more than 30% below the recent average, or
  – key fields come back empty, which usually means the site changed. The error names the exact broken selector.
  When a run fails, the last good data is left untouched.
• It runs daily on GitHub Actions at no cost, with 137 tests that never touch the live site.

**Result**
• 300 rows a day, 300 clean, 0 dropped. A run takes about 4 minutes.
• The clean data lands in a Google Sheet every day automatically (link below), with a run log of every PASS or FAIL.
• Testing on Windows caught two real-world encoding bugs: "£" showing up as "Â£", and Excel misreading UTF-8 files that have no BOM. Both are fixed and covered by tests.
• The practice site never changes its prices, so I added a clearly labelled *simulated* replay mode to show what the change report looks like. Change detection is also proven by tests on hand-made snapshots.

AI helped me write a lot of this quickly. The part that took judgement was deciding what "correct" means, and making failures visible.

Live demo: Google Sheet updated daily → https://docs.google.com/spreadsheets/d/1GIk-iekEgdy5frjOGp4Mttmn1HGuIxXYijGKl3SCqFw/edit?gid=1372341159#gid=1372341159
Repo: https://github.com/YashL-495107/e-commerce-scraper
More of my work: https://github.com/YashL-495107

#Python #WebScraping #DataEngineering #DataQuality #Automation
