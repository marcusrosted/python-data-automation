# Cleaning report

- Source file: `messy_orders.csv`
- Rows in: **325**
- Rows out: **300**
- Duplicate rows removed: **25**
- Values needing manual review: **79** (see `issues.csv`)

## What was fixed

| Fix | Count |
|---|---|
| phone numbers standardised | 240 |
| dates converted to YYYY-MM-DD | 238 |
| names standardised | 235 |
| amounts converted to numbers | 232 |
| cities standardised | 193 |
| e-mails standardised | 76 |

## Before / after examples

**names standardised**
- `  KARI   HANSEN ` -> `Kari Hansen`
- `MAJA NILSEN` -> `Maja Nilsen`
- `  Henrik   Karlsen ` -> `Henrik Karlsen`

**e-mails standardised**
- `KARI.HANSEN@EXAMPLE.COM` -> `kari.hansen@example.com`
- `maja.nilsen@gmial.com` -> `maja.nilsen@gmail.com`
- `  ANDERS.PEDERSEN@Example.com ` -> `anders.pedersen@example.com`

**cities standardised**
- ` Tromsø ` -> `Tromsø`
- `ålesund` -> `Ålesund`
- `TRONDHEIM` -> `Trondheim`

**dates converted to YYYY-MM-DD**
- `06.04.2026` -> `2026-04-06`
- `07.08.2026` -> `2026-08-07`
- `10.10.2026` -> `2026-10-10`

**amounts converted to numbers**
- `499,90` -> `499.90`
- `199,90` -> `199.90`
- `199,00` -> `199.00`

**phone numbers standardised**
- `004766619028` -> `+47 666 19 028`
- `516-64-429` -> `+47 516 64 429`
- `004763029550` -> `+47 630 29 550`

## Needs manual review

| Problem | Count |
|---|---|
| email missing | 23 |
| phone missing | 16 |
| order_date missing | 16 |
| email invalid format | 16 |
| amount missing | 8 |
