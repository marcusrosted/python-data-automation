#!/usr/bin/env python3
"""
Data Cleaner - turns a messy orders CSV into a clean, consistent one and tells
you exactly what was changed.

Uses only the Python standard library - nothing to install.

Usage:
    python clean_data.py messy_orders.csv
    python clean_data.py messy_orders.csv --out cleaned

Outputs (in the output folder):
    clean_orders.csv     cleaned data, one row per order
    issues.csv           values that could not be fixed automatically (need a human)
    cleaning_report.md   summary of every kind of fix, with before/after examples

Rules applied (see README for details):
    names     trim, collapse spaces, "Last, First" -> "First Last", Proper Case
    e-mail    trim, lower-case, fix common domain typos, flag invalid/missing
    phone     Norwegian numbers -> "+47 XXX XX XXX"; flag anything else
    city      trim, Proper Case
    date      many formats -> ISO "YYYY-MM-DD" (slash dates are read day-first)
    amount    "1 299,50", "NOK 199.00", "249 kr" -> 1299.50 / 199.00 / 249.00
    duplicates  same order_id appearing more than once -> keep the first
"""

import argparse
import csv
import re
import sys
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

DOMAIN_FIXES = {
    "gmial.com": "gmail.com", "gmai.com": "gmail.com", "gmail.co": "gmail.com",
    "hotmial.com": "hotmail.com", "outlok.com": "outlook.com",
}
EMAIL_RE = re.compile(r"^[a-z0-9._%+-]+@[a-z0-9-]+(\.[a-z0-9-]+)+$")


class Fixes:
    """Collects counts, before/after examples and unfixable issues."""

    def __init__(self):
        self.counts = Counter()
        self.examples = defaultdict(list)
        self.issues = []

    def changed(self, kind, before, after):
        if before != after:
            self.counts[kind] += 1
            if len(self.examples[kind]) < 3:
                self.examples[kind].append((before, after))

    def issue(self, order_id, field, value, problem):
        self.counts[f"issue: {field} {problem}"] += 1
        self.issues.append({"order_id": order_id, "field": field,
                            "original_value": value, "problem": problem})


def clean_name(raw):
    name = " ".join(raw.split())
    if "," in name:                                   # "Hansen, Ola"
        last, _, first = name.partition(",")
        name = f"{first.strip()} {last.strip()}"
    return name.title()


def clean_email(raw):
    """Returns (email, problem). problem is None when the e-mail is usable."""
    email = raw.strip().lower()
    if not email:
        return "", "missing"
    local, at, domain = email.partition("@")
    if at and domain in DOMAIN_FIXES:
        email = f"{local}@{DOMAIN_FIXES[domain]}"
    if not EMAIL_RE.match(email):
        return "", "invalid format"
    return email, None


def clean_phone(raw):
    """Returns (formatted_phone, problem)."""
    digits = re.sub(r"\D", "", raw)
    if not digits:
        return "", "missing"
    if digits.startswith("0047"):
        digits = digits[4:]
    elif digits.startswith("47") and len(digits) == 10:
        digits = digits[2:]
    if len(digits) != 8:
        return "", "not an 8-digit Norwegian number"
    return f"+47 {digits[:3]} {digits[3:5]} {digits[5:]}", None


def clean_city(raw):
    return " ".join(raw.split()).title()


def clean_date(raw):
    """Returns (iso_date, problem). Slash dates are assumed day-first."""
    text = raw.strip()
    if not text:
        return "", "missing"
    patterns = []
    if re.match(r"^\d{4}-\d{2}-\d{2}$", text):
        patterns = ["%Y-%m-%d"]
    elif re.match(r"^\d{4}/\d{2}/\d{2}$", text):
        patterns = ["%Y/%m/%d"]
    elif re.match(r"^\d{2}-\d{2}-\d{4}$", text):
        patterns = ["%m-%d-%Y"]          # dashes with year last = US style
    elif re.match(r"^\d{2}/\d{2}/\d{4}$", text):
        patterns = ["%d/%m/%Y"]          # slashes = day first (Norwegian)
    elif re.match(r"^\d{2}\.\d{2}\.\d{4}$", text):
        patterns = ["%d.%m.%Y"]
    elif re.match(r"^\d{1,2} [A-Za-z]{3} \d{4}$", text):
        patterns = ["%d %b %Y"]
    for pattern in patterns:
        try:
            return datetime.strptime(text, pattern).date().isoformat(), None
        except ValueError:
            pass
    return "", "unrecognised date format"


def clean_amount(raw):
    """Returns (amount_as_float, problem)."""
    text = raw.strip()
    if not text:
        return None, "missing"
    text = re.sub(r"(?i)nok|kr|,-", "", text)
    text = text.replace(" ", "").replace(" ", "")
    if "," in text and "." in text:      # 1,299.50 -> thousands comma
        text = text.replace(",", "")
    else:
        text = text.replace(",", ".")
    try:
        return round(float(text), 2), None
    except ValueError:
        return None, "not a number"


def clean_rows(rows, fixes):
    seen, cleaned = set(), []
    duplicates = 0
    for row in rows:
        order_id = row["order_id"].strip()
        if order_id in seen:
            duplicates += 1
            continue
        seen.add(order_id)

        name = clean_name(row["customer_name"])
        fixes.changed("names standardised", row["customer_name"], name)

        email, problem = clean_email(row["email"])
        if problem:
            fixes.issue(order_id, "email", row["email"], problem)
        else:
            fixes.changed("e-mails standardised", row["email"], email)

        phone, problem = clean_phone(row["phone"])
        if problem:
            fixes.issue(order_id, "phone", row["phone"], problem)
        else:
            fixes.changed("phone numbers standardised", row["phone"], phone)

        city = clean_city(row["city"])
        fixes.changed("cities standardised", row["city"], city)

        order_date, problem = clean_date(row["order_date"])
        if problem:
            fixes.issue(order_id, "order_date", row["order_date"], problem)
        else:
            fixes.changed("dates converted to YYYY-MM-DD", row["order_date"], order_date)

        amount, problem = clean_amount(row["amount"])
        if problem:
            fixes.issue(order_id, "amount", row["amount"], problem)
        else:
            fixes.changed("amounts converted to numbers", row["amount"], f"{amount:.2f}")

        cleaned.append({
            "order_id": order_id, "customer_name": name, "email": email,
            "phone": phone, "city": city, "product": row["product"].strip(),
            "order_date": order_date,
            "amount": "" if amount is None else f"{amount:.2f}",
        })
    fixes.counts["duplicate rows removed"] = duplicates
    return cleaned


def write_csv(path, rows, fields):
    with path.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def write_report(path, source, rows_in, rows_out, fixes):
    lines = [
        "# Cleaning report", "",
        f"- Source file: `{source}`",
        f"- Rows in: **{rows_in}**",
        f"- Rows out: **{rows_out}**",
        f"- Duplicate rows removed: **{fixes.counts['duplicate rows removed']}**",
        f"- Values needing manual review: **{len(fixes.issues)}** (see `issues.csv`)",
        "", "## What was fixed", "",
        "| Fix | Count |", "|---|---|",
    ]
    for kind, count in fixes.counts.most_common():
        if not kind.startswith("issue:") and kind != "duplicate rows removed":
            lines.append(f"| {kind} | {count} |")
    lines += ["", "## Before / after examples", ""]
    for kind, examples in fixes.examples.items():
        lines.append(f"**{kind}**")
        for before, after in examples:
            lines.append(f"- `{before}` -> `{after}`")
        lines.append("")
    lines += ["## Needs manual review", "", "| Problem | Count |", "|---|---|"]
    for kind, count in fixes.counts.most_common():
        if kind.startswith("issue:"):
            lines.append(f"| {kind[7:]} | {count} |")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main():
    ap = argparse.ArgumentParser(description="Clean a messy orders CSV.")
    ap.add_argument("input", help="path to the messy CSV file")
    ap.add_argument("--out", default="cleaned", help="output folder (default: cleaned)")
    args = ap.parse_args()

    source = Path(args.input)
    if not source.exists():
        print(f"ERROR: file not found: {source}", file=sys.stderr)
        return 1
    with source.open(newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    required = {"order_id", "customer_name", "email", "phone", "city",
                "product", "order_date", "amount"}
    missing = required - set(rows[0].keys() if rows else [])
    if missing:
        print(f"ERROR: missing columns: {', '.join(sorted(missing))}", file=sys.stderr)
        return 1

    fixes = Fixes()
    cleaned = clean_rows(rows, fixes)

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    write_csv(out / "clean_orders.csv", cleaned, list(cleaned[0].keys()))
    write_csv(out / "issues.csv", fixes.issues,
              ["order_id", "field", "original_value", "problem"])
    write_report(out / "cleaning_report.md", source.name, len(rows), len(cleaned), fixes)

    print(f"Read {len(rows)} rows -> wrote {len(cleaned)} clean rows to {out}/")
    print(f"Removed {fixes.counts['duplicate rows removed']} duplicates; "
          f"{len(fixes.issues)} values need manual review (issues.csv).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
