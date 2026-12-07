#!/usr/bin/env python3
"""Reconcile two ledgers (for example bank statement vs books, or bKash vs sales ledger). Offline, read-only.

Both CSVs need a date column and either an amount column or debit/credit columns; a
reference column (Trx ID, invoice number, cheque number) and a description are used when
present. Matching passes, each row used at most once:

  1. reference: same reference and same amount (any date)
  2. exact: same amount, dates within --days of each other (closest date wins)

Rows left over are reported as unmatched, with near-match suggestions: same amount but dates
further apart than --days, or amount within --amount-tolerance and dates within --days.
Possible duplicates (same date, amount and reference or description) are listed per side.

Exit codes: 0 = everything matched, 1 = unmatched rows or duplicates, 2 = error.
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import io
import json
import re
import sys
from decimal import Decimal, InvalidOperation
from pathlib import Path

BN_DIGITS = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")
MONTHS = {m: i for i, m in enumerate("jan feb mar apr may jun jul aug sep oct nov dec".split(), start=1)}
ALIASES = {
    "date": ["date", "transaction date", "txn date", "trx date", "value date", "posting date", "invoice date"],
    "amount": ["amount", "transaction amount", "total", "net amount", "amount bdt"],
    "debit": ["debit", "withdrawal", "withdrawals", "dr", "money out", "paid out"],
    "credit": ["credit", "deposit", "deposits", "cr", "money in", "paid in"],
    "reference": [
        "reference",
        "ref",
        "ref no",
        "trx id",
        "trxid",
        "transaction id",
        "txn id",
        "invoice",
        "invoice no",
        "cheque no",
    ],
    "description": ["description", "details", "particulars", "narration", "memo", "client", "customer", "notes"],
}


def norm(h: str) -> str:
    h = (h or "").replace("﻿", "").strip().lower()
    h = re.sub(r"\(.*?\)", " ", h)
    return re.sub(r"[^a-z0-9]+", " ", h).strip()


def parse_amount(value: str) -> Decimal | None:
    s = (value or "").translate(BN_DIGITS).strip()
    neg = s.startswith("(") and s.endswith(")")
    s = re.sub(r"(?i)bdt|tk\.?|taka|৳|\$|[(),\s]", "", s)
    if not s or s == "-":
        return None
    try:
        d = Decimal(s)
    except InvalidOperation:
        return None
    return -d if neg else d


def parse_date(value: str, monthfirst: bool = False) -> dt.date | None:
    s = (value or "").translate(BN_DIGITS).strip()
    try:
        m = re.match(r"(\d{4})-(\d{1,2})-(\d{1,2})", s)
        if m:
            return dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        m = re.match(r"(\d{1,2})[-/. ]([A-Za-z]{3})[A-Za-z]*[-/., ]+(\d{2,4})", s)
        if m and m.group(2).lower() in MONTHS:
            y = int(m.group(3))
            return dt.date(y + 2000 if y < 100 else y, MONTHS[m.group(2).lower()], int(m.group(1)))
        m = re.match(r"(\d{1,2})[/.-](\d{1,2})[/.-](\d{2,4})", s)
        if m:
            a, b, y = int(m.group(1)), int(m.group(2)), int(m.group(3))
            y = y + 2000 if y < 100 else y
            return dt.date(y, a, b) if monthfirst else dt.date(y, b, a)
    except ValueError:
        return None
    return None


def norm_ref(ref: str) -> str:
    return re.sub(r"[^A-Z0-9]", "", (ref or "").upper())


def load(text: str, side: str, monthfirst: bool = False, flip: bool = False, absolute: bool = False) -> list[dict]:
    rows = list(csv.reader(io.StringIO(text)))
    header_idx, cols = None, {}
    for i, row in enumerate(rows[:30]):
        normed = [norm(h) for h in row]
        found = {}
        for field, names in ALIASES.items():
            for n in names:
                if n in normed:
                    found[field] = normed.index(n)
                    break
        if "date" in found and ("amount" in found or "debit" in found or "credit" in found):
            header_idx, cols = i, found
            break
    if header_idx is None:
        raise ValueError(f"{side}: no header with a date column and an amount or debit/credit column")
    out = []
    for n, row in enumerate(rows[header_idx + 1 :], start=1):

        def cell(field: str, row=row) -> str:
            i = cols.get(field)
            return row[i] if i is not None and i < len(row) else ""

        date = parse_date(cell("date"), monthfirst)
        if date is None:
            continue
        if "amount" in cols:
            amount = parse_amount(cell("amount"))
        else:
            amount = (parse_amount(cell("credit")) or Decimal(0)) - abs(parse_amount(cell("debit")) or Decimal(0))
        if amount is None or amount == 0:
            continue
        if flip:
            amount = -amount
        if absolute:
            amount = abs(amount)
        out.append(
            {
                "side": side,
                "row": n,
                "date": date,
                "amount": amount,
                "reference": cell("reference").strip(),
                "description": cell("description").strip(),
            }
        )
    return out


def public(r: dict) -> dict:
    return {**r, "date": r["date"].isoformat(), "amount": f"{r['amount']:.2f}"}


def reconcile(
    left: list[dict], right: list[dict], days: int = 3, amount_tolerance: Decimal = Decimal(0), use_ref: bool = True
) -> dict:
    used_l: set[int] = set()
    used_r: set[int] = set()
    matched = []

    if use_ref:
        by_ref: dict[tuple[str, Decimal], list[int]] = {}
        for j, r in enumerate(right):
            if norm_ref(r["reference"]):
                by_ref.setdefault((norm_ref(r["reference"]), r["amount"]), []).append(j)
        for i, lrow in enumerate(left):
            key = (norm_ref(lrow["reference"]), lrow["amount"])
            if not key[0]:
                continue
            for j in by_ref.get(key, []):
                if j not in used_r:
                    used_l.add(i)
                    used_r.add(j)
                    matched.append(("reference", i, j))
                    break

    candidates = []
    for i, lrow in enumerate(left):
        if i in used_l:
            continue
        for j, r in enumerate(right):
            if j in used_r or r["amount"] != lrow["amount"]:
                continue
            gap = abs((r["date"] - lrow["date"]).days)
            if gap <= days:
                candidates.append((gap, i, j))
    for gap, i, j in sorted(candidates):
        if i in used_l or j in used_r:
            continue
        used_l.add(i)
        used_r.add(j)
        matched.append(("exact" if gap == 0 else f"date +/- {gap}d", i, j))

    un_l = [i for i in range(len(left)) if i not in used_l]
    un_r = [j for j in range(len(right)) if j not in used_r]
    near = []
    for i in un_l:
        lrow = left[i]
        best = None
        for j in un_r:
            r = right[j]
            gap = abs((r["date"] - lrow["date"]).days)
            diff = abs(r["amount"] - lrow["amount"])
            if diff == 0 and gap > days:
                reason, score = f"same amount, dates {gap} days apart", (1, gap)
            elif 0 < diff <= amount_tolerance and gap <= days:
                reason, score = f"amount differs by {diff:.2f}", (0, diff)
            else:
                continue
            if best is None or score < best[0]:
                best = (score, j, reason)
        if best:
            near.append({"left": public(lrow), "right": public(right[best[1]]), "reason": best[2]})

    def dups(rows: list[dict]) -> list[dict]:
        seen: dict[tuple, list[dict]] = {}
        for r in rows:
            key = (r["date"], r["amount"], norm_ref(r["reference"]) or r["description"].lower())
            seen.setdefault(key, []).append(r)
        return [{"count": len(v), "rows": [public(x) for x in v]} for v in seen.values() if len(v) > 1]

    total_l = sum((r["amount"] for r in left), Decimal(0))
    total_r = sum((r["amount"] for r in right), Decimal(0))
    unl_total = sum((left[i]["amount"] for i in un_l), Decimal(0))
    unr_total = sum((right[j]["amount"] for j in un_r), Decimal(0))
    return {
        "matched": [{"how": how, "left": public(left[i]), "right": public(right[j])} for how, i, j in matched],
        "unmatched_left": [public(left[i]) for i in un_l],
        "unmatched_right": [public(right[j]) for j in un_r],
        "near_matches": near,
        "duplicates_left": dups(left),
        "duplicates_right": dups(right),
        "totals": {
            "left": f"{total_l:.2f}",
            "right": f"{total_r:.2f}",
            "difference": f"{total_l - total_r:.2f}",
            "unmatched_left": f"{unl_total:.2f}",
            "unmatched_right": f"{unr_total:.2f}",
        },
        "counts": {
            "left": len(left),
            "right": len(right),
            "matched": len(matched),
            "unmatched_left": len(un_l),
            "unmatched_right": len(un_r),
        },
    }


def row_text(r: dict) -> str:
    extra = " ".join(x for x in (r["reference"], r["description"]) if x)
    return f"{r['date']}  {r['amount']:>12}  {extra}".rstrip()


def to_text(rep: dict, lname: str, rname: str) -> str:
    c, t = rep["counts"], rep["totals"]
    lines = [
        f"{lname}: {c['left']} rows, total {t['left']}",
        f"{rname}: {c['right']} rows, total {t['right']}",
        f"Difference ({lname} - {rname}): {t['difference']}",
        f"Matched: {c['matched']}",
        "",
        f"Unmatched in {lname} ({c['unmatched_left']}, total {t['unmatched_left']}):",
    ]
    lines += [f"  {row_text(r)}" for r in rep["unmatched_left"]] or ["  none"]
    lines.append(f"Unmatched in {rname} ({c['unmatched_right']}, total {t['unmatched_right']}):")
    lines += [f"  {row_text(r)}" for r in rep["unmatched_right"]] or ["  none"]
    if rep["near_matches"]:
        lines.append("Near matches to check:")
        for n in rep["near_matches"]:
            lines.append(f"  {row_text(n['left'])}  <->  {row_text(n['right'])}  ({n['reason']})")
    for side, name in (("duplicates_left", lname), ("duplicates_right", rname)):
        for d in rep[side]:
            lines.append(f"Possible duplicate in {name} ({d['count']}x): {row_text(d['rows'][0])}")
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("left", help="first CSV (for example the bank or bKash statement)")
    p.add_argument("right", help="second CSV (for example your books or sales ledger)")
    p.add_argument("--days", type=int, default=3, help="max days between matching dates (3)")
    p.add_argument("--amount-tolerance", default="0", help="report near matches within this amount (0)")
    p.add_argument("--flip-right", action="store_true", help="negate right-hand amounts (opposite sign conventions)")
    p.add_argument("--abs", action="store_true", help="compare absolute amounts (ignore signs)")
    p.add_argument("--no-ref", action="store_true", help="do not match on reference columns")
    p.add_argument("--monthfirst", action="store_true", help="read 03/04/2026 as 4 March (default: day first)")
    p.add_argument("--csv", help="write every row with its status to this CSV")
    p.add_argument("--json", action="store_true", help="print JSON")
    args = p.parse_args(argv)
    try:
        tol = Decimal(args.amount_tolerance)
        left = load(Path(args.left).read_text(encoding="utf-8-sig"), "left", args.monthfirst, False, args.abs)
        right = load(
            Path(args.right).read_text(encoding="utf-8-sig"), "right", args.monthfirst, args.flip_right, args.abs
        )
    except (OSError, ValueError, InvalidOperation) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    rep = reconcile(left, right, args.days, tol, not args.no_ref)
    if args.csv:
        with open(args.csv, "w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            w.writerow(["status", "side", "row", "date", "amount", "reference", "description", "matched_row"])
            for m in rep["matched"]:
                for side, other in (("left", "right"), ("right", "left")):
                    r = m[side]
                    w.writerow(
                        [
                            m["how"],
                            side,
                            r["row"],
                            r["date"],
                            r["amount"],
                            r["reference"],
                            r["description"],
                            m[other]["row"],
                        ]
                    )
            for key in ("unmatched_left", "unmatched_right"):
                for r in rep[key]:
                    w.writerow(
                        ["unmatched", r["side"], r["row"], r["date"], r["amount"], r["reference"], r["description"], ""]
                    )
    if args.json:
        print(json.dumps(rep, indent=2, ensure_ascii=False))
    else:
        print(to_text(rep, Path(args.left).name, Path(args.right).name), end="")
    problems = rep["unmatched_left"] or rep["unmatched_right"] or rep["duplicates_left"] or rep["duplicates_right"]
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
