# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/).

## [Unreleased]

## [0.1.0] - 2026-12-07

### Added

- `bookkeeping-categorize-statement`: bank, bKash and Nagad CSV reader (header detection, debit/credit or signed amounts, transaction-type signs, fee rows, Tk/BDT/৳, Bangla digits, day-first dates), built-in Bangladesh category rules, custom JSON rules, account number masking
- `bookkeeping-monthly-pnl`: monthly P&L by category, net profit and margin, cash flow from statement balances or an opening balance, month-over-month changes, Markdown/JSON/CSV output
- `bookkeeping-invoice-reminders`: receivables aging (current, 1-30, 31-60, 61-90, 90+), part payments and overpayments, reminder stages, invoice checklist with Mushak 6.3 note, English and Bangla reminder templates
- `bookkeeping-receipt-extraction`: receipt text to CSV (date, vendor, receipt number, BIN, subtotal, VAT, total, currency, payment method) with confidence and review reasons
- `bookkeeping-bd-vat-tax-prep`: Bangladesh VAT and income tax preparation checklist and calendar template (not tax advice)
- `bookkeeping-reconcile-ledgers`: two-ledger matching by reference, amount and date tolerance, near matches, duplicates and totals
- Skill validator, plugin manifests, CI on Python 3.10-3.13 and release workflow.

[Unreleased]: https://github.com/saizul/bookkeeping-finance-skills/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/saizul/bookkeeping-finance-skills/releases/tag/v0.1.0
