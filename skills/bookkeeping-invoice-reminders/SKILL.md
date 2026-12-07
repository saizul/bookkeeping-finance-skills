---
name: bookkeeping-invoice-reminders
description: Draft clear invoices and polite, escalating payment reminders, backed by a script that ages unpaid invoices from a CSV (number, client, issue and due dates, amount, currency, paid amount) into current, 1-30, 31-60, 61-90 and 90+ day buckets, handles part payments and overpayments, totals receivables per currency and client, and says which reminder to send (upcoming, friendly, firm or final). Includes an invoice fields checklist (with the Bangladesh Mushak 6.3 VAT invoice note for VAT-registered sellers) and reminder templates in English and Bangla. Use when the user asks to create or check an invoice, list who owes them money, age receivables, chase late payments, or write a payment reminder or final notice. Drafts only; nothing is sent without the user's approval. Not legal or accounting advice.
license: MIT
compatibility: Python 3.10+ standard library only. Offline; writes only the --csv file when asked. Never sends email or messages.
metadata:
  author: Saizul Amin
  version: "0.1.0"
---

# Invoices and payment reminders

Get paid on time with complete invoices and a steady, polite reminder routine. The script
works out who to remind and how firmly; you draft the messages for the user to review and
send themselves.

Never send email, SMS, WhatsApp or bKash requests on the user's behalf from this skill:
produce drafts. Never threaten legal action the user has not decided on.

Paths below are relative to this skill's folder (in Claude Code: `${CLAUDE_SKILL_DIR}`).

## When to use

- "Make an invoice for Acme for the March retainer", "is this invoice complete?"
- "Who owes me money?", "age my receivables", "which invoices are overdue?"
- "Write a reminder for invoice INV-1002", "final notice in Bangla"

## When not to use

- Matching customer payments received against invoices: `bookkeeping-reconcile-ledgers`
- Overall profit: `bookkeeping-monthly-pnl`
- Disputes over the contract itself: a lawyer

## Workflow

1. **Invoice drafting.** Collect seller and buyer details, line items, quantities, unit
   prices, VAT treatment, payment terms and payment methods. Check every field in
   [references/invoice-checklist.md](references/invoice-checklist.md). Number invoices in an
   unbroken sequence and state the due date as a date, not only "Net 15".
2. **Aging.** Export the invoice list to CSV (from the accounting tool, a spreadsheet or the
   user's notes) and run:
   ```bash
   python3 scripts/invoice_aging.py invoices.csv --as-of 2026-04-17
   python3 scripts/invoice_aging.py invoices.csv --json
   python3 scripts/invoice_aging.py invoices.csv --firm-after 21 --final-after 60 --csv aging.csv
   ```
   Columns: number, client, issue_date, due_date, amount, currency, paid_amount (synonyms
   such as "Invoice No", "Customer", "Due Date", "Paid" are accepted). Dates are day-first.
3. **Check the list with the user** before drafting: a payment may have arrived that is not
   recorded yet (run `bookkeeping-reconcile-ledgers` against the bank or bKash statement).
4. **Draft reminders** per stage using [references/reminder-templates.md](references/reminder-templates.md):
   upcoming (courtesy, 3 days before due), friendly (1-14 days late), firm (15-44), final
   (45+). Write in the language the client uses (English or Bangla), mention the invoice
   number, amount, original due date and how to pay; attach or link the invoice. Group
   several invoices for the same client into one message.
5. **Present drafts for approval** with the stage table. The user sends them.
6. **Escalation options** for final-stage invoices (pause work, payment plan, collections or
   legal advice) are the user's business decision; list them neutrally.

## Output

```text
| Invoice | Client | Due | Days overdue | Balance | Bucket | Reminder |
| INV-1006 | Epsilon Example | 2025-12-16 | 122 | BDT 8000.00 | 90+ | final |
| INV-1002 | Beta Example Traders | 2026-02-16 | 60 | BDT 30000.00 (part paid) | 31-60 | final |
| INV-1003 | Gamma Example Studio | 2026-03-16 | 32 | BDT 25000.00 | 31-60 | firm |
Totals BDT: current 5000.00, 1-30 15000.00, 31-60 55000.00, 61-90 0.00, 90+ 8000.00; outstanding 83000.00
```

Then one draft reminder per client, clearly marked DRAFT, for the user to edit and send.
Exit code 1 means at least one invoice is overdue.
