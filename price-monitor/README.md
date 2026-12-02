# Price Monitor (Python)

A small, dependency-free Python tool that scrapes product prices from a web
shop, keeps a history in CSV, and tells you which prices changed since the
last run.

**Demo target:** [books.toscrape.com](https://books.toscrape.com), a sandbox
site made for practising web scraping (1,000 products across 50 pages).

## What you get

| File | Contents |
|---|---|
| `price_history.csv` | One row per product per run. Grows over time, so you can chart trends. |
| `latest_prices.csv` | The most recent snapshot (title, price, availability, rating, URL). |
| `price_changes.csv` | Products whose price changed since the previous run, sorted by % change, with UP/DOWN direction. |

CSV files open directly in Excel or Google Sheets.

## How to run

Requires Python 3.9+. **No packages to install.**

```bash
python price_monitor.py              # scrape all pages
python price_monitor.py --pages 3    # quick test: first 3 pages only
python price_monitor.py --out data   # choose the output folder
```

Run it again later (or schedule it daily with Windows Task Scheduler or cron)
and `price_changes.csv` shows what moved.

Example console output:

```
Done. 1000 products saved to sample_output/
3 price change(s) since the last run:
  DOWN  21.43 -> 17.93  (-16.3%)  The Coming Woman: A Novel Based on the Life of the
  DOWN  59.77 -> 51.77  (-13.4%)  A Light in the Attic
    UP  33.07 -> 37.32  (+12.9%)  How Music Works
```

## Notes on the sample output

`sample_output/` was produced by two real full runs. The demo site never
changes its prices, so for the second run I deliberately altered three prices
in the stored snapshot to show how change detection works. The scraped data
itself is unmodified.

## How it works

- Fetches each listing page with a polite delay (0.5 s) and a descriptive
  User-Agent, with automatic retries on temporary network errors.
- Parses the HTML with Python's built-in `html.parser` (title, price,
  availability, star rating, product URL, and the "next page" link).
- Compares each product's price with the previous run, keyed by product URL.
- Exits with an error message instead of silently writing empty files if the
  site is unreachable or its layout changes.

## Adapting it to your shop or site

Only two places need to change: `START_URL` and the selectors in
`ListingParser` (which HTML tags/classes hold the title and price). Typical
customisations I can do: other websites, extra fields (SKU, stock count,
discounts), Excel output with charts, e-mail alerts when a price drops below
a target, and scheduled runs.

## Responsible scraping

Check a site's terms of service and `robots.txt` before scraping it, keep the
request rate low, and avoid collecting personal data.
