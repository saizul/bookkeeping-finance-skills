# Reading a cash-basis P&L

## Cash basis vs accrual basis

The script counts income when money arrives and expenses when money leaves. An accountant
preparing financial statements usually uses accrual basis: income when invoiced, expenses
when incurred, with depreciation for equipment. For a small business the cash view is the
right management tool; for tax returns, loans and investors, use the accountant's figures.

## Why profit and cash differ

| Effect | Profit | Cash |
| --- | --- | --- |
| Owner takes money out (drawings) | no change | down |
| Loan received | no change | up |
| Loan principal repaid (EMI minus interest) | no change | down |
| Moving money from bank to bKash | no change | no change overall |
| Buying equipment | expense in cash basis (accountant would depreciate) | down |
| Customer pays an old invoice | income this month | up |

## Useful ratios

- **Net margin** = net profit / total income. Service businesses often aim above 20 percent.
- **Expense share**: each expense line as a percentage of income; watch the top three.
- **Runway** = closing cash / average monthly net outflow (only when the business is losing
  money). Below three months is a warning.

## Checks before sharing the numbers

- Every account used for business is included, and personal accounts are excluded.
- Uncategorized rows are fixed or immaterial.
- Large one-off items (equipment, annual fees, tax payments) are explained.
- Months with partial data (statement starts mid-month) are labelled as partial.

## Bangladesh notes

- VAT paid to NBR appears as `tax-and-vat`. If the business is VAT-registered, output VAT
  collected from customers is not really income; ask the accountant how to present it.
- Mobile financial service charges (bKash cash out, send money fees) add up; they are shown
  in `bank-and-mfs-charges`.
