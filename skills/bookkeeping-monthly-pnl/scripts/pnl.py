#!/usr/bin/env python3
"""Monthly profit and loss, cash-flow summary and month-over-month changes from categorized transactions.

Input: one or more CSVs with at least date, amount (signed: + money in, - money out) and
category columns, such as the output of categorize.py. A kind column (income, expense,
transfer, financing, unknown) decides what counts in the P&L; without it the sign decides.
Transfers between your own accounts, cash withdrawals and loan principal are excluded from
the P&L but included in cash flow.

Exit codes: 0 = ok, 1 = some rows are uncategorized or of unknown kind (check them), 2 = error.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from decimal import Decimal, InvalidOperation
from pathlib import Path

PNL_KINDS = {"income", "expense"}
NON_PNL_KINDS = {"transfer", "financing"}
DEFAULT_EXCLUDE = {"transfers", "cash-withdrawal", "cash-deposit", "loan-repayment", "loan-received", "owner-drawings"}


def dec(value: str) -> Decimal | None:
    s = re.sub(r"[,\s]|BDT|Tk\.?|৳", "", str(value or ""))
    if not s:
        return None
    try:
        return Decimal(s)
    except InvalidOperation:
        return None


def load(paths: list[str]) -> list[dict]:
    rows = []
    for path in paths:
        with open(path, encoding="utf-8-sig", newline="") as fh:
            reader = csv.DictReader(fh)
            fields = {f.strip().lower(): f for f in reader.fieldnames or []}
            for need in ("date", "amount", "category"):
                if need not in fields:
                    raise ValueError(f"{path}: missing column '{need}' (run categorize.py first)")
            for i, raw in enumerate(reader, start=1):
                r = {k.strip().lower(): (v or "").strip() for k, v in raw.items() if k}
                amount = dec(r.get("amount"))
                if amount is None or not re.match(r"^\d{4}-\d{2}-\d{2}", r.get("date", "")):
                    raise ValueError(f"{path} row {i}: need an ISO date (YYYY-MM-DD) and a numeric amount")
                rows.append(
                    {
                        "date": r["date"][:10],
                        "month": r["date"][:7],
                        "amount": amount,
                        "category": r.get("category") or "uncategorized",
                        "kind": (r.get("kind") or "").lower(),
                        "balance": dec(r.get("balance")),
                        "source": r.get("source") or Path(path).stem,
                        "order": i,
                    }
                )
    rows.sort(key=lambda r: (r["date"], r["source"], r["order"]))
    return rows


def kind_of(row: dict, exclude: set[str]) -> str:
    if row["category"] in exclude:
        return "transfer"
    k = row["kind"]
    if k in PNL_KINDS or k in NON_PNL_KINDS:
        return k
    return "income" if row["amount"] > 0 else "expense"


def pct(new: Decimal, old: Decimal) -> str | None:
    if old == 0:
        return None
    return f"{(new - old) / abs(old) * 100:.1f}"


def build(rows: list[dict], exclude: set[str] | None = None, opening: Decimal | None = None) -> dict:
    exclude = DEFAULT_EXCLUDE if exclude is None else exclude
    months: dict[str, dict] = {}
    unknown = 0
    for r in rows:
        m = months.setdefault(
            r["month"],
            {"month": r["month"], "income": {}, "expense": {}, "inflows": Decimal(0), "outflows": Decimal(0)},
        )
        if r["category"] == "uncategorized" or r["kind"] == "unknown":
            unknown += 1
        k = kind_of(r, exclude)
        if k == "income":
            m["income"][r["category"]] = m["income"].get(r["category"], Decimal(0)) + r["amount"]
        elif k == "expense":
            m["expense"][r["category"]] = m["expense"].get(r["category"], Decimal(0)) - r["amount"]
        if r["amount"] > 0:
            m["inflows"] += r["amount"]
        else:
            m["outflows"] -= r["amount"]

    # Balances per source: closing = last statement balance in the month (it already includes any fee
    # split into its own row); opening = closing - that source's net flow for the month.
    sources = sorted({r["source"] for r in rows})
    with_balance = [s for s in sources if any(r["balance"] is not None for r in rows if r["source"] == s)]
    use_balance = bool(sources) and len(with_balance) == len(sources)
    last_close: dict[str, Decimal] = {}
    order = sorted(months)
    prev_close = opening
    out = []
    prev = None
    for month in order:
        m = months[month]
        income = sum(m["income"].values(), Decimal(0))
        expense = sum(m["expense"].values(), Decimal(0))
        net_flow = m["inflows"] - m["outflows"]
        if use_balance:
            op = cl = Decimal(0)
            for s in sources:
                srows = [r for r in rows if r["source"] == s and r["month"] == month]
                bal = [r for r in srows if r["balance"] is not None]
                if bal:
                    close = bal[-1]["balance"]
                    op += close - sum((r["amount"] for r in srows), Decimal(0))
                    cl += close
                    last_close[s] = close
                elif s in last_close:
                    op += last_close[s]
                    cl += last_close[s]
            balance_source = "statement balance"
        elif prev_close is not None:
            op, cl = prev_close, prev_close + net_flow
            balance_source = "opening balance + net flow"
        else:
            op = cl = None
            balance_source = "unknown (pass --opening)"
        prev_close = cl
        rec = {
            "month": month,
            "income": {k: f"{v:.2f}" for k, v in sorted(m["income"].items(), key=lambda kv: -kv[1])},
            "expense": {k: f"{v:.2f}" for k, v in sorted(m["expense"].items(), key=lambda kv: -kv[1])},
            "total_income": f"{income:.2f}",
            "total_expense": f"{expense:.2f}",
            "net_profit": f"{income - expense:.2f}",
            "margin_pct": f"{(income - expense) / income * 100:.1f}" if income else None,
            "cash_flow": {
                "opening": None if op is None else f"{op:.2f}",
                "inflows": f"{m['inflows']:.2f}",
                "outflows": f"{m['outflows']:.2f}",
                "net": f"{net_flow:.2f}",
                "closing": None if cl is None else f"{cl:.2f}",
                "basis": balance_source,
            },
        }
        if prev:
            rec["change_vs_previous"] = {
                "income_pct": pct(income, Decimal(prev["total_income"])),
                "expense_pct": pct(expense, Decimal(prev["total_expense"])),
                "net_profit_diff": f"{(income - expense) - Decimal(prev['net_profit']):.2f}",
            }
        out.append(rec)
        prev = rec
    return {"months": out, "uncategorized_rows": unknown}


def to_markdown(report: dict) -> str:
    lines = []
    for m in report["months"]:
        lines.append(f"## {m['month']}")
        lines.append("")
        lines.append("| Line | Amount |")
        lines.append("| --- | ---: |")
        for k, v in m["income"].items():
            lines.append(f"| Income: {k} | {v} |")
        lines.append(f"| **Total income** | **{m['total_income']}** |")
        for k, v in m["expense"].items():
            lines.append(f"| Expense: {k} | {v} |")
        lines.append(f"| **Total expenses** | **{m['total_expense']}** |")
        margin = f" ({m['margin_pct']}% margin)" if m["margin_pct"] is not None else ""
        lines.append(f"| **Net profit{margin}** | **{m['net_profit']}** |")
        cf = m["cash_flow"]
        lines.append("")
        lines.append(
            f"Cash flow: opening {cf['opening'] or 'n/a'}, in {cf['inflows']}, out {cf['outflows']}, "
            f"net {cf['net']}, closing {cf['closing'] or 'n/a'} ({cf['basis']})"
        )
        ch = m.get("change_vs_previous")
        if ch:
            lines.append(
                f"Vs previous month: income {ch['income_pct'] or 'n/a'}%, expenses {ch['expense_pct'] or 'n/a'}%, "
                f"net profit {ch['net_profit_diff']}"
            )
        lines.append("")
    if report["uncategorized_rows"]:
        lines.append(
            f"Warning: {report['uncategorized_rows']} uncategorized row(s) are counted by sign only; categorize them."
        )
    return "\n".join(lines).rstrip() + "\n"


def write_csv(report: dict, path: str) -> None:
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["month", "section", "line", "amount"])
        for m in report["months"]:
            for k, v in m["income"].items():
                w.writerow([m["month"], "income", k, v])
            for k, v in m["expense"].items():
                w.writerow([m["month"], "expense", k, v])
            w.writerow([m["month"], "total", "net_profit", m["net_profit"]])
            for k in ("opening", "inflows", "outflows", "closing"):
                w.writerow([m["month"], "cash_flow", k, m["cash_flow"][k] or ""])


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("files", nargs="+", help="categorized CSV files (date, amount, category[, kind, balance, source])")
    p.add_argument("--exclude", default=",".join(sorted(DEFAULT_EXCLUDE)), help="categories left out of the P&L")
    p.add_argument("--opening", help="opening cash balance when the CSV has no balance column")
    p.add_argument("--month", help="only report this month (YYYY-MM)")
    p.add_argument("--csv", help="write the report in long CSV format to this file")
    p.add_argument("--json", action="store_true", help="print JSON")
    args = p.parse_args(argv)
    try:
        rows = load(args.files)
        opening = dec(args.opening) if args.opening else None
        if args.opening and opening is None:
            raise ValueError("--opening must be a number")
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    exclude = {c.strip() for c in args.exclude.split(",") if c.strip()}
    report = build(rows, exclude, opening)
    if args.month:
        report["months"] = [m for m in report["months"] if m["month"] == args.month]
    if args.csv:
        write_csv(report, args.csv)
    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        print(to_markdown(report), end="")
    return 1 if report["uncategorized_rows"] else 0


if __name__ == "__main__":
    sys.exit(main())
