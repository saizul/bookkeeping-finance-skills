#!/usr/bin/env python3
"""Categorize bank, bKash or Nagad statement CSVs with keyword rules. Offline.

Reads one or more statement CSV exports, finds the header row and the date, description,
debit/credit or amount, balance, transaction type and reference columns, parses Tk/BDT/৳
amounts with commas and Bangla digits and day-first dates, and adds a category and a kind
(income, expense, transfer, financing, unknown) to every row. Account and phone numbers are
masked to the last 4 digits in everything the script prints or writes.

Exit codes: 0 = every row categorized, 1 = some rows are uncategorized, 2 = error.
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
    m: i
    for i, names in enumerate(
        [
            ("jan", "january"),
            ("feb", "february"),
            ("mar", "march"),
            ("apr", "april"),
            ("may",),
            ("jun", "june"),
            ("jul", "july"),
            ("aug", "august"),
            ("sep", "sept", "september"),
            ("oct", "october"),
            ("nov", "november"),
            ("dec", "december"),
        ],
        start=1,
    )
    for m in names
}

ALIASES = {
    "date": [
        "date",
        "transaction date",
        "txn date",
        "trx date",
        "tran date",
        "value date",
        "posting date",
        "date time",
        "date & time",
        "date and time",
        "time",
    ],
    "description": [
        "description",
        "details",
        "particulars",
        "narration",
        "narrative",
        "remarks",
        "transaction details",
        "transaction description",
        "memo",
        "note",
        "notes",
    ],
    "debit": ["debit", "withdrawal", "withdrawals", "dr", "debit amount", "withdrawal amount", "paid out", "money out"],
    "credit": ["credit", "deposit", "deposits", "cr", "credit amount", "deposit amount", "paid in", "money in"],
    "amount": ["amount", "transaction amount", "amount bdt", "amount tk", "amount taka", "txn amount", "trx amount"],
    "balance": ["balance", "running balance", "closing balance", "available balance", "balance bdt", "balance after"],
    "type": ["transaction type", "type", "trx type", "txn type", "service", "service type"],
    "reference": [
        "trx id",
        "trxid",
        "transaction id",
        "txn id",
        "reference",
        "ref",
        "ref no",
        "reference no",
        "cheque no",
        "chq no",
        "instrument no",
    ],
    "direction": ["dr/cr", "cr/dr", "debit/credit", "in/out", "direction"],
    "account": [
        "account",
        "account no",
        "account number",
        "counterparty",
        "to/from",
        "from/to",
        "receiver",
        "sender",
        "wallet",
        "to",
        "from",
    ],
    "fee": ["fee", "fees", "charge", "charges", "service charge"],
}

# bKash / Nagad transaction types: + means money into the wallet.
TYPE_SIGN = [
    ("cash in", 1),
    ("received money", 1),
    ("receive money", 1),
    ("money received", 1),
    ("add money", 1),
    ("refund", 1),
    ("remittance", 1),
    ("cashback", 1),
    ("salary disbursement", 1),
    ("send money", -1),
    ("cash out", -1),
    ("make payment", -1),
    ("payment", -1),
    ("mobile recharge", -1),
    ("recharge", -1),
    ("pay bill", -1),
    ("bill pay", -1),
    ("transfer to bank", -1),
    ("bkash to bank", -1),
    ("nagad to bank", -1),
]

# First matching rule wins. direction: in / out / any.
DEFAULT_RULES = [
    {
        "category": "bank-and-mfs-charges",
        "kind": "expense",
        "keywords": [
            "cash out charge",
            "cashout charge",
            "service charge",
            "sms charge",
            "sms alert",
            "excise duty",
            "annual fee",
            "card fee",
            "maintenance fee",
            "account maintenance",
            "ledger fee",
            "bank charge",
            "charge",
            "fee",
        ],
    },
    {"category": "transfers", "kind": "transfer", "keywords": ["own account", "self transfer", "fund transfer to own"]},
    {
        "category": "transfers",
        "kind": "transfer",
        "keywords": [
            "add money",
            "transfer to bank",
            "bkash to bank",
            "bank to bkash",
            "nagad to bank",
            "fund transfer",
        ],
    },
    {
        "category": "cash-withdrawal",
        "kind": "transfer",
        "direction": "out",
        "keywords": ["atm", "cash withdrawal", "cash out", "cash cheque"],
    },
    {"category": "cash-deposit", "kind": "transfer", "direction": "in", "keywords": ["cash in", "cash deposit"]},
    {
        "category": "utilities-electricity",
        "kind": "expense",
        "keywords": ["desco", "dpdc", "nesco", "bpdb", "palli bidyut", "pbs", "electricity", "prepaid meter", "বিদ্যুৎ"],
    },
    {"category": "utilities-water", "kind": "expense", "keywords": ["wasa", "water bill", "পানি"]},
    {
        "category": "utilities-gas",
        "kind": "expense",
        "keywords": ["titas", "karnaphuli gas", "jalalabad gas", "bakhrabad", "gas bill", "গ্যাস"],
    },
    {
        "category": "telecom-internet",
        "kind": "expense",
        "keywords": [
            "grameenphone",
            "robi",
            "airtel",
            "banglalink",
            "teletalk",
            "mobile recharge",
            "recharge",
            "internet",
            "broadband",
            "link3",
            "amber it",
            "carnival",
        ],
    },
    {
        "category": "tax-and-vat",
        "kind": "expense",
        "keywords": ["vat", "mushak", "income tax", "advance tax", "nbr", "e-challan", "a-challan", "ভ্যাট"],
    },
    {"category": "salary-income", "kind": "income", "direction": "in", "keywords": ["salary", "বেতন"]},
    {
        "category": "payroll",
        "kind": "expense",
        "direction": "out",
        "keywords": ["salary", "payroll", "wages", "bonus", "বেতন"],
    },
    {"category": "rent", "kind": "expense", "keywords": ["house rent", "office rent", "rent", "ভাড়া"]},
    {"category": "online-purchases", "kind": "expense", "keywords": ["daraz", "chaldal", "othoba", "pickaboo"]},
    {
        "category": "transport",
        "kind": "expense",
        "keywords": ["pathao", "uber", "obhai", "shohoz", "fuel", "petrol", "octane", "diesel", "cng"],
    },
    {"category": "meals", "kind": "expense", "keywords": ["foodpanda", "hungrynaki", "restaurant", "food"]},
    {"category": "loan-repayment", "kind": "financing", "direction": "out", "keywords": ["emi", "loan", "installment"]},
    {"category": "loan-received", "kind": "financing", "direction": "in", "keywords": ["loan disbursement", "loan"]},
    {"category": "interest-income", "kind": "income", "direction": "in", "keywords": ["interest", "profit paid"]},
    {"category": "refunds", "kind": "income", "direction": "in", "keywords": ["refund", "cashback", "reversal"]},
    {
        "category": "sales-income",
        "kind": "income",
        "direction": "in",
        "keywords": ["payment received", "received money", "receive money", "invoice", "sales", "merchant settlement"],
    },
]

OUT_FIELDS = [
    "date",
    "description",
    "type",
    "reference",
    "account",
    "amount",
    "direction",
    "balance",
    "category",
    "kind",
    "source",
    "source_row",
]


def norm_header(h: str) -> str:
    h = (h or "").replace("﻿", "").strip().lower()
    h = re.sub(r"\(.*?\)", " ", h)
    h = re.sub(r"[^a-z0-9/&]+", " ", h)
    return re.sub(r"\s+", " ", h).strip()


def parse_amount(value) -> Decimal | None:
    """Parse '1,50,000.00', 'Tk 500', '৳ ১,২০০', '(300)', '-45.5 Dr' to a Decimal; None if empty."""
    if value is None:
        return None
    s = str(value).translate(BN_DIGITS).strip()
    if not s or s in {"-", "--"}:
        return None
    neg = False
    if s.startswith("(") and s.endswith(")"):
        neg, s = True, s[1:-1]
    low = s.lower()
    if re.search(r"\bdr\.?$", low):
        neg, s = True, re.sub(r"(?i)\s*dr\.?$", "", s)
    s = re.sub(r"(?i)\s*cr\.?$", "", s)
    s = re.sub(r"(?i)(bdt|tk\.?|taka|৳|usd|\$|টাকা)", "", s)
    s = s.replace(",", "").replace(" ", "")
    if s.startswith("-"):
        neg, s = not neg, s[1:]
    elif s.startswith("+"):
        s = s[1:]
    if not re.fullmatch(r"\d+(\.\d+)?|\.\d+", s):
        return None
    try:
        d = Decimal(s)
    except InvalidOperation:
        return None
    return -d if neg else d


def parse_date(value, monthfirst: bool = False) -> dt.date | None:
    s = str(value or "").translate(BN_DIGITS).strip()
    if not s:
        return None
    m = re.search(r"(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})", s)
    try:
        if m:
            return dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        m = re.search(r"(\d{1,2})[-/. ]([A-Za-z]{3,9})[-/., ]+(\d{2,4})", s)
        if m and m.group(2).lower() in MONTHS:
            return dt.date(_year(m.group(3)), MONTHS[m.group(2).lower()], int(m.group(1)))
        m = re.search(r"([A-Za-z]{3,9})[ .-](\d{1,2}),?[ .-](\d{2,4})", s)
        if m and m.group(1).lower() in MONTHS:
            return dt.date(_year(m.group(3)), MONTHS[m.group(1).lower()], int(m.group(2)))
        m = re.search(r"(\d{1,2})[-/.](\d{1,2})[-/.](\d{2,4})", s)
        if m:
            a, b = int(m.group(1)), int(m.group(2))
            day, month = (b, a) if monthfirst else (a, b)
            return dt.date(_year(m.group(3)), month, day)
    except ValueError:
        return None
    return None


def _year(y: str) -> int:
    n = int(y)
    return n + 2000 if n < 100 else n


def mask_numbers(text: str) -> str:
    """Mask digit runs of 8+ digits (account, card, phone numbers) to the last 4 digits."""

    def repl(m: re.Match) -> str:
        raw = m.group(0)
        digits = re.sub(r"\D", "", raw)
        if len(digits) < 8:
            return raw
        return "*" * (len(digits) - 4) + digits[-4:]

    return re.sub(r"\+?\d[\d -]{6,}\d", repl, text or "")


def find_columns(header: list[str]) -> dict[str, int]:
    normed = [norm_header(h) for h in header]
    cols: dict[str, int] = {}
    for field, names in ALIASES.items():
        for name in names:
            if name in normed and normed.index(name) not in cols.values():
                cols[field] = normed.index(name)
                break
    # Loose match ("withdrawal amount (bdt)" style) for the money columns and description.
    for field in ("debit", "credit", "amount", "balance", "description", "date"):
        if field in cols:
            continue
        for i, h in enumerate(normed):
            if i in cols.values():
                continue
            if any(h.startswith(n + " ") or h.endswith(" " + n) for n in ALIASES[field][:4]):
                cols[field] = i
                break
    return cols


def read_rows(text: str) -> tuple[list[str], list[list[str]]]:
    sample = text[:4096]
    try:
        dialect = csv.Sniffer().sniff(sample, delimiters=",;\t|")
    except csv.Error:
        dialect = csv.excel
    rows = list(csv.reader(io.StringIO(text), dialect))
    for i, row in enumerate(rows[:40]):
        cols = find_columns(row)
        if "date" in cols and ({"debit", "credit"} & cols.keys() or "amount" in cols):
            return row, rows[i + 1 :]
    raise ValueError("no header row with a date column and an amount or debit/credit column was found")


def load_rules(path: str | None) -> list[dict]:
    if not path:
        return DEFAULT_RULES
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    rules = data["rules"] if isinstance(data, dict) else data
    for r in rules:
        if "category" not in r or not r.get("keywords"):
            raise ValueError(f"rule needs 'category' and 'keywords': {r}")
        r.setdefault("kind", "expense")
    if isinstance(data, dict) and data.get("replace_defaults"):
        return rules
    return rules + DEFAULT_RULES


def keyword_hit(keyword: str, text: str) -> bool:
    kw = keyword.lower()
    if re.fullmatch(r"[a-z0-9 ]+", kw):
        return re.search(rf"(?<![a-z0-9]){re.escape(kw)}(?![a-z0-9])", text) is not None
    return kw in text


def categorize(text: str, amount: Decimal, rules: list[dict]) -> tuple[str, str]:
    low = text.lower()
    direction = "in" if amount > 0 else "out"
    for rule in rules:
        want = rule.get("direction", "any")
        if want not in ("any", direction):
            continue
        if any(keyword_hit(k, low) for k in rule["keywords"]):
            return rule["category"], rule.get("kind", "expense")
    return "uncategorized", "unknown"


def type_sign(tx_type: str) -> int | None:
    low = (tx_type or "").lower()
    for name, sign in TYPE_SIGN:
        if name in low:
            return sign
    return None


def process(
    text: str, rules: list[dict] | None = None, source: str = "statement", monthfirst: bool = False
) -> list[dict]:
    rules = rules or DEFAULT_RULES
    header, body = read_rows(text)
    cols = find_columns(header)

    def cell(row: list[str], field: str) -> str:
        i = cols.get(field)
        return row[i].strip() if i is not None and i < len(row) else ""

    out = []
    for n, row in enumerate(body, start=1):
        if not any(c.strip() for c in row):
            continue
        date = parse_date(cell(row, "date"), monthfirst)
        if date is None:
            continue  # footer, totals or opening-balance line
        tx_type = cell(row, "type")
        if "debit" in cols or "credit" in cols:
            debit = parse_amount(cell(row, "debit")) or Decimal(0)
            credit = parse_amount(cell(row, "credit")) or Decimal(0)
            amount = abs(credit) - abs(debit)
        else:
            amount = parse_amount(cell(row, "amount"))
            if amount is None:
                continue
            dirn = cell(row, "direction").lower()
            if dirn in {"dr", "debit", "d", "out", "withdrawal"}:
                amount = -abs(amount)
            elif dirn in {"cr", "credit", "c", "in", "deposit"}:
                amount = abs(amount)
            elif amount > 0:
                sign = type_sign(tx_type)
                if sign is not None:
                    amount = amount * sign
        if amount == 0:
            continue
        desc = cell(row, "description")
        account = mask_numbers(cell(row, "account"))
        match_text = " ".join(x for x in (tx_type, desc, cell(row, "account")) if x)
        category, kind = categorize(match_text, amount, rules)
        balance = parse_amount(cell(row, "balance"))
        rec = {
            "date": date.isoformat(),
            "description": mask_numbers(desc),
            "type": tx_type,
            "reference": cell(row, "reference"),
            "account": account,
            "amount": f"{amount:.2f}",
            "direction": "in" if amount > 0 else "out",
            "balance": "" if balance is None else f"{balance:.2f}",
            "category": category,
            "kind": kind,
            "source": source,
            "source_row": n,
        }
        out.append(rec)
        fee = parse_amount(cell(row, "fee"))
        if fee:
            fee_rec = dict(rec)
            fee_rec.update(
                {
                    "description": f"Fee: {rec['description'] or tx_type}".strip(),
                    "amount": f"{-abs(fee):.2f}",
                    "direction": "out",
                    "balance": "",
                    "category": "bank-and-mfs-charges",
                    "kind": "expense",
                }
            )
            out.append(fee_rec)
    return out


def summarize(rows: list[dict]) -> dict:
    by_cat: dict[str, dict] = {}
    for r in rows:
        c = by_cat.setdefault(
            r["category"],
            {"category": r["category"], "kind": r["kind"], "count": 0, "in": Decimal(0), "out": Decimal(0)},
        )
        c["count"] += 1
        a = Decimal(r["amount"])
        if a > 0:
            c["in"] += a
        else:
            c["out"] += -a
    cats = sorted(by_cat.values(), key=lambda c: -(c["in"] + c["out"]))
    unc: dict[str, dict] = {}
    for r in rows:
        if r["category"] == "uncategorized":
            key = (r["type"] + " " + r["description"]).strip() or "(blank)"
            u = unc.setdefault(key, {"text": key, "count": 0, "total": Decimal(0)})
            u["count"] += 1
            u["total"] += Decimal(r["amount"])
    return {
        "rows": len(rows),
        "categories": [{**c, "in": f"{c['in']:.2f}", "out": f"{c['out']:.2f}"} for c in cats],
        "uncategorized": [
            {**u, "total": f"{u['total']:.2f}"} for u in sorted(unc.values(), key=lambda u: -abs(u["total"]))
        ],
    }


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("files", nargs="+", help="statement CSV files (bank, bKash, Nagad)")
    p.add_argument("--rules", help="JSON rules file; user rules are tried before the built-in defaults")
    p.add_argument("--out", help="write the categorized rows to this CSV file")
    p.add_argument("--monthfirst", action="store_true", help="read 03/04/2026 as 4 March (default: day first)")
    p.add_argument("--json", action="store_true", help="print JSON (summary and rows)")
    args = p.parse_args(argv)
    try:
        rules = load_rules(args.rules)
        rows: list[dict] = []
        for f in args.files:
            text = Path(f).read_text(encoding="utf-8-sig")
            rows += process(text, rules, source=Path(f).stem, monthfirst=args.monthfirst)
    except (OSError, ValueError, KeyError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    rows.sort(key=lambda r: (r["date"], r["source"], r["source_row"]))
    if args.out:
        with open(args.out, "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=OUT_FIELDS)
            w.writeheader()
            w.writerows(rows)
    summary = summarize(rows)
    if args.json:
        print(json.dumps({"summary": summary, "rows": rows}, indent=2, ensure_ascii=False))
    else:
        print(f"{summary['rows']} transactions from {len(args.files)} file(s)")
        print("| Category | Kind | Count | In | Out |")
        print("| --- | --- | ---: | ---: | ---: |")
        for c in summary["categories"]:
            print(f"| {c['category']} | {c['kind']} | {c['count']} | {c['in']} | {c['out']} |")
        if summary["uncategorized"]:
            print("\nUncategorized (add a rule or categorize by hand):")
            for u in summary["uncategorized"][:30]:
                print(f"  {u['count']:>3} x {u['total']:>12}  {u['text']}")
        if args.out:
            print(f"\nwrote {args.out}")
    return 1 if summary["uncategorized"] else 0


if __name__ == "__main__":
    sys.exit(main())
