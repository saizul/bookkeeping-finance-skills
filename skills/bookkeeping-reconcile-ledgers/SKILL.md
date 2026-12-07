---
name: bookkeeping-reconcile-ledgers
description: Reconcile two ledgers with a script, such as a bank statement against the books, a bKash or Nagad statement against a sales ledger, or a payment gateway settlement against orders. It auto-detects date, amount or debit/credit, reference (Trx ID, invoice or cheque number) and description columns, matches by reference and amount first, then by equal amount within a date tolerance, and reports matched pairs, unmatched rows on each side, near matches (same amount with dates further apart, or small amount differences such as fees), possible duplicates and the difference in totals, as text, JSON or CSV. Use when the user asks to reconcile accounts, match payments to invoices or sales, find missing or duplicate transactions, or explain why the bank balance and the books disagree. Not accounting advice.
license: MIT
compatibility: Python 3.10+ standard library only. Offline and read-only; writes only the --csv file when asked.
metadata:
  author: Saizul Amin
  version: "0.1.0"
---

# Reconcile two ledgers

Find out exactly why two records of the same money disagree: what is in one and not the
other, what matches only roughly, and what was recorded twice. The script makes the
matching repeatable; you explain the differences and propose corrections for the user to
approve.

Paths below are relative to this skill's folder (in Claude Code: `${CLAUDE_SKILL_DIR}`).

## When to use

- Month-end bank reconciliation: statement vs cash book or accounting export
- "Which customers paid by bKash this month and which invoices are still open?"
- Payment gateway or courier COD settlements vs orders
- "The bank says 1,13,942 but my sheet says 1,10,000, why?"

## When not to use

- Categorizing a single statement: `bookkeeping-categorize-statement`
- Aging unpaid invoices: `bookkeeping-invoice-reminders` (reconcile first to mark paid ones)

## Workflow

1. **Get both files as CSV** for the same period, plus a few days either side for timing
   differences. Ask which side is the source of truth (usually the bank or wallet statement).
2. **Agree the sign convention.** Bank statements show money in as positive; a sales ledger
   lists sales as positive too, but an expense ledger may list payments as positive. Use
   `--flip-right` when the signs are opposite, or `--abs` to ignore signs.
3. **Run the reconciliation.**
   ```bash
   python3 scripts/reconcile.py bank.csv books.csv
   python3 scripts/reconcile.py bkash.csv sales.csv --days 3 --amount-tolerance 20
   python3 scripts/reconcile.py bank.csv expenses.csv --flip-right --csv recon.csv
   python3 scripts/reconcile.py bank.csv books.csv --json
   ```
4. **Work through the exceptions** with [references/reconciliation-guide.md](references/reconciliation-guide.md):
   near matches (fees deducted, typos, wrong dates), unmatched statement rows (bank charges,
   interest, unrecorded sales or expenses), unmatched book rows (uncleared cheques, payments
   not yet received, errors), duplicates.
5. **Propose adjusting entries** as a table (date, description, amount, which ledger, why).
   Do not edit the user's files until they approve.
6. **Confirm the result**: after the proposed entries, the adjusted balances should agree.
   Show the reconciliation statement.

## Output

```text
recon-bkash.csv: 7 rows, total 7440.00
recon-sales.csv: 6 rows, total 9450.00
Difference (recon-bkash.csv - recon-sales.csv): -2010.00
Matched: 3
Unmatched in recon-bkash.csv (4, total 3190.00): ...
Near matches to check:
  2026-03-20  990.00  BKX1000005  <->  2026-03-20  1000.00  Example Customer E  (amount differs by 10.00)
Possible duplicate in recon-bkash.csv (2x): 2026-03-21  500.00  BKX1000006
```

Then a short explanation per exception and the proposed entries. Exit code 1 means
unmatched rows or duplicates remain.
