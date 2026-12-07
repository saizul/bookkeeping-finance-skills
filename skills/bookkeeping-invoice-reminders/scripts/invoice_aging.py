#!/usr/bin/env python3
"""Accounts-receivable aging and payment-reminder stages from an invoices CSV. Offline, read-only.

Columns (case-insensitive, common synonyms accepted): number, client, issue_date, due_date,
amount, currency (default BDT), paid_amount (default 0). Dates are ISO or day-first
(03/04/2026 = 3 April) unless --monthfirst.

Buckets: current (not yet due), 1-30, 31-60, 61-90, 90+ days overdue.
Reminder stage: upcoming (due within --upcoming days), friendly (1 to firm-1 days overdue),
firm (firm to final-1), final (final days or more), none.

Exit codes: 0 = nothing overdue, 1 = overdue invoices found, 2 = error.
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import re
import sys
from decimal import Decimal, InvalidOperation
from pathlib import Path

BN_DIGITS = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")
ALIASES = {
    "number": ["number", "invoice", "invoice no", "invoice number", "inv no", "invoice #", "no"],
    "client": ["client", "customer", "client name", "customer name", "bill to"],
    "issue_date": ["issue_date", "issue date", "invoice date", "date", "issued"],
    "due_date": ["due_date", "due date", "due", "payment due"],
    "amount": ["amount", "total", "invoice amount", "amount due", "grand total"],
    "currency": ["currency", "cur"],
    "paid_amount": ["paid_amount", "paid amount", "paid", "amount paid", "received"],
}
BUCKETS = ["current", "1-30", "31-60", "61-90", "90+"]


def norm(h: str) -> str:
    return re.sub(r"\s+", " ", (h or "").replace("﻿", "").strip().lower().replace("_", " "))


def parse_amount(value: str) -> Decimal:
    s = (value or "").translate(BN_DIGITS)
    s = re.sub(r"(?i)bdt|tk\.?|taka|৳|usd|\$|,|\s", "", s)
    if not s:
        return Decimal(0)
    try:
        return Decimal(s)
    except InvalidOperation as exc:
        raise ValueError(f"not an amount: {value!r}") from exc


def parse_date(value: str, monthfirst: bool = False) -> dt.date:
    s = (value or "").translate(BN_DIGITS).strip()
    m = re.fullmatch(r"(\d{4})-(\d{1,2})-(\d{1,2})", s)
    if m:
        return dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    m = re.fullmatch(r"(\d{1,2})[/.-](\d{1,2})[/.-](\d{2,4})", s)
    if m:
        a, b, y = int(m.group(1)), int(m.group(2)), int(m.group(3))
        y = y + 2000 if y < 100 else y
        return dt.date(y, a, b) if monthfirst else dt.date(y, b, a)
    for fmt in ("%d %b %Y", "%d %B %Y", "%b %d, %Y", "%B %d, %Y", "%d-%b-%Y"):
        try:
            return dt.datetime.strptime(s, fmt).date()
        except ValueError:
            pass
    raise ValueError(f"not a date: {value!r}")


def bucket(days_overdue: int) -> str:
    if days_overdue <= 0:
        return "current"
    if days_overdue <= 30:
        return "1-30"
    if days_overdue <= 60:
        return "31-60"
    if days_overdue <= 90:
        return "61-90"
    return "90+"


def stage(days_overdue: int, upcoming: int = 3, firm: int = 15, final: int = 45) -> str:
    if days_overdue <= 0:
        return "upcoming" if -days_overdue <= upcoming else "none"
    if days_overdue >= final:
        return "final"
    if days_overdue >= firm:
        return "firm"
    return "friendly"


def load(text: str, monthfirst: bool = False) -> list[dict]:
    reader = csv.DictReader(text.splitlines())
    headers = {norm(h): h for h in reader.fieldnames or []}
    cols = {}
    for field, names in ALIASES.items():
        for n in names:
            if norm(n) in headers:
                cols[field] = headers[norm(n)]
                break
    missing = [f for f in ("number", "client", "due_date", "amount") if f not in cols]
    if missing:
        raise ValueError(f"missing column(s): {', '.join(missing)}")
    invoices = []
    for i, row in enumerate(reader, start=2):
        if not any((v or "").strip() for v in row.values()):
            continue
        try:
            inv = {
                "number": row[cols["number"]].strip(),
                "client": row[cols["client"]].strip(),
                "issue_date": parse_date(row[cols["issue_date"]], monthfirst).isoformat()
                if "issue_date" in cols and row[cols["issue_date"]].strip()
                else "",
                "due_date": parse_date(row[cols["due_date"]], monthfirst),
                "amount": parse_amount(row[cols["amount"]]),
                "currency": (row[cols["currency"]].strip().upper() if "currency" in cols else "") or "BDT",
                "paid_amount": parse_amount(row[cols["paid_amount"]]) if "paid_amount" in cols else Decimal(0),
            }
        except ValueError as exc:
            raise ValueError(f"line {i}: {exc}") from exc
        invoices.append(inv)
    return invoices


def age(invoices: list[dict], as_of: dt.date, upcoming: int = 3, firm: int = 15, final: int = 45) -> dict:
    open_items = []
    totals: dict[str, dict[str, Decimal]] = {}
    by_client: dict[tuple[str, str], Decimal] = {}
    overpaid = []
    for inv in invoices:
        balance = inv["amount"] - inv["paid_amount"]
        if balance < 0:
            overpaid.append({"number": inv["number"], "client": inv["client"], "credit": f"{-balance:.2f}"})
        if balance <= 0:
            continue
        days = (as_of - inv["due_date"]).days
        b = bucket(days)
        item = {
            "number": inv["number"],
            "client": inv["client"],
            "issue_date": inv["issue_date"],
            "due_date": inv["due_date"].isoformat(),
            "currency": inv["currency"],
            "amount": f"{inv['amount']:.2f}",
            "paid_amount": f"{inv['paid_amount']:.2f}",
            "balance": f"{balance:.2f}",
            "days_overdue": max(days, 0),
            "bucket": b,
            "reminder": stage(days, upcoming, firm, final),
            "partially_paid": inv["paid_amount"] > 0,
        }
        open_items.append(item)
        cur = totals.setdefault(inv["currency"], {k: Decimal(0) for k in [*BUCKETS, "total"]})
        cur[b] += balance
        cur["total"] += balance
        key = (inv["client"], inv["currency"])
        by_client[key] = by_client.get(key, Decimal(0)) + balance
    open_items.sort(key=lambda x: (-x["days_overdue"], x["client"], x["number"]))
    return {
        "as_of": as_of.isoformat(),
        "open_invoices": open_items,
        "totals": {c: {k: f"{v:.2f}" for k, v in t.items()} for c, t in totals.items()},
        "by_client": [
            {"client": c, "currency": cur, "balance": f"{v:.2f}"}
            for (c, cur), v in sorted(by_client.items(), key=lambda kv: -kv[1])
        ],
        "overpaid": overpaid,
        "overdue_count": sum(1 for x in open_items if x["days_overdue"] > 0),
    }


def to_text(r: dict) -> str:
    lines = [f"Receivables aging as of {r['as_of']}", ""]
    lines.append("| Invoice | Client | Due | Days overdue | Balance | Bucket | Reminder |")
    lines.append("| --- | --- | --- | ---: | ---: | --- | --- |")
    for x in r["open_invoices"]:
        part = " (part paid)" if x["partially_paid"] else ""
        lines.append(
            f"| {x['number']} | {x['client']} | {x['due_date']} | {x['days_overdue']} | "
            f"{x['currency']} {x['balance']}{part} | {x['bucket']} | {x['reminder']} |"
        )
    lines.append("")
    for cur, t in r["totals"].items():
        parts = ", ".join(f"{b} {t[b]}" for b in BUCKETS)
        lines.append(f"Totals {cur}: {parts}; outstanding {t['total']}")
    for o in r["overpaid"]:
        lines.append(f"Overpaid: {o['number']} ({o['client']}) credit {o['credit']}")
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("path", help="invoices CSV, or - for stdin")
    p.add_argument("--as-of", help="aging date YYYY-MM-DD (default: today)")
    p.add_argument("--monthfirst", action="store_true", help="read 03/04/2026 as 4 March")
    p.add_argument("--upcoming", type=int, default=3, help="days before due date for a courtesy reminder (3)")
    p.add_argument("--firm-after", type=int, default=15, help="days overdue for a firm reminder (15)")
    p.add_argument("--final-after", type=int, default=45, help="days overdue for a final notice (45)")
    p.add_argument("--csv", help="write the open invoices with bucket and reminder stage to this CSV")
    p.add_argument("--json", action="store_true", help="print JSON")
    args = p.parse_args(argv)
    try:
        text = sys.stdin.read() if args.path == "-" else Path(args.path).read_text(encoding="utf-8-sig")
        as_of = parse_date(args.as_of) if args.as_of else dt.date.today()
        invoices = load(text, args.monthfirst)
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    report = age(invoices, as_of, args.upcoming, args.firm_after, args.final_after)
    if args.csv:
        with open(args.csv, "w", newline="", encoding="utf-8") as fh:
            fields = list(report["open_invoices"][0].keys()) if report["open_invoices"] else ["number"]
            w = csv.DictWriter(fh, fieldnames=fields)
            w.writeheader()
            w.writerows(report["open_invoices"])
    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        print(to_text(report), end="")
    return 1 if report["overdue_count"] else 0


if __name__ == "__main__":
    sys.exit(main())
