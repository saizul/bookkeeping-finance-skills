---
name: bookkeeping-categorize-statement
description: Categorize bank, bKash and Nagad statement CSV exports with a script that finds the header row, reads debit/credit or signed amount columns, Tk/BDT/৳ amounts with commas and Bangla digits, day-first dates, bKash transaction types (Cash In, Send Money, Cash Out, Payment, Mobile Recharge) and fee columns, then assigns a category and kind (income, expense, transfer, financing) using built-in Bangladesh rules (DESCO, DPDC, NESCO, WASA, Titas gas, Grameenphone, Robi, Banglalink, Daraz, Pathao, Foodpanda, salary, rent, VAT, bank and MFS charges) plus your own keyword rules, masks account and phone numbers, and writes a categorized CSV with a per-category summary and an uncategorized list. Use when the user shares a bank or mobile-wallet statement and asks to categorize, label, sort or clean up transactions, find where money went, or prepare data for a P&L or their accountant. Not accounting advice.
license: MIT
compatibility: Python 3.10+ standard library only. Offline; reads the CSVs named and writes only the --out file.
metadata:
  author: Saizul Amin
  version: "0.1.0"
---

# Categorize a bank or bKash statement

Turn raw statement exports into a clean, categorized transaction list that the monthly P&L,
reconciliation and an accountant can all use. The script does the mechanical part with
keyword rules; you review the uncategorized rows with the user and turn their answers into
rules, so next month runs clean.

Statements are confidential. Work on local files only, never ask for banking or bKash
passwords or OTPs, and never print full account, card or phone numbers (the script masks
them to the last 4 digits).

Paths below are relative to this skill's folder (in Claude Code: `${CLAUDE_SKILL_DIR}`).

## When to use

- "Categorize my bank statement", "where did my money go last month?"
- A bKash, Nagad or bank CSV export that needs labels before a P&L or tax prep
- Building a reusable rules file for a small business or freelancer

## When not to use

- PDF or image statements: ask the user to download the CSV or Excel export from internet
  banking or the bKash app/website first (save Excel as CSV), or copy the table to CSV
- Monthly totals and profit: run this first, then `bookkeeping-monthly-pnl`
- Matching statements against invoices or books: `bookkeeping-reconcile-ledgers`

## Workflow

1. **Collect the exports.** One CSV per account or wallet, covering whole months. Ask which
   accounts are business and which are personal, and whether any transfers move money
   between the user's own accounts (these must not count as income or expense).
2. **Run the script.**
   ```bash
   python3 scripts/categorize.py bank.csv bkash.csv --out categorized.csv
   python3 scripts/categorize.py bank.csv --json            # summary + rows as JSON
   python3 scripts/categorize.py bank.csv --rules rules.json --out categorized.csv
   ```
   Numeric dates are read day-first (03/04/2026 = 3 April); use `--monthfirst` for US exports.
   Preamble lines (bank name, account number, period) and opening/closing balance lines are skipped.
3. **Review the summary** and check a few rows per category against the statement. Read
   [references/category-rules.md](references/category-rules.md) for the default categories,
   how kinds are used and how to write a rules file.
4. **Resolve the uncategorized list** with the user in one batch ("what is 'Mystery vendor
   XYZ', 3,000 Tk on 12 Feb?"). Turn each answer into a rule in `rules.json` and rerun; do not
   edit categories one by one in the CSV unless the user prefers that.
5. **Check transfers.** Make sure moves between the user's own bank and bKash accounts, ATM
   withdrawals and loan principal are `transfer` or `financing`, not income or expense.
6. **Hand off** the categorized CSV to `bookkeeping-monthly-pnl`, and keep `rules.json` for
   next month.

## Output

```text
16 transactions from 2 file(s)
| Category | Kind | Count | In | Out |
| sales-income | income | 2 | 52500.00 | 0.00 |
| payroll | expense | 1 | 0.00 | 30000.00 |
| cash-withdrawal | transfer | 2 | 0.00 | 11000.00 |
Uncategorized (add a rule or categorize by hand):
    1 x     -3000.00  Mystery vendor XYZ
```

Exit code 1 means some rows are still uncategorized. The categorized CSV has the columns
`date, description, type, reference, account, amount, direction, balance, category, kind,
source, source_row` with amounts signed (+ money in, - money out).
