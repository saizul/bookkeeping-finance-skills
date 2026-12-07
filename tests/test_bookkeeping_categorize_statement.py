import csv
import json
from decimal import Decimal

from conftest import FIXTURES, load_script, run_script

SKILL, SCRIPT = "bookkeeping-categorize-statement", "categorize.py"
cat = load_script(SKILL, SCRIPT)


def by_desc(rows):
    return {(r["description"] or r["type"]): r for r in rows}


def test_bank_statement_with_preamble_and_debit_credit():
    rows = cat.process((FIXTURES / "bank-statement.csv").read_text(encoding="utf-8"), source="bank")
    assert len(rows) == 10  # opening and closing balance lines skipped
    d = by_desc(rows)
    assert d["Office rent January"]["category"] == "rent"
    assert d["Office rent January"]["amount"] == "-25000.00"
    assert d["Payroll January staff"]["category"] == "payroll"
    assert d["SMS alert charge"]["category"] == "bank-and-mfs-charges"
    assert d["VAT deposit e-challan"]["category"] == "tax-and-vat"
    assert d["Grameenphone postpaid bill"]["category"] == "telecom-internet"
    assert d["Mystery vendor XYZ"]["category"] == "uncategorized"
    first = rows[0]
    assert first["date"] == "2026-01-02" and first["amount"] == "50000.00" and first["kind"] == "income"
    assert first["balance"] == "150000.00"


def test_account_and_card_numbers_are_masked():
    rows = cat.process((FIXTURES / "bank-statement.csv").read_text(encoding="utf-8"))
    text = json.dumps(rows)
    assert "4111111111111111" not in text and "************1111" in text
    assert "12345678901" not in text
    desco = next(r for r in rows if r["description"].startswith("DESCO"))
    assert desco["category"] == "utilities-electricity"


def test_bkash_types_signs_fees_and_bangla_digits():
    rows = cat.process((FIXTURES / "bkash-statement.csv").read_text(encoding="utf-8"), source="bkash")
    received = rows[0]
    assert received["date"] == "2026-01-03" and received["amount"] == "2500.00" and received["direction"] == "in"
    assert received["account"] == "*******0001"
    cash_out = [r for r in rows if r["reference"] == "BKX0000002"]
    assert [r["category"] for r in cash_out] == ["cash-withdrawal", "bank-and-mfs-charges"]
    assert cash_out[0]["amount"] == "-1000.00" and cash_out[1]["amount"] == "-18.50"
    recharge = next(r for r in rows if r["type"] == "Mobile Recharge")
    assert recharge["category"] == "telecom-internet" and recharge["amount"] == "-200.00"
    food = next(r for r in rows if r["type"] == "Payment")
    assert food["category"] == "meals"


def test_parse_amount_variants():
    p = cat.parse_amount
    assert p("1,50,000.00") == Decimal("150000.00")
    assert p("৳ ১,২০০") == Decimal("1200")
    assert p("(300)") == Decimal("-300")
    assert p("45.50 Dr") == Decimal("-45.50")
    assert p("Tk. 99") == Decimal("99")
    assert p("") is None and p("abc") is None


def test_parse_date_variants():
    p = cat.parse_date
    assert p("03/04/2026").isoformat() == "2026-04-03"
    assert p("03/04/2026", monthfirst=True).isoformat() == "2026-03-04"
    assert p("2026-01-31 10:00").isoformat() == "2026-01-31"
    assert p("5-Jan-26").isoformat() == "2026-01-05"
    assert p("Jan 5, 2026").isoformat() == "2026-01-05"
    assert p("31/02/2026") is None and p("") is None


def test_keyword_whole_word_and_direction():
    rules = cat.DEFAULT_RULES
    assert cat.categorize("Coffee house", Decimal("-100"), rules)[0] != "bank-and-mfs-charges"
    assert cat.categorize("Salary March", Decimal("50000"), rules) == ("salary-income", "income")
    assert cat.categorize("Salary March", Decimal("-50000"), rules) == ("payroll", "expense")
    assert cat.categorize("বিদ্যুৎ বিল", Decimal("-800"), rules)[0] == "utilities-electricity"


def test_signed_amount_with_drcr_column():
    text = "Date,Narration,Amount,Dr/Cr\n01/02/2026,Pathao ride,250,DR\n02/02/2026,Interest,12.5,CR\n"
    rows = cat.process(text)
    assert rows[0]["amount"] == "-250.00" and rows[0]["category"] == "transport"
    assert rows[1]["amount"] == "12.50" and rows[1]["category"] == "interest-income"


def test_custom_rules_file(tmp_path):
    rules = tmp_path / "rules.json"
    rules.write_text(json.dumps({"rules": [{"category": "supplies", "keywords": ["mystery vendor"]}]}))
    loaded = cat.load_rules(str(rules))
    assert loaded[0]["category"] == "supplies" and loaded[0]["kind"] == "expense"
    assert len(loaded) > len(cat.DEFAULT_RULES)
    only = tmp_path / "only.json"
    only.write_text(json.dumps({"replace_defaults": True, "rules": [{"category": "x", "keywords": ["y"]}]}))
    assert len(cat.load_rules(str(only))) == 1


def test_no_header_is_an_error():
    try:
        cat.process("foo,bar\n1,2\n")
    except ValueError as exc:
        assert "header" in str(exc)
    else:
        raise AssertionError("expected ValueError")


def test_cli_out_json_and_exit_codes(tmp_path):
    out = tmp_path / "cat.csv"
    r = run_script(
        SKILL, SCRIPT, str(FIXTURES / "bank-statement.csv"), str(FIXTURES / "bkash-statement.csv"), "--out", str(out)
    )
    assert r.returncode == 1 and "Uncategorized" in r.stdout and "Mystery vendor XYZ" in r.stdout
    with open(out, encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    assert len(rows) == 16 and rows[0]["date"] <= rows[-1]["date"]
    assert set(rows[0]) == set(cat.OUT_FIELDS)

    rules = tmp_path / "rules.json"
    rules.write_text(
        json.dumps(
            {
                "rules": [
                    {"category": "supplies", "keywords": ["mystery vendor"]},
                    {"category": "sales-income", "kind": "income", "direction": "in", "keywords": ["inv-1002"]},
                    {"category": "supplier-payments", "keywords": ["send money"], "direction": "out"},
                ]
            }
        )
    )
    r = run_script(
        SKILL,
        SCRIPT,
        str(FIXTURES / "bank-statement.csv"),
        str(FIXTURES / "bkash-statement.csv"),
        "--rules",
        str(rules),
        "--json",
    )
    assert r.returncode == 0, r.stdout
    data = json.loads(r.stdout)
    assert data["summary"]["uncategorized"] == []


def test_cli_errors(tmp_path):
    assert run_script(SKILL, SCRIPT, str(tmp_path / "missing.csv")).returncode == 2
    bad = tmp_path / "bad.csv"
    bad.write_text("a,b\n1,2\n")
    assert run_script(SKILL, SCRIPT, str(bad)).returncode == 2
