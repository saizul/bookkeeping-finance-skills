import datetime as dt
import json

from conftest import FIXTURES, load_script, run_script

SKILL, SCRIPT = "bookkeeping-invoice-reminders", "invoice_aging.py"
ia = load_script(SKILL, SCRIPT)
AS_OF = dt.date(2026, 4, 17)


def report():
    return ia.age(ia.load((FIXTURES / "invoices.csv").read_text()), AS_OF)


def test_buckets_and_stages():
    r = report()
    items = {x["number"]: x for x in r["open_invoices"]}
    assert "INV-1001" not in items  # fully paid
    assert "INV-1008" not in items  # overpaid
    assert items["INV-1006"]["bucket"] == "90+" and items["INV-1006"]["reminder"] == "final"
    assert items["INV-1002"]["balance"] == "30000.00" and items["INV-1002"]["partially_paid"] is True
    assert items["INV-1002"]["days_overdue"] == 60 and items["INV-1002"]["bucket"] == "31-60"
    assert items["INV-1003"]["reminder"] == "firm"
    assert items["INV-1005"]["days_overdue"] == 1 and items["INV-1005"]["reminder"] == "friendly"
    assert items["INV-1007"]["bucket"] == "current" and items["INV-1007"]["reminder"] == "upcoming"
    assert r["open_invoices"][0]["number"] == "INV-1006"  # most overdue first
    assert r["overdue_count"] == 5


def test_totals_per_currency_and_client():
    r = report()
    assert r["totals"]["BDT"]["total"] == "83000.00"
    assert r["totals"]["BDT"]["31-60"] == "55000.00"
    assert r["totals"]["USD"]["1-30"] == "1200.00"
    assert r["by_client"][0] == {"client": "Beta Example Traders", "currency": "BDT", "balance": "30000.00"}
    assert r["overpaid"] == [{"number": "INV-1008", "client": "Eta Example", "credit": "500.00"}]


def test_bucket_and_stage_boundaries():
    assert [ia.bucket(d) for d in (0, 1, 30, 31, 60, 61, 90, 91)] == [
        "current",
        "1-30",
        "1-30",
        "31-60",
        "31-60",
        "61-90",
        "61-90",
        "90+",
    ]
    assert ia.stage(-5) == "none" and ia.stage(-3) == "upcoming" and ia.stage(0) == "upcoming"
    assert ia.stage(14) == "friendly" and ia.stage(15) == "firm" and ia.stage(44) == "firm" and ia.stage(45) == "final"
    assert ia.stage(20, firm=21, final=60) == "friendly"


def test_dates_and_amounts():
    assert ia.parse_date("03/04/2026") == dt.date(2026, 4, 3)
    assert ia.parse_date("03/04/2026", monthfirst=True) == dt.date(2026, 3, 4)
    assert ia.parse_date("৩১/১২/২০২৬") == dt.date(2026, 12, 31)
    assert ia.parse_date("5 Mar 2026") == dt.date(2026, 3, 5)
    assert str(ia.parse_amount("Tk 1,50,000.50")) == "150000.50"
    assert str(ia.parse_amount("")) == "0"


def test_missing_columns_and_bad_values():
    for text, msg in [
        ("Client,Amount\nA,1\n", "missing column"),
        ("number,client,due_date,amount\n1,A,someday,5\n", "line 2"),
    ]:
        try:
            ia.load(text)
        except ValueError as exc:
            assert msg in str(exc)
        else:
            raise AssertionError(text)


def test_cli(tmp_path):
    r = run_script(SKILL, SCRIPT, str(FIXTURES / "invoices.csv"), "--as-of", "2026-04-17")
    assert r.returncode == 1 and "INV-1006" in r.stdout and "outstanding 83000.00" in r.stdout
    r = run_script(SKILL, SCRIPT, str(FIXTURES / "invoices.csv"), "--as-of", "2026-01-01", "--json")
    data = json.loads(r.stdout)
    assert r.returncode == 1 and data["overdue_count"] == 1  # only INV-1006 is late on 1 Jan
    r = run_script(SKILL, SCRIPT, str(FIXTURES / "invoices.csv"), "--as-of", "2025-12-01")
    assert r.returncode == 0
    out = tmp_path / "aging.csv"
    run_script(SKILL, SCRIPT, str(FIXTURES / "invoices.csv"), "--as-of", "2026-04-17", "--csv", str(out))
    assert out.read_text().splitlines()[0].startswith("number,client,issue_date,due_date")
    stdin = "number,client,due_date,amount\nX-1,Test Example,2026-01-01,100\n"
    r = run_script(SKILL, SCRIPT, "-", "--as-of", "2026-01-10", stdin=stdin)
    assert r.returncode == 1 and "friendly" in r.stdout
    assert run_script(SKILL, SCRIPT, str(tmp_path / "nope.csv")).returncode == 2
    assert run_script(SKILL, SCRIPT, str(FIXTURES / "invoices.csv"), "--as-of", "bad").returncode == 2
