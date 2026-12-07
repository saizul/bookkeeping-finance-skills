---
name: bookkeeping-receipt-extraction
description: Turn expense receipts and bills (photos, PDFs, email receipts, OCR text) into a clean expense CSV. The agent reads images and PDFs itself; a script parses receipt text (English and Bangla, Bangla digits) to extract date, vendor, receipt or invoice number, BIN, currency, subtotal, VAT, total and payment method (cash, card, bKash, Nagad, Rocket, bank transfer), checks that subtotal plus VAT equals the total, and flags each receipt with a confidence level and review reasons. Use when the user shares receipts, bills, cash memos or invoices from suppliers and asks to log expenses, build an expense report, extract totals or VAT, or prepare receipts for their accountant. Not accounting or tax advice.
license: MIT
compatibility: Python 3.10+ standard library only. Offline; reads text files and writes only the --out file.
metadata:
  author: Saizul Amin
  version: "0.1.0"
---

# Receipt extraction to CSV

Collect expense receipts into one CSV that a bookkeeper can import, with every doubtful
receipt clearly flagged instead of silently guessed.

Paths below are relative to this skill's folder (in Claude Code: `${CLAUDE_SKILL_DIR}`).

## When to use

- "Log these receipts", "make an expense sheet from these bills"
- "How much VAT did we pay on these purchases?"
- Monthly expense claims, petty cash reconciliation, preparing a folder for the accountant

## When not to use

- Bank or bKash statements: `bookkeeping-categorize-statement`
- Writing invoices to customers: `bookkeeping-invoice-reminders`

## Workflow

1. **Get the receipts as text.** For photos and PDFs, read each one yourself and write its
   visible text, line by line, to `receipts/<name>.txt` (one receipt per file; keep the
   original layout and numbers exactly, do not compute anything). If text is already
   available (email receipt, PDF text layer, OCR output), save it as is.
2. **Run the extractor.**
   ```bash
   python3 scripts/receipt_to_csv.py receipts/ --out expenses.csv
   python3 scripts/receipt_to_csv.py receipts/shop.txt --json
   python3 scripts/receipt_to_csv.py receipts/ --monthfirst --currency USD
   ```
3. **Review flagged rows** (`needs_review` true). Compare each with the image: missing date,
   total guessed from the largest number, VAT larger than the total, subtotal plus VAT not
   equal to the total, BIN with the wrong number of digits. Correct the CSV, not the original
   text, and note what you changed.
4. **Add categories** with the user (meals, transport, supplies, software, utilities) or map
   them to the rules used in `bookkeeping-categorize-statement`.
5. **Check duplicates**: the same receipt photographed twice, or a card receipt that is also
   on the bank statement (that is fine for evidence, but count the expense once).
6. **Deliver** the CSV and a short summary: count, total per currency, total VAT, receipts
   needing review. See [references/receipt-fields.md](references/receipt-fields.md) for field rules.

## Output

```text
file,date,vendor,receipt_no,bin,currency,subtotal,vat,total,payment_method,confidence,needs_review,review_reasons
shop-vat.txt,2026-03-14,EXAMPLE SUPER SHOP LTD,ESS-2026-00042,0000000000101,BDT,830.00,124.50,954.50,bkash,high,False,
unclear.txt,,,,,BDT,,,1200.00,,low,True,total guessed as the largest amount; no date found; no vendor name found
```

Summary: 4 receipts, BDT 1,074.50 + USD 20.00, VAT BDT 124.50, 2 need review.
Exit code 1 means at least one receipt needs review.
