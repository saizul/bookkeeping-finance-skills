# Contributing to bookkeeping-finance-skills

Thank you for helping! New category rules, statement layouts, fixes, redacted fixtures and
clearer docs are all welcome. Comment on an issue before you start so nobody else picks the
same one.

## Good first issues

1. categorize.py: column presets and tests for more Bangladeshi bank exports (redacted)
2. categorize.py: Nagad and Rocket transaction types
3. pnl.py: `--compare-budget budget.csv` for budget vs actual
4. invoice_aging.py: per-client reminder grouping in the JSON output
5. receipt_to_csv.py: more Bangla receipt labels (সাবটোটাল variants, ভ্যাট নিবন্ধন নং)
6. reconcile.py: many-to-one matching (one settlement covering several sales)
7. New skill: payroll summary with salary TDS (see roadmap)

## Development setup

```bash
git clone https://github.com/saizul/bookkeeping-finance-skills.git
cd bookkeeping-finance-skills
python -m venv .venv && . .venv/bin/activate
pip install -r requirements-dev.txt
python tools/validate_skills.py
ruff check . && ruff format --check .
pytest
```

## Write a new skill

1. Copy `templates/skill/` to `skills/<your-skill>/` and rename it in the frontmatter.
2. Write the description with a clear "Use when ..." sentence.
3. Keep `SKILL.md` under 400 lines; move detail to `references/`.
4. Add the skill to `.claude-plugin/marketplace.json`, the README table, `AGENTS.md` and
   `CHANGELOG.md`, and add tests for its script.

## Quality bar

- Scripts are offline, standard-library only, and use `Decimal` for money.
- Results say what is wrong, where, and what to do next.
- No real statements, account numbers, phone numbers, names or amounts from real businesses
  in fixtures; use `Example` companies and obviously fake numbers.
- Bangladesh tax content always says to verify with NBR or an adviser.

## Pull request process

Run the validator, ruff and pytest locally, update `CHANGELOG.md` under *Unreleased*, and
describe what you tested in the PR.
