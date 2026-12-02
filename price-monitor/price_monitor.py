#!/usr/bin/env python3
"""
Price Monitor - scrapes product prices, keeps a history, and reports changes.

Demo target: https://books.toscrape.com (a sandbox site built for practising
web scraping). Point it at another site by changing the parser in
`parse_listing_page` and the START_URL.

Uses only the Python standard library - nothing to install.

Usage:
    python price_monitor.py                 # scrape every page
    python price_monitor.py --pages 3       # scrape only the first 3 pages
    python price_monitor.py --out my_output # choose the output folder

Outputs (in the output folder):
    price_history.csv   one row per product per run (grows over time)
    latest_prices.csv   the most recent snapshot
    price_changes.csv   products whose price changed since the previous run
    snapshot.json       internal state used to detect changes on the next run
"""

import argparse
import csv
import json
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin

START_URL = "https://books.toscrape.com/catalogue/page-1.html"
USER_AGENT = "price-monitor-portfolio-demo/1.0 (polite scraper; low request rate)"
REQUEST_DELAY_SECONDS = 0.5   # be polite: pause between requests
MAX_RETRIES = 3

RATING_WORDS = {"One": 1, "Two": 2, "Three": 3, "Four": 4, "Five": 5}


# --------------------------------------------------------------------------
# Fetching
# --------------------------------------------------------------------------
def fetch(url: str) -> str:
    """Download a page as text, with a few retries on temporary errors."""
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    last_error = None
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            with urllib.request.urlopen(request, timeout=20) as response:
                return response.read().decode("utf-8", errors="replace")
        except (urllib.error.URLError, TimeoutError) as error:
            last_error = error
            time.sleep(attempt)  # simple back-off: 1s, 2s, 3s
    raise RuntimeError(f"Could not fetch {url}: {last_error}")


# --------------------------------------------------------------------------
# Parsing
# --------------------------------------------------------------------------
class ListingParser(HTMLParser):
    """Extracts products and the 'next page' link from one listing page."""

    def __init__(self, base_url: str):
        super().__init__()
        self.base_url = base_url
        self.products = []
        self.next_url = None
        self._current = None
        self._capture = None   # which text field we are currently reading
        self._in_next = False

    @staticmethod
    def _classes(attrs):
        return (dict(attrs).get("class") or "").split()

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        classes = self._classes(attrs)

        if tag == "article" and "product_pod" in classes:
            self._current = {"title": "", "price": "", "availability": "",
                             "rating": "", "url": ""}
        elif self._current is not None:
            if tag == "a" and attributes.get("title") and not self._current["title"]:
                self._current["title"] = attributes["title"]
                self._current["url"] = urljoin(self.base_url, attributes.get("href", ""))
            elif tag == "p" and "price_color" in classes:
                self._capture = "price"
            elif tag == "p" and "availability" in classes:
                self._capture = "availability"
            elif tag == "p" and "star-rating" in classes:
                word = next((c for c in classes if c in RATING_WORDS), "")
                self._current["rating"] = RATING_WORDS.get(word, "")

        if tag == "li" and "next" in classes:
            self._in_next = True
        elif tag == "a" and self._in_next:
            self.next_url = urljoin(self.base_url, attributes.get("href", ""))

    def handle_endtag(self, tag):
        if tag == "p":
            self._capture = None
        elif tag == "li":
            self._in_next = False
        elif tag == "article" and self._current is not None:
            if self._current["title"]:
                self.products.append(self._current)
            self._current = None

    def handle_data(self, data):
        if self._current is not None and self._capture:
            self._current[self._capture] += data


def parse_price(raw: str) -> float:
    """Turn '£51.77' (or '51,77 kr') into 51.77. Returns NaN-safe 0.0 on failure."""
    cleaned = "".join(ch for ch in raw if ch.isdigit() or ch in ".,")
    cleaned = cleaned.replace(",", ".")
    try:
        return round(float(cleaned), 2)
    except ValueError:
        return 0.0


def parse_listing_page(html: str, page_url: str):
    parser = ListingParser(page_url)
    parser.feed(html)
    products = []
    for item in parser.products:
        products.append({
            "title": item["title"].strip(),
            "price": parse_price(item["price"]),
            "availability": " ".join(item["availability"].split()),
            "rating": item["rating"],
            "url": item["url"],
        })
    return products, parser.next_url


def scrape(max_pages=None):
    url, page_number, products = START_URL, 0, []
    while url:
        page_number += 1
        html = fetch(url)
        page_products, url = parse_listing_page(html, url)
        products.extend(page_products)
        print(f"  page {page_number}: {len(page_products)} products "
              f"(total {len(products)})")
        if max_pages and page_number >= max_pages:
            break
        if url:
            time.sleep(REQUEST_DELAY_SECONDS)
    return products


# --------------------------------------------------------------------------
# Storing results and detecting changes
# --------------------------------------------------------------------------
FIELDS = ["scraped_at", "title", "price", "availability", "rating", "url"]


def write_csv(path: Path, rows, fieldnames, append=False):
    new_file = not path.exists() or not append
    mode = "a" if append else "w"
    # utf-8-sig so Excel opens special characters correctly
    with path.open(mode, newline="", encoding="utf-8-sig" if new_file else "utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        if new_file:
            writer.writeheader()
        writer.writerows(rows)


def detect_changes(previous: dict, current_rows):
    """Compare this run with the previous snapshot (keyed by product URL)."""
    changes = []
    for row in current_rows:
        old = previous.get(row["url"])
        if old is None:
            continue  # new product, no price to compare
        if abs(old["price"] - row["price"]) > 0.001:
            diff = round(row["price"] - old["price"], 2)
            pct = round(diff / old["price"] * 100, 1) if old["price"] else 0.0
            changes.append({
                "title": row["title"],
                "old_price": old["price"],
                "new_price": row["price"],
                "change": diff,
                "change_percent": pct,
                "direction": "DOWN" if diff < 0 else "UP",
                "url": row["url"],
            })
    return sorted(changes, key=lambda c: c["change_percent"])


def main():
    ap = argparse.ArgumentParser(description="Scrape prices and report changes.")
    ap.add_argument("--pages", type=int, default=None,
                    help="only scrape this many listing pages (default: all)")
    ap.add_argument("--out", default="output", help="output folder (default: output)")
    args = ap.parse_args()

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    snapshot_path = out / "snapshot.json"

    print("Scraping ...")
    try:
        products = scrape(args.pages)
    except RuntimeError as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1
    if not products:
        print("No products found - the page layout may have changed.", file=sys.stderr)
        return 1

    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    rows = [{"scraped_at": now, **p} for p in products]

    previous = {}
    if snapshot_path.exists():
        previous = json.loads(snapshot_path.read_text(encoding="utf-8"))

    changes = detect_changes(previous, rows)

    write_csv(out / "price_history.csv", rows, FIELDS, append=True)
    write_csv(out / "latest_prices.csv", rows, FIELDS)
    change_fields = ["title", "old_price", "new_price", "change",
                     "change_percent", "direction", "url"]
    write_csv(out / "price_changes.csv", changes, change_fields)
    snapshot_path.write_text(
        json.dumps({r["url"]: {"title": r["title"], "price": r["price"]} for r in rows},
                   indent=1),
        encoding="utf-8")

    print(f"\nDone. {len(rows)} products saved to {out}/")
    if not previous:
        print("First run: no earlier data to compare. Run again later to see changes.")
    elif changes:
        print(f"{len(changes)} price change(s) since the last run:")
        for c in changes[:10]:
            print(f"  {c['direction']:>4}  {c['old_price']:.2f} -> {c['new_price']:.2f}"
                  f"  ({c['change_percent']:+.1f}%)  {c['title'][:50]}")
        if len(changes) > 10:
            print(f"  ... and {len(changes) - 10} more (see price_changes.csv)")
    else:
        print("No price changes since the last run.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
