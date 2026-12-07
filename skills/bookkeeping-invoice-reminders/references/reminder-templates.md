# Payment reminder templates

Replace the `{placeholders}`. Keep reminders short, specific and friendly; assume a mistake,
not bad faith, until the final stage. Mark every draft DRAFT until the user approves it.

## Upcoming (courtesy, about 3 days before due)

**English**

> Subject: Invoice {number} due on {due_date}
>
> Hi {first_name},
>
> A quick heads-up that invoice {number} for {currency} {balance} is due on {due_date}. You
> can pay by {payment_methods}, quoting {number} as the reference. The invoice is attached
> again for convenience.
>
> Thank you,
> {sender}

**Bangla**

> বিষয়: ইনভয়েস {number}, পরিশোধের তারিখ {due_date}
>
> প্রিয় {first_name},
>
> মনে করিয়ে দিচ্ছি, ইনভয়েস {number} এর {balance} টাকা পরিশোধের তারিখ {due_date}।
> {payment_methods} এর মাধ্যমে পরিশোধ করা যাবে, রেফারেন্সে {number} লিখবেন। ইনভয়েসটি আবার সংযুক্ত করলাম।
>
> ধন্যবাদ,
> {sender}

## Friendly (1-14 days overdue)

**English**

> Subject: Reminder: invoice {number} ({currency} {balance})
>
> Hi {first_name},
>
> I hope all is well. Invoice {number} for {currency} {balance} was due on {due_date} and I
> have not seen the payment yet. If it is already on its way, please ignore this note and
> thank you. Otherwise could you let me know when to expect it?

**Bangla**

> প্রিয় {first_name},
>
> আশা করি ভালো আছেন। ইনভয়েস {number} এর {balance} টাকা {due_date} তারিখে পরিশোধযোগ্য ছিল, এখনও পেমেন্টটি
> পাইনি। ইতিমধ্যে পাঠিয়ে থাকলে ধন্যবাদ, এই বার্তাটি উপেক্ষা করবেন। না হলে কবে নাগাদ পেতে পারি জানালে উপকৃত হব।

## Firm (15-44 days overdue)

**English**

> Subject: Overdue: invoice {number}, {days_overdue} days
>
> Hi {first_name},
>
> Invoice {number} for {currency} {balance} is now {days_overdue} days overdue (due
> {due_date}). Please arrange payment by {new_date} or let me know if there is an issue with
> the invoice so we can sort it out. If a payment plan would help, I am open to discussing one.

**Bangla**

> প্রিয় {first_name},
>
> ইনভয়েস {number} এর {balance} টাকা {days_overdue} দিন ধরে বকেয়া ({due_date} তারিখে পরিশোধযোগ্য ছিল)।
> অনুগ্রহ করে {new_date} তারিখের মধ্যে পরিশোধ করুন, অথবা ইনভয়েসে কোনো সমস্যা থাকলে জানান। কিস্তিতে
> পরিশোধ সুবিধাজনক হলে সেটি নিয়েও আলোচনা করতে পারি।

## Final (45+ days overdue)

Only include consequences the user has decided on and that the contract allows (for example
pausing work or late fees). Never threaten legal action unless the user explicitly decides to.

**English**

> Subject: Final reminder: invoice {number}
>
> Dear {first_name},
>
> Despite earlier reminders on {reminder_dates}, invoice {number} for {currency} {balance}
> remains unpaid since {due_date}. Please pay by {final_date}. {agreed_consequence}
> If you have already paid, please send the transaction reference so I can match it.

**Bangla**

> প্রিয় {first_name},
>
> {reminder_dates} তারিখে মনে করিয়ে দেওয়ার পরও ইনভয়েস {number} এর {balance} টাকা {due_date} থেকে বকেয়া
> রয়েছে। অনুগ্রহ করে {final_date} তারিখের মধ্যে পরিশোধ করুন। {agreed_consequence}
> ইতিমধ্যে পরিশোধ করে থাকলে ট্রানজেকশন রেফারেন্সটি পাঠান, মিলিয়ে নেব।

## Tips

- One message per client covering all their open invoices, oldest first.
- Send to the person who approves payments and copy the accounts contact if known.
- Part-paid invoices: thank them for the part payment and state the remaining balance.
- Log each reminder date; the final notice should cite earlier dates.
