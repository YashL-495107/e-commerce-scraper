# LinkedIn post (case study)

---

**Tracking real price changes every day is mostly about the checks, not the download.**

I built a daily price-tracking pipeline on real, openly licensed data. Here's what it took.

**Problem**
Teams that watch prices usually start with a quick script. It works for a while, then the source changes its format or publishes late, and the script quietly saves empty or wrong values. Nobody notices until a decision has been made on bad data.

**Approach**
• Source: the French government's official daily fuel-price file (Licence Ouverte), with about 36,000 station + fuel prices across France. One download a day, no scraping of web pages, and robots.txt checked on every run.
• Every row is cleaned into typed columns: price per litre, currency, stock status (a fuel shortage becomes "out of stock"), department and region. Anything the source doesn't publish, such as station names, stays empty instead of being guessed.
• Every run is checked before anything is saved:
  – the file for that day was really published, and is fresh;
  – prices are plausible;
  – required fields are filled;
  – the row count is in line with recent days.
• A missing or stale daily file is marked SKIPPED and retried the next morning. A failed check leaves the last good data untouched.
• Each run is compared with the previous one: price changes, shortages, restocks, and new or removed station + fuel pairs.
• It runs daily on GitHub Actions at no cost, with 137 tests that never touch the network.

**Result**
• About 36,000 rows validated every day, all of France.
• 919 real price changes on 2026-12-05 in the 5 departments it stores, and 25,055 over its first 30 days.
• Those first 30 days: 30 runs, all PASS.
• The data lands in a Google Sheet and a live dashboard every day.
• The repo also keeps my original sandbox demo (books.toscrape.com). That site's prices never change, so its change report is a clearly labelled *simulated* replay.

AI helped me write a lot of this quickly. The part that took judgement was deciding what "correct" means, and making failures visible.

Live dashboard: https://ecommerce-price-dashboard.streamlit.app/
Live demo: Google Sheet updated daily → https://docs.google.com/spreadsheets/d/1GIk-iekEgdy5frjOGp4Mttmn1HGuIxXYijGKl3SCqFw/edit?gid=1372341159#gid=1372341159
Repo: https://github.com/YashL-495107/e-commerce-scraper
More of my work: https://github.com/YashL-495107

#Python #DataEngineering #OpenData #DataQuality #Automation
