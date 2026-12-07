# Categories, kinds and rules files

## Kinds

| Kind | Counts in P&L | Counts in cash flow | Examples |
| --- | --- | --- | --- |
| income | yes | yes | sales, interest, refunds received |
| expense | yes | yes | rent, payroll, utilities, fees, VAT paid |
| transfer | no | yes | own bank to bKash, ATM cash withdrawal, cash deposit |
| financing | no | yes | loan received, loan principal repaid (interest is an expense) |
| unknown | by sign, flagged | yes | uncategorized rows |

VAT paid to NBR is shown as `tax-and-vat` (an expense line) so it is visible. A VAT-registered
business that claims input VAT credit, or that collects output VAT on sales, should ask its
accountant how to split VAT out of income and expenses; the script does not do VAT accounting.

## Built-in categories (first match wins, in this order)

| Category | Kind | Example keywords |
| --- | --- | --- |
| bank-and-mfs-charges | expense | cash out charge, service charge, SMS charge, excise duty, annual fee, charge, fee |
| transfers | transfer | own account, add money, transfer to bank, bKash to bank, fund transfer |
| cash-withdrawal | transfer (out) | ATM, cash withdrawal, cash out |
| cash-deposit | transfer (in) | cash in, cash deposit |
| utilities-electricity | expense | DESCO, DPDC, NESCO, BPDB, Palli Bidyut, prepaid meter, বিদ্যুৎ |
| utilities-water | expense | WASA, water bill |
| utilities-gas | expense | Titas, Karnaphuli, Jalalabad, Bakhrabad, gas bill |
| telecom-internet | expense | Grameenphone, Robi, Airtel, Banglalink, Teletalk, recharge, internet, Link3 |
| tax-and-vat | expense | VAT, Mushak, income tax, advance tax, NBR, e-challan, A-challan |
| salary-income | income (in) | salary, বেতন (money in) |
| payroll | expense (out) | salary, payroll, wages, bonus (money out) |
| rent | expense | house rent, office rent, rent, ভাড়া |
| online-purchases | expense | Daraz, Chaldal, Othoba, Pickaboo |
| transport | expense | Pathao, Uber, Obhai, Shohoz, fuel, octane, CNG |
| meals | expense | Foodpanda, HungryNaki, restaurant, food |
| loan-repayment / loan-received | financing | EMI, loan, installment |
| interest-income | income (in) | interest, profit paid (Islamic banks) |
| refunds | income (in) | refund, cashback, reversal |
| sales-income | income (in) | payment received, received money, invoice, sales, merchant settlement |

English keywords match whole words (so `fee` does not match `coffee`); Bangla keywords match
anywhere in the text. The text searched is the transaction type, description and counterparty.

bKash and Nagad exports often have a single positive Amount column. The sign comes from the
transaction type: Cash In, Received Money, Add Money, Refund and Remittance are money in;
Send Money, Cash Out, Payment, Mobile Recharge, Pay Bill and Transfer to Bank are money out.
A non-zero Fee or Charge column becomes its own `bank-and-mfs-charges` row.

## Rules file

User rules are tried before the defaults. Set `replace_defaults` to use only your rules.

```json
{
  "replace_defaults": false,
  "rules": [
    {"category": "sales-income", "kind": "income", "direction": "in", "keywords": ["acme example", "inv-"]},
    {"category": "software-subscriptions", "kind": "expense", "keywords": ["google workspace", "canva", "github"]},
    {"category": "owner-drawings", "kind": "transfer", "direction": "out", "keywords": ["01700000001"]}
  ]
}
```

- `direction` is `in`, `out` or `any` (default).
- Keywords are case-insensitive. Use a distinctive part of the description, not an amount.
- Counterparty phone numbers can be used as keywords: matching happens before masking.
- Keep category names stable month to month; the P&L groups by them.

## Common clean-up questions to ask the user

- Is this incoming transfer a sale, a loan, the owner putting money in, or a refund?
- Is this Send Money a supplier payment, a salary, or the owner taking money out?
- Which of these accounts are personal? (Mixing personal and business spending is the most
  common bookkeeping problem for small businesses; suggest a separate business account.)
