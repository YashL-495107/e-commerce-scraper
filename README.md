# e-commerce-scraper

> Work in progress — portfolio sample 1: a daily e-commerce price & stock tracker with cleaning, validation and quality reports.

## Legal & ethics note

- **Target:** [books.toscrape.com](https://books.toscrape.com), a public sandbox catalogue built specifically for people to practise web scraping. It does not publish a `robots.txt` (the URL returns 404), so no paths are disallowed; the scraper is still rate-limited and polite.
- **Data used:** only public product information (title, price, stock, rating, category, URL). No login, no accounts, no personal data.
- **Simulated data:** because the sandbox's prices never change, this repo includes a *demo replay* mode that applies **simulated** price and stock changes to a copy of the data so the change-tracking output can be shown. Anything simulated is labelled `SIMULATED` / `is_simulated = true` wherever it appears and is never mixed into the real `data/` folder.
