# Receipt fields and how they are read

| Field | Rule |
| --- | --- |
| date | First date on a line containing "date" or "তারিখ", else the first date anywhere. Day-first unless `--monthfirst`. Formats: 2026-03-14, 14/03/2026, 14-Mar-2026, March 15, 2026, Bangla digits |
| vendor | First of the top 8 lines that is not a heading (Invoice, Tax Invoice, Mushak, BIN, Date, phone, website, thank you), not mostly digits and not ending in an amount |
| total | Last amount on the last line labelled Grand Total, Net Payable, Total Payable, Amount Due, Amount Paid, Total Amount, সর্বমোট (high confidence); else a plain "Total"/"মোট" line (medium); else the largest amount (low, flagged) |
| subtotal | Last amount on a "Sub Total" line |
| vat | Last amount on a VAT / ভ্যাট / Tax line that is not a registration line; percentages are ignored |
| receipt_no | Value after Invoice/Receipt/Bill/Memo/Order/Challan No, or বিল/রসিদ নং |
| bin | Digits after "BIN" or "VAT Reg No"; Bangladesh BINs have 13 digits (older ones 9); other lengths are flagged |
| currency | USD when $ or USD appears, BDT for Tk, Taka, ৳, BDT, টাকা, else `--currency` |
| payment_method | bkash, nagad, rocket, upay, card (Visa, Mastercard, POS), bank transfer (NPSB, BEFTN, RTGS), cheque, cash (also নগদ) |

## Review reasons

- `no date found`, `no vendor name found`, `no total found`
- `total guessed as the largest amount`
- `total read from a plain 'Total' line; check it`
- `VAT is not smaller than the total`
- `subtotal X + VAT Y does not equal total Z` (VAT-inclusive receipts where subtotal equals total are accepted)
- `BIN should have 9 or 13 digits`

## Transcribing images well

- Copy every line top to bottom, including headers, BIN and totals.
- Keep numbers exactly as printed (commas, decimals, Bangla digits). Do not round.
- If a value is unreadable, write `[unreadable]` instead of guessing.
- One receipt per text file; name the file after the image so the CSV traces back to it.

## Keeping receipts

Keep the original images or PDFs alongside the CSV. Tax authorities generally expect
records to be kept for several years; the required period in Bangladesh depends on the law
and the type of record, so confirm it with the accountant.
