---
name: bookkeeping-bd-vat-tax-prep
description: Prepare a Bangladesh small business or freelancer for VAT and income tax work with a checklist, not tax advice. Covers registrations (e-TIN, trade licence, BIN and VAT registration versus turnover tax enlistment), Mushak 6.3 VAT invoices, the monthly VAT return (Mushak 9.1), withholding at source (TDS on income tax, VDS on VAT), advance tax, the annual income tax return and its deadline, the documents and ledgers to collect, and a month-by-month calendar, while stating clearly that thresholds, rates, forms and deadlines change with every Finance Act and must be confirmed with NBR (nbr.gov.bd) or a tax adviser. Use when the user asks what VAT or tax registrations their Bangladeshi business needs, what to prepare for the VAT return or income tax return, which records to keep, or wants a tax-prep checklist or calendar for an accountant. Not tax, legal or accounting advice.
license: MIT
compatibility: No script. Uses the reference checklist; works offline.
metadata:
  author: Saizul Amin
  version: "0.1.0"
---

# Bangladesh VAT and tax prep checklist

Help the user arrive at their accountant or tax adviser organised: the right registrations,
the right records, and a calendar of what is due. This skill never computes a tax liability
or tells the user what to file, and never submits anything to NBR systems.

**Not tax advice.** Bangladesh VAT and income tax thresholds, rates, forms and deadlines
change with each annual Finance Act, SROs and NBR orders. Treat every number in the
references as a pointer to verify, not a fact. Always recommend confirming with the current
NBR guidance at https://nbr.gov.bd or a qualified tax adviser / VAT consultant.

Paths below are relative to this skill's folder (in Claude Code: `${CLAUDE_SKILL_DIR}`).

## When to use

- "Do I need a BIN for my small shop / agency / online business?"
- "What do I need to prepare for my income tax return?"
- "Make a monthly VAT and tax calendar for my business"
- "What records should I keep for my accountant?"

## When not to use

- Categorizing transactions: `bookkeeping-categorize-statement`
- Profit figures for the return: `bookkeeping-monthly-pnl` (then the accountant adjusts them)
- Tax law interpretation, disputes, audits, penalties: a tax adviser or lawyer
- Other countries: this checklist is Bangladesh-specific

## Workflow

1. **Profile the business** with a few questions: legal form (sole proprietor, partnership,
   private limited company), activity (goods, services, export of services, freelancing,
   e-commerce), annual turnover range, whether it already has e-TIN, trade licence and BIN,
   whether it has employees, rents premises, or pays suppliers who need withholding.
2. **Walk the checklist** in [references/bd-checklist.md](references/bd-checklist.md):
   registrations, VAT status (registration, turnover tax enlistment or neither, by turnover
   and activity), invoicing, withholding, returns. Mark each item done, missing or "ask
   the adviser". Do not decide VAT status for the user; show which threshold question
   decides it and that the current threshold must be confirmed.
3. **List the documents to collect** (bank and bKash statements, sales and purchase
   registers, Mushak forms, challans, salary sheets, rent agreements, withholding
   certificates, fixed asset purchases, loan statements). Point to the other skills to
   produce the ledgers.
4. **Build a calendar** from [references/bd-tax-calendar.md](references/bd-tax-calendar.md)
   with the user's own months, each line marked "verify current deadline".
5. **Prepare questions for the adviser**: everything marked unclear, plus anything unusual
   (foreign income, export proceeds, mixed personal and business accounts, late filings).
6. **Close with the disclaimer** and the NBR link. Never give a definitive "you owe X" or
   "you are exempt".

## Output

```text
Business profile: sole proprietor, digital services, turnover about BDT 40 lakh, has e-TIN and trade licence, no BIN.
Checklist
  [done]     e-TIN
  [done]     Trade licence (renew by 30 June; verify with city corporation)
  [ask]      VAT: registration vs turnover tax vs not required; depends on current turnover thresholds and activity
  [missing]  Sales register and purchase register for the last 12 months
  [missing]  Bank and bKash statements July-June
Calendar (verify every date with NBR or your adviser) ...
Questions for your tax adviser ...
Not tax advice. Confirm thresholds, rates and deadlines for the current fiscal year at https://nbr.gov.bd.
```
