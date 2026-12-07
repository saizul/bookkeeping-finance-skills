#!/usr/bin/env python3
"""Extract date, vendor, total, VAT, currency, receipt number, BIN and payment method from receipt text.

Input: text files (one receipt per file: OCR output or text copied from a PDF or email), a
directory of .txt files, or - for stdin. Each receipt gets a confidence (high, medium, low)
and a needs_review flag with the reasons, so a person checks only the doubtful ones.

Exit codes: 0 = all receipts look complete, 1 = some need review, 2 = error.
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
MONTHS = {
    "jan": 1,
    "feb": 2,
    "mar": 3,
    "apr": 4,
    "may": 5,
    "jun": 6,
    "jul": 7,
    "aug": 8,
    "sep": 9,
    "oct": 10,
    "nov": 11,
    "dec": 12,
}
FIELDS = [
    "file",
    "date",
    "vendor",
    "receipt_no",
    "bin",
    "currency",
    "subtotal",
    "vat",
    "total",
    "payment_method",
    "confidence",
    "needs_review",
    "review_reasons",
]
AMOUNT_RE = re.compile(r"(?<![\d.])(\d{1,3}(?:,\d{2,3})+(?:\.\d{1,2})?|\d+\.\d{1,2}|\d+)(?![\d%])(?!\s*%)")
TOTAL_STRONG = re.compile(
    r"(?i)(grand\s*total|net\s*payable|total\s*payable|amount\s*payable|total\s*amount|amount\s*due|"
    r"total\s*due|net\s*amount|bill\s*total|amount\s*paid|total\s*paid|total\s*charged|সর্বমোট|মোট\s*প্রদেয়)"
)
TOTAL_WEAK = re.compile(r"(?i)(^|\W)(total|মোট)(\W|$)")
SUBTOTAL = re.compile(r"(?i)(sub\s*-?\s*total|সাবটোটাল)")
VAT_LINE = re.compile(r"(?i)(\bvat\b|ভ্যাট|\bmushak\b|\btax\b)")
VAT_ID_LINE = re.compile(r"(?i)(\bbin\b|reg(istration)?\.?\s*(no|number)|vat\s*(no|reg|id)|tin\b)")
RECEIPT_NO = re.compile(
    r"(?i)\b(?:invoice|inv|receipt|rcpt|bill|memo|order|challan|cash\s*memo|txn|trx)\s*"
    r"(?:no\.?|number|#|id)?\s*[:#.-]?\s*([A-Z0-9][A-Z0-9/-]{2,})"
    r"|(?:বিল|রসিদ|মেমো|চালান)\s*(?:নং|নম্বর)\s*[:#.-]?\s*([A-Z0-9][A-Z0-9/-]{2,})"
)
BIN_RE = re.compile(r"(?i)\b(?:bin|vat\s*reg(?:istration)?\.?\s*(?:no|number)?)\s*[:#.]?\s*([0-9][0-9 -]{7,16}[0-9])")
PAYMENT = [
    ("bkash", r"bkash|বিকাশ"),
    ("nagad", r"nagad"),
    ("rocket", r"\brocket\b"),
    ("upay", r"\bupay\b"),
    ("card", r"\bvisa\b|master\s*card|\bamex\b|credit card|debit card|\bcard\b|\bpos\b"),
    ("bank transfer", r"bank transfer|npsb|beftn|rtgs|fund transfer"),
    ("cheque", r"cheque|check no"),
    ("cash", r"\bcash\b|নগদ"),
]
SKIP_VENDOR = re.compile(
    r"(?i)^(tax\s*invoice|invoice|receipt|cash\s*memo|bill|mushak|vat|bin|date|tel|phone|mobile|www\.|http|"
    r"customer copy|merchant copy|welcome|thank)"
)


def to_dec(s: str) -> Decimal | None:
    try:
        return Decimal(s.replace(",", ""))
    except InvalidOperation:
        return None


def amounts(line: str) -> list[Decimal]:
    clean = re.sub(r"(?i)\d{1,2}[:.]\d{2}\s*(am|pm)", " ", line)  # times
    clean = re.sub(r"\d{1,4}[/.-]\d{1,2}[/.-]\d{1,4}", " ", clean)  # dates
    out = []
    for m in AMOUNT_RE.finditer(clean):
        d = to_dec(m.group(1))
        if d is not None:
            out.append(d)
    return out


def find_date(text: str, monthfirst: bool = False) -> dt.date | None:
    lines = text.splitlines()
    ordered = [ln for ln in lines if re.search(r"(?i)date|তারিখ", ln)] + lines
    for ln in ordered:
        m = re.search(r"(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})", ln)
        try:
            if m:
                return dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
            m = re.search(r"(\d{1,2})[-/. ]([A-Za-z]{3})[A-Za-z]*[-/., ]+(\d{2,4})", ln)
            if m and m.group(2).lower() in MONTHS:
                y = int(m.group(3))
                return dt.date(y + 2000 if y < 100 else y, MONTHS[m.group(2).lower()], int(m.group(1)))
            m = re.search(r"\b([A-Za-z]{3})[A-Za-z]*\.? (\d{1,2}),? (\d{4})", ln)
            if m and m.group(1).lower() in MONTHS:
                return dt.date(int(m.group(3)), MONTHS[m.group(1).lower()], int(m.group(2)))
            m = re.search(r"(?<!\d)(\d{1,2})[/.-](\d{1,2})[/.-](\d{2,4})(?!\d)", ln)
            if m:
                a, b, y = int(m.group(1)), int(m.group(2)), int(m.group(3))
                y = y + 2000 if y < 100 else y
                return dt.date(y, a, b) if monthfirst else dt.date(y, b, a)
        except ValueError:
            continue
    return None


def find_vendor(lines: list[str]) -> str:
    for ln in lines[:8]:
        s = ln.strip(" *=-_|:")
        if len(s) < 3 or SKIP_VENDOR.match(s):
            continue
        if sum(ch.isdigit() for ch in s) > len(s) / 2 or re.search(r"\s\d+(\.\d+)?$", s):
            continue
        return re.sub(r"\s{2,}", " ", s)
    return ""


def last_amount(line: str) -> Decimal | None:
    a = amounts(line)
    return a[-1] if a else None


def extract(text: str, monthfirst: bool = False, default_currency: str = "BDT") -> dict:
    text = text.translate(BN_DIGITS)
    lines = [ln for ln in text.splitlines() if ln.strip()]
    reasons = []

    date = find_date(text, monthfirst)
    vendor = find_vendor(lines)

    total = None
    total_basis = ""
    for ln in reversed(lines):
        if TOTAL_STRONG.search(ln) and not SUBTOTAL.search(ln):
            total = last_amount(ln)
            if total is not None:
                total_basis = "strong"
                break
    if total is None:
        for ln in reversed(lines):
            if TOTAL_WEAK.search(ln) and not SUBTOTAL.search(ln) and not VAT_LINE.search(ln):
                total = last_amount(ln)
                if total is not None:
                    total_basis = "weak"
                    break
    if total is None:
        every = [a for ln in lines if not VAT_ID_LINE.search(ln) for a in amounts(ln) if a < Decimal("100000000")]
        if every:
            total, total_basis = max(every), "largest amount"
            reasons.append("total guessed as the largest amount")

    subtotal = None
    for ln in lines:
        if SUBTOTAL.search(ln):
            subtotal = last_amount(ln)
    vat = None
    for ln in lines:
        if VAT_LINE.search(ln) and not VAT_ID_LINE.search(ln) and not TOTAL_STRONG.search(ln):
            if re.search(r"(?i)incl|excl", ln) and not amounts(ln):
                continue
            v = last_amount(ln)
            if v is not None:
                vat = v

    low = text.lower()
    if re.search(r"\$|\busd\b", low):
        currency = "USD"
    elif re.search(r"৳|\bbdt\b|\btk\b|taka|টাকা", low):
        currency = "BDT"
    else:
        currency = default_currency

    receipt_no = ""
    for ln in lines:
        if BIN_RE.search(ln):
            continue
        m = RECEIPT_NO.search(ln)
        value = (m.group(1) or m.group(2)) if m else ""
        if value and re.search(r"\d", value):
            receipt_no = value.rstrip("-/")
            break
    m = BIN_RE.search(text)
    bin_no = re.sub(r"\D", "", m.group(1)) if m else ""

    method = ""
    for name, pattern in PAYMENT:
        if re.search(pattern, low):
            method = name
            break

    if not date:
        reasons.append("no date found")
    if not vendor:
        reasons.append("no vendor name found")
    if total is None:
        reasons.append("no total found")
    if total is not None and vat is not None and vat >= total:
        reasons.append("VAT is not smaller than the total")
    if total is not None and subtotal is not None and vat is not None and abs(subtotal + vat - total) > 1:
        if abs(subtotal - total) > 1:  # VAT-inclusive receipts show subtotal == total
            reasons.append(f"subtotal {subtotal} + VAT {vat} does not equal total {total}")
    if bin_no and len(bin_no) not in (9, 13):
        reasons.append("BIN should have 9 or 13 digits")

    if reasons:
        confidence = "low" if (total is None or total_basis == "largest amount" or not date) else "medium"
    else:
        confidence = "high" if total_basis == "strong" else "medium"
        if confidence == "medium":
            reasons.append("total read from a plain 'Total' line; check it")
    return {
        "date": date.isoformat() if date else "",
        "vendor": vendor,
        "receipt_no": receipt_no,
        "bin": bin_no,
        "currency": currency,
        "subtotal": "" if subtotal is None else f"{subtotal:.2f}",
        "vat": "" if vat is None else f"{vat:.2f}",
        "total": "" if total is None else f"{total:.2f}",
        "payment_method": method,
        "confidence": confidence,
        "needs_review": bool(reasons) or confidence != "high",
        "review_reasons": "; ".join(reasons),
    }


def collect(paths: list[str]) -> list[tuple[str, str]]:
    items = []
    for p in paths:
        if p == "-":
            items.append(("stdin", sys.stdin.read()))
            continue
        path = Path(p)
        files = sorted(path.glob("*.txt")) if path.is_dir() else [path]
        for f in files:
            items.append((f.name, f.read_text(encoding="utf-8-sig", errors="replace")))
    return items


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("paths", nargs="+", help="receipt .txt files, directories of them, or - for stdin")
    p.add_argument("--monthfirst", action="store_true", help="read 03/04/2026 as 4 March (default: day first)")
    p.add_argument("--currency", default="BDT", help="currency when the receipt shows none (BDT)")
    p.add_argument("--out", help="write the CSV to this file instead of stdout")
    p.add_argument("--json", action="store_true", help="print JSON")
    args = p.parse_args(argv)
    try:
        items = collect(args.paths)
    except OSError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    if not items:
        print("error: no receipt text files found", file=sys.stderr)
        return 2
    rows = [{"file": name, **extract(text, args.monthfirst, args.currency)} for name, text in items]
    if args.json:
        print(json.dumps(rows, indent=2, ensure_ascii=False))
    else:
        buf = io.StringIO()
        w = csv.DictWriter(buf, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)
        if args.out:
            Path(args.out).write_text(buf.getvalue(), encoding="utf-8")
            review = sum(r["needs_review"] for r in rows)
            print(f"wrote {len(rows)} receipt(s) to {args.out}; {review} need review")
        else:
            sys.stdout.write(buf.getvalue())
    return 1 if any(r["needs_review"] for r in rows) else 0


if __name__ == "__main__":
    sys.exit(main())
