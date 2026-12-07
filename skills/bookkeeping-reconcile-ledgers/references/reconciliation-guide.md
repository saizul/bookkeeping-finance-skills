# Reconciliation guide

## Typical reasons for differences

| Seen as | Likely cause | Usual fix (user decides) |
| --- | --- | --- |
| Statement row, no book row, small amount | Bank charge, SMS fee, excise duty, MFS fee | Record the charge in the books |
| Statement credit, no book row | Unrecorded sale, interest, refund, owner deposit | Ask what it was, then record it |
| Book row, no statement row, near period end | Cheque issued but not yet cleared, payment in transit | Leave as a reconciling item; check next month |
| Book row, no statement row, old | Payment never made or recorded twice in books | Investigate; reverse if wrong |
| Near match, amount slightly lower on statement | Gateway or MFS fee deducted, customer paid less | Record the fee or the short payment |
| Near match, same amount, dates far apart | Wrong date in books, or a different transaction | Check references before linking |
| Duplicate on one side | Imported twice, or genuinely two payments | Check Trx IDs; remove only true duplicates |

## Bank reconciliation statement layout

```text
Balance per bank statement at 31 Mar 2026          113,942.50
Add: deposits in transit                              5,000.00
Less: cheques issued not yet presented               (8,000.00)
Adjusted bank balance                               110,942.50

Balance per books at 31 Mar 2026                    111,000.00
Less: bank charges not yet recorded                     (57.50)
Adjusted book balance                               110,942.50
```

The two adjusted balances must be equal. If they are not, there is still an unexplained
item; do not force it with a balancing entry.

## Tips

- Reconcile every month; differences are far harder to explain after a year.
- Always carry a payment reference (invoice number) in transfers and bKash payments so the
  reference pass can match automatically.
- `--days 3` suits bank transfers; card and gateway settlements may need 5 to 7 days.
- For bKash merchant settlements that batch many sales into one bank credit, reconcile the
  bKash statement against the sales ledger first, then the settlement total against the bank.
- Never delete source rows; record corrections as new entries with a note.
