# AGENTS.md

Guidance for Codex CLI and other coding agents that use or work on this repository.

## Using the skills

The skills live in `skills/<name>/SKILL.md` and follow the Agent Skills format.

1. Pick the skill whose `description` matches the user's request:

   | Request is about | Skill |
   | --- | --- |
   | categorizing bank, bKash or Nagad statements, "where did the money go" | `bookkeeping-categorize-statement` |
   | profit and loss, monthly summary, cash flow, month-on-month | `bookkeeping-monthly-pnl` |
   | invoices, who owes money, overdue payments, reminder drafts | `bookkeeping-invoice-reminders` |
   | receipts, bills, expense sheets, VAT on purchases | `bookkeeping-receipt-extraction` |
   | Bangladesh VAT, BIN, e-TIN, Mushak, income tax return prep | `bookkeeping-bd-vat-tax-prep` |
   | matching two ledgers, bank reconciliation, missing or duplicate payments | `bookkeeping-reconcile-ledgers` |

   A typical month: categorize, then P&L, then reconcile, then invoice reminders.
2. Read that `SKILL.md` completely and follow its Workflow section in order.
3. Paths such as `scripts/x.py` and `references/y.md` are relative to the skill folder.
   `${CLAUDE_SKILL_DIR}` in the text means that folder.

## Safety rules (apply to every skill)

- Not tax, accounting or financial advice. Say the output is a bookkeeping aid and recommend
  a qualified accountant or tax adviser for statutory accounts, tax computations and filings.
  Never say a business "owes" or "is exempt from" a specific tax.
- Never move money, initiate payments or transfers, log in to banks, bKash or Nagad, ask for
  passwords, PINs or OTPs, or submit returns or forms to NBR. Produce drafts and checklists.
- Never send invoices or reminders yourself; present drafts for the user to send.
- Financial files are confidential and stay local. Do not upload them anywhere, and quote only
  the rows needed to explain a finding.
- Never print full account, card or phone numbers; mask them to the last 4 digits.
- Bangladesh thresholds, rates, forms and deadlines change with each Finance Act; mark them
  "verify with NBR (https://nbr.gov.bd) or your adviser".
- Do not edit the user's ledgers or statements unless asked; propose changes as a table first.

## Working on this repository

```bash
pip install -r requirements-dev.txt
python tools/validate_skills.py
ruff check . && ruff format --check .
pytest
```

- Scripts: Python 3.10+ standard library only, `#!/usr/bin/env python3`, `argparse` with
  `--help`, `--json` for structured output, exit 0/1/2 (ok / findings / error), `Decimal` for money.
- Every script needs tests in `tests/`. Use `Example` company names and obviously fake
  account numbers, phone numbers and Trx IDs in fixtures.
