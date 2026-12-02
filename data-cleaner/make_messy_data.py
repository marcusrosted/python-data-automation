#!/usr/bin/env python3
"""
Generates a realistic, deliberately messy CSV of FICTIONAL orders, used to
demonstrate clean_data.py. All names, e-mails and phone numbers are made up.

    python make_messy_data.py          # writes messy_orders.csv
"""

import csv
import random
from datetime import date, timedelta

random.seed(42)  # same messy file every time

FIRST = ["Ola", "Kari", "Nora", "Jonas", "Emma", "Lars", "Ingrid", "Henrik",
         "Sofie", "Anders", "Maja", "Erik", "Thea", "Magnus", "Sara"]
LAST = ["Hansen", "Johansen", "Olsen", "Larsen", "Andersen", "Pedersen",
        "Nilsen", "Kristiansen", "Jensen", "Karlsen"]
CITIES = ["Oslo", "Bergen", "Trondheim", "Molde", "Stavanger", "Tromsø", "Ålesund"]
PRODUCTS = ["Laptop stand", "USB-C cable", "Desk lamp", "Notebook", "Headphones",
            "Webcam", "Keyboard"]


def messy_name(first, last):
    style = random.choice(["normal", "upper", "lower", "spaces", "reversed"])
    if style == "upper":
        return f"{first} {last}".upper()
    if style == "lower":
        return f"{first} {last}".lower()
    if style == "spaces":
        return f"  {first}   {last} "
    if style == "reversed":
        return f"{last}, {first}"
    return f"{first} {last}"


def messy_city(city):
    return random.choice([city, city.upper(), city.lower(), f" {city} ", city])


def messy_phone(n):
    style = random.choice(["plain", "plus", "spaced", "dashed", "00"])
    if style == "plus":
        return f"+47{n}"
    if style == "spaced":
        return f"+47 {str(n)[:3]} {str(n)[3:5]} {str(n)[5:]}"
    if style == "dashed":
        return f"{str(n)[:3]}-{str(n)[3:5]}-{str(n)[5:]}"
    if style == "00":
        return f"0047{n}"
    return str(n)


def messy_date(d):
    style = random.choice(["iso", "dmy", "dots", "text", "us"])
    if style == "dmy":
        return d.strftime("%d/%m/%Y")
    if style == "dots":
        return d.strftime("%d.%m.%Y")
    if style == "text":
        return d.strftime("%d %b %Y")
    if style == "us":
        return d.strftime("%m-%d-%Y") if d.day > 12 else d.strftime("%Y/%m/%d")
    return d.isoformat()


def messy_amount(x):
    style = random.choice(["plain", "comma", "kr", "thousands", "nok"])
    if style == "comma":
        return f"{x:.2f}".replace(".", ",")
    if style == "kr":
        return f"{x:.0f} kr"
    if style == "thousands":
        return f"{x:,.2f}".replace(",", " ").replace(".", ",")
    if style == "nok":
        return f"NOK {x:.2f}"
    return f"{x:.2f}"


def messy_email(first, last):
    base = f"{first}.{last}".lower().replace("ø", "o").replace("å", "a")
    r = random.random()
    if r < 0.08:
        return ""                              # missing
    if r < 0.14:
        return f"{base}@gmial.com"             # typo domain
    if r < 0.19:
        return f"{base}.example.com"           # missing @
    if r < 0.30:
        return f"  {base.upper()}@Example.com "  # case + spaces
    return f"{base}@example.com"


def main(rows=300):
    start = date(2026, 1, 1)
    out = []
    for i in range(rows):
        first, last = random.choice(FIRST), random.choice(LAST)
        phone = random.randint(40000000, 99999999)
        d = start + timedelta(days=random.randint(0, 330))
        amount = random.choice([199, 249, 349, 499, 899, 1299, 2499]) + random.choice([0, 0.5, 0.9])
        out.append({
            "order_id": 1000 + i,
            "customer_name": messy_name(first, last),
            "email": messy_email(first, last),
            "phone": messy_phone(phone) if random.random() > 0.07 else "",
            "city": messy_city(random.choice(CITIES)),
            "product": random.choice(PRODUCTS),
            "order_date": messy_date(d) if random.random() > 0.04 else "",
            "amount": messy_amount(amount) if random.random() > 0.03 else "",
        })

    # Add exact and near duplicates (same order entered twice)
    for row in random.sample(out, 25):
        dup = dict(row)
        if random.random() < 0.5:
            dup["customer_name"] = dup["customer_name"].upper()
            dup["email"] = dup["email"].strip().upper()
        out.append(dup)

    random.shuffle(out)
    with open("messy_orders.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0]))
        w.writeheader()
        w.writerows(out)
    print(f"Wrote messy_orders.csv with {len(out)} rows (incl. 25 duplicates)")


if __name__ == "__main__":
    main()
