---
name: bookkeeping-monthly-pnl
description: Build a monthly profit and loss statement and cash-flow summary from categorized transactions with a script that totals income and expense categories per month, computes net profit and margin, excludes transfers between own accounts, cash withdrawals and loan principal from the P&L, derives opening and closing cash from statement balances (or an --opening balance), and shows month-over-month changes, as Markdown, JSON or CSV. Use when the user asks for a P&L, profit and loss, income statement, monthly summary, cash-flow summary, how much they earned or spent, or month-on-month comparison from bank, bKash or ledger data. Not accounting or financial advice.
license: MIT
compatibility: Python 3.10+ standard library only. Offline; writes only the --csv file when asked.
metadata:
  author: Saizul Amin
  version: "0.1.0"
---

# Monthly P&L and cash-flow summary

A cash-basis monthly P&L for a small business or freelancer, built from categorized
transactions, plus a plain cash-flow line per month. It answers "did we make money, where
did it go, and how much cash do we have?" It is not an accrual-basis statement and not a
substitute for accounts prepared by an accountant.

Paths below are relative to this skill's folder (in Claude Code: `${CLAUDE_SKILL_DIR}`).

## When to use

- "Make a P&L for January to March", "how much profit did we make last month?"
- "Why is cash down even though we were profitable?"
- Month-end review before sending figures to a partner, investor or accountant

## When not to use

- Raw statements without categories: run `bookkeeping-categorize-statement` first
- Unpaid invoices and receivables: `bookkeeping-invoice-reminders`
- Tax computations or filing: `bookkeeping-bd-vat-tax-prep` and a tax adviser

## Workflow

1. **Get categorized data** (output of `categorize.py`, or any CSV with `date` in
   YYYY-MM-DD, signed `amount`, `category` and optionally `kind`, `balance`, `source`).
2. **Run the report.**
   ```bash
   python3 scripts/pnl.py categorized.csv
   python3 scripts/pnl.py categorized.csv --month 2026-02
   python3 scripts/pnl.py categorized.csv --opening 25000 --csv pnl.csv
   python3 scripts/pnl.py categorized.csv --json
   ```
   `--exclude` lists categories kept out of the P&L (default: transfers, cash-withdrawal,
   cash-deposit, loan-repayment, loan-received, owner-drawings).
3. **Check the warnings.** Exit code 1 means uncategorized rows were counted by sign only;
   fix them in the categorize step if they are material.
4. **Explain the result** in plain language: total income, the 3 largest expense lines,
   net profit and margin, and the cash movement. Point out why profit and cash differ
   (transfers, loan repayments, owner drawings, timing). See
   [references/reading-the-pnl.md](references/reading-the-pnl.md).
5. **Compare months** using the month-over-month line and call out unusual changes (a new
   expense category, income down more than 20 percent).
6. **Caveat**: cash basis, from the statements supplied only; cash sales not deposited and
   expenses paid from personal accounts are missing unless added.

## Output

```text
## 2026-01
| Income: sales-income | 52500.00 |
| **Total income** | **52500.00** |
| Expense: payroll | 30000.00 |
| Expense: rent | 25000.00 |
| **Total expenses** | **58026.00** |
| **Net profit (-10.5% margin)** | **-5526.00** |
Cash flow: opening 100000.00, in 52500.00, out 69026.00, net -16526.00, closing 83474.00 (statement balance)
```

Follow with a three-line summary and next actions (for example: chase overdue invoices,
review the rising transport cost). Not accounting advice.
