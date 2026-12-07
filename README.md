# bookkeeping-finance-skills

[![CI](https://github.com/saizul/bookkeeping-finance-skills/actions/workflows/ci.yml/badge.svg)](https://github.com/saizul/bookkeeping-finance-skills/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/saizul/bookkeeping-finance-skills?sort=semver)](https://github.com/saizul/bookkeeping-finance-skills/releases)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Stars](https://img.shields.io/github/stars/saizul/bookkeeping-finance-skills?style=social)](https://github.com/saizul/bookkeeping-finance-skills/stargazers)

**Agent Skills that give Claude Code and Codex a repeatable small-business bookkeeping routine: categorize bank and bKash statements, build a monthly P&L and cash-flow summary, chase unpaid invoices, turn receipts into a CSV, prepare for Bangladesh VAT and tax, and reconcile two ledgers.**

Freelancers, shops, agencies and small companies usually keep their books in a mix of bank
statements, bKash and Nagad exports, spreadsheets and a folder of receipts. Once a month
somebody has to work out what came in, what went out, who still owes money and what the
accountant needs. These six skills turn that into a checklist the agent follows the same
way every time.

- **Deterministic scripts.** Five skills ship a standard-library-only Python script that
  reads CSV or text files and reports results as text, JSON or CSV, with CI-friendly exit codes.
- **Private by default.** Scripts are offline. Statements, invoices and receipts stay on your
  machine, and account, card and phone numbers are masked to the last 4 digits.
- **Built for Bangladesh.** bKash and Nagad statement formats, Tk, Taka, BDT and ৳ amounts
  with lakh-style commas, Bangla digits, day-first dates, DESCO/DPDC/WASA/Titas and telecom
  categories, Mushak 6.3 and 9.1 checklists, and reminder templates in English and Bangla.
- **Tested.** 75 unit tests on Python 3.10-3.13 in CI, plus a validator for the skill format
  and the plugin manifests.

> **Not tax, accounting or financial advice.** These skills organise records and produce
> drafts for a human to check. VAT and income tax thresholds, rates, forms and deadlines in
> Bangladesh change with each Finance Act: confirm them with [NBR](https://nbr.gov.bd) or a
> qualified tax adviser, and have an accountant prepare statutory accounts and returns.
> The skills never move money, log in to banks or wallets, or submit anything to NBR.

## Skills

| Skill | What it does | Try asking |
| --- | --- | --- |
| [bookkeeping-categorize-statement](skills/bookkeeping-categorize-statement/SKILL.md) | Reads bank, bKash and Nagad CSV exports (header detection, debit/credit or signed amounts, fees, Bangla digits), assigns category and kind with built-in BD rules plus your own, masks account numbers, lists what is still uncategorized | "Categorize my January bank and bKash statements" |
| [bookkeeping-monthly-pnl](skills/bookkeeping-monthly-pnl/SKILL.md) | Monthly P&L by category, net profit and margin, cash flow with opening and closing balances from the statements, month-over-month changes; transfers and loan principal kept out of profit | "Make a P&L for January to March and explain why cash went down" |
| [bookkeeping-invoice-reminders](skills/bookkeeping-invoice-reminders/SKILL.md) | Invoice fields checklist (Mushak 6.3 note), receivables aging in 30-day buckets with part payments, reminder stage per invoice, English and Bangla reminder drafts | "Who owes me money? Draft reminders for anything over 15 days" |
| [bookkeeping-receipt-extraction](skills/bookkeeping-receipt-extraction/SKILL.md) | Agent transcribes receipt images; script extracts date, vendor, receipt number, BIN, subtotal, VAT, total and payment method into CSV and flags doubtful receipts | "Turn these 12 receipt photos into an expense sheet" |
| [bookkeeping-bd-vat-tax-prep](skills/bookkeeping-bd-vat-tax-prep/SKILL.md) | Checklist and calendar for Bangladesh small businesses: e-TIN, trade licence, BIN vs turnover tax, Mushak 6.3 and 9.1, TDS/VDS, advance tax, annual return, records to keep, questions for the adviser | "What do I need to prepare for my VAT and income tax this year?" |
| [bookkeeping-reconcile-ledgers](skills/bookkeeping-reconcile-ledgers/SKILL.md) | Matches two ledgers by reference, amount and date tolerance; lists unmatched rows, near matches (fees, wrong dates), duplicates and the difference in totals | "Reconcile my bKash statement with the sales sheet for March" |

## Examples

```bash
# Categorize statements (rules.json is optional)
python3 skills/bookkeeping-categorize-statement/scripts/categorize.py bank.csv bkash.csv --rules rules.json --out categorized.csv

# Monthly P&L and cash flow
python3 skills/bookkeeping-monthly-pnl/scripts/pnl.py categorized.csv --csv pnl.csv

# Receivables aging and reminder stage
python3 skills/bookkeeping-invoice-reminders/scripts/invoice_aging.py invoices.csv --as-of 2026-04-17

# Receipt text files to an expense CSV
python3 skills/bookkeeping-receipt-extraction/scripts/receipt_to_csv.py receipts/ --out expenses.csv

# Reconcile a bKash statement with a sales ledger
python3 skills/bookkeeping-reconcile-ledgers/scripts/reconcile.py bkash.csv sales.csv --days 3 --amount-tolerance 20
```

Sample P&L (from the test fixtures):

```text
## 2026-01
| Income: sales-income | 52500.00 |
| Expense: payroll | 30000.00 |
| Expense: rent | 25000.00 |
| **Net profit (-10.5% margin)** | **-5526.00** |
Cash flow: opening 100000.00, in 52500.00, out 69026.00, net -16526.00, closing 83474.00 (statement balance)
```

Sample aging:

```text
| INV-1006 | Epsilon Example | 2025-12-16 | 122 | BDT 8000.00 | 90+ | final |
| INV-1002 | Beta Example Traders | 2026-02-16 | 60 | BDT 30000.00 (part paid) | 31-60 | final |
| INV-1003 | Gamma Example Studio | 2026-03-16 | 32 | BDT 25000.00 | 31-60 | firm |
Totals BDT: current 5000.00, 1-30 15000.00, 31-60 55000.00, 61-90 0.00, 90+ 8000.00; outstanding 83000.00
```

## Install

### Claude Code: plugin marketplace (recommended)

```text
/plugin marketplace add saizul/bookkeeping-finance-skills
/plugin install bookkeeping-finance-skills@bookkeeping-finance-skills
```

Plugin skills are namespaced, e.g. `/bookkeeping-finance-skills:bookkeeping-monthly-pnl`. Claude also picks
them up when your request matches a skill's description.

### Claude Code: copy the skills

```bash
git clone https://github.com/saizul/bookkeeping-finance-skills.git
mkdir -p ~/.claude/skills && cp -r bookkeeping-finance-skills/skills/* ~/.claude/skills/
```

Each release has one zip per skill and an all-skills zip under
[Releases](https://github.com/saizul/bookkeeping-finance-skills/releases).

### Codex CLI

```bash
git clone https://github.com/saizul/bookkeeping-finance-skills.git
mkdir -p ~/.agents/skills && cp -r bookkeeping-finance-skills/skills/* ~/.agents/skills/
```

[AGENTS.md](AGENTS.md) explains how Codex and other agents should use these skills.

### Any other agent

The skills follow the open [Agent Skills format](https://agentskills.io/specification): a
folder with `SKILL.md`, `scripts/` and `references/`. Every script also works on its own
with `--help`.

## How skills work

At startup the agent loads only each skill's `name` and `description`. When a request
matches, it reads that `SKILL.md` and follows its workflow; `references/` is read only when
a step points to it. Scripts run as normal commands, so their output is exact and repeatable.

## FAQ

**Is this a replacement for an accountant?**
No. It keeps the monthly records tidy and catches mistakes early, so the time you pay an
accountant or tax adviser for goes into judgement, not data entry.

**Do my statements leave my computer?**
The scripts are offline and only read the files you name. Your agent reads the results; avoid
pasting full statements into chats you do not control. Account numbers are masked in output.

**My bank only gives PDF statements.**
Most Bangladeshi internet banking portals and the bKash app or website can export CSV or
Excel; save Excel as CSV. For PDFs, copy the table to a spreadsheet first. Scanned PDFs need OCR.

**Does it do double-entry accounting?**
No. It is cash-basis bookkeeping for management purposes. Export the categorized CSV into
your accounting software if you use one.

**Are the Bangladesh VAT and tax figures current?**
They are reference points to verify, not facts. Every Finance Act can change thresholds,
rates, forms and deadlines; check https://nbr.gov.bd or ask your adviser.

## Roadmap

Ideas for new skills and checks (good first contributions):

- `bookkeeping-payroll-summary` - salary sheet, TDS on salary and payslips
- `bookkeeping-inventory-cogs` - stock movements and cost of goods sold for shops
- `bookkeeping-budget-vs-actual` - compare the monthly P&L with a budget
- Nagad, Rocket and bank-specific column presets with tests
- `.xlsx` statement input without third-party libraries

## Contributing

New rules, redacted statement layouts and fixes are welcome. See
[CONTRIBUTING.md](CONTRIBUTING.md):

```bash
python -m venv .venv && . .venv/bin/activate
pip install -r requirements-dev.txt
python tools/validate_skills.py && ruff check . && ruff format --check . && pytest
```

Please follow the [Code of Conduct](CODE_OF_CONDUCT.md) and report security issues privately
as described in [SECURITY.md](SECURITY.md). bKash, Nagad and other names are trademarks of
their owners; this project is independent and not affiliated with them or with NBR.

## Author

Built by Saizul Amin - [saizul.com](https://saizul.com/).

## License

[MIT](LICENSE) (c) Saizul Amin
