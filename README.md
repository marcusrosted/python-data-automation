# Python Data Automation

Two small, dependency-free Python tools for everyday data work. Both use only
the Python standard library (nothing to install) and come with sample output
you can open straight away.

> These are **demo projects** built on a practice website and on fictional
> data, to show how I approach typical data tasks. They are not client work.

## Projects

### [Price Monitor](price-monitor/)
Scrapes product prices from a web shop, keeps a history in CSV and reports
which prices changed since the last run.

- Scrapes all 50 pages / 1,000 products of a scraping sandbox site
- Polite request rate, retries on network errors, clear error messages
- Outputs: price history, latest snapshot, and a price-change report
- [See the sample output](price-monitor/sample_output/)

### [Data Cleaner](data-cleaner/)
Turns a messy spreadsheet export into a clean, consistent file and explains
exactly what was changed.

- Standardises names, e-mails, phone numbers, cities, dates and amounts
- Removes duplicate rows
- Never guesses: unfixable values go to a separate `issues.csv` for review
- Result on the demo file: 325 rows in, 300 rows out, 25 duplicates removed
- [See the sample output](data-cleaner/sample_output/)

## Running them

Requires Python 3.9+.

```bash
# Price monitor
cd price-monitor
python price_monitor.py --pages 3

# Data cleaner
cd data-cleaner
python clean_data.py messy_orders.csv
```

Each folder has its own README with details, rules and customisation notes.

## What I can adapt for you

Scraping other websites, extra data fields, Excel output, e-mail alerts,
scheduled runs, and cleaning rules tailored to your own spreadsheets.
