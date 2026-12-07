import json
from decimal import Decimal

from conftest import FIXTURES, load_script, run_script

SKILL, SCRIPT = "bookkeeping-reconcile-ledgers", "reconcile.py"
rec = load_script(SKILL, SCRIPT)


def fixture_report(**kw):
    left = rec.load((FIXTURES / "recon-bkash.csv").read_text(), "left")
    right = rec.load((FIXTURES / "recon-sales.csv").read_text(), "right")
    return rec.reconcile(left, right, **kw)


def test_reference_and_date_matching():
    r = fixture_report(days=3, amount_tolerance=Decimal("20"))
    how = sorted(m["how"] for m in r["matched"])
    assert how == ["date +/- 1d", "exact", "reference"]
    assert r["counts"] == {"left": 7, "right": 6, "matched": 3, "unmatched_left": 4, "unmatched_right": 3}
    assert r["totals"]["difference"] == "-2010.00"


def test_near_matches_and_duplicates():
    r = fixture_report(days=3, amount_tolerance=Decimal("20"))
    reasons = {n["left"]["reference"]: n["reason"] for n in r["near_matches"]}
    assert reasons["BKX1000004"] == "same amount, dates 8 days apart"
    assert reasons["BKX1000005"] == "amount differs by 10.00"
    assert r["duplicates_left"][0]["count"] == 2 and r["duplicates_right"] == []
    strict = fixture_report(days=3)
    assert all("differs" not in n["reason"] for n in strict["near_matches"])


def test_wider_date_tolerance_matches_more():
    r = fixture_report(days=10)
    assert r["counts"]["matched"] == 4


def test_flip_abs_and_debit_credit(tmp_path):
    bank = "Date,Description,Debit,Credit\n01/03/2026,Rent,5000,\n02/03/2026,Sale,,700\n"
    books = "date,memo,amount\n2026-03-01,Rent paid,5000\n2026-03-02,Sale,-700\n"
    left = rec.load(bank, "left")
    assert [str(x["amount"]) for x in left] == ["-5000", "700"]
    right = rec.load(books, "right", flip=True)
    r = rec.reconcile(left, right)
    assert r["counts"]["matched"] == 2
    r = rec.reconcile(rec.load(bank, "left", absolute=True), rec.load(books, "right", absolute=True))
    assert r["counts"]["matched"] == 2


def test_parse_helpers():
    assert rec.parse_amount("(1,200.50)") == Decimal("-1200.50")
    assert rec.parse_amount("৳ ১,০০০") == Decimal("1000")
    assert rec.parse_amount("-") is None
    assert rec.parse_date("09-Mar-2026").isoformat() == "2026-03-09"
    assert rec.norm_ref(" bkx-100 0001 ") == "BKX1000001"


def test_missing_header():
    try:
        rec.load("x,y\n1,2\n", "left")
    except ValueError as exc:
        assert "left" in str(exc)
    else:
        raise AssertionError


def test_cli(tmp_path):
    a, b = str(FIXTURES / "recon-bkash.csv"), str(FIXTURES / "recon-sales.csv")
    r = run_script(SKILL, SCRIPT, a, b, "--amount-tolerance", "20")
    assert r.returncode == 1 and "Near matches" in r.stdout and "Possible duplicate" in r.stdout
    out = tmp_path / "recon.csv"
    r = run_script(SKILL, SCRIPT, a, b, "--json", "--csv", str(out))
    data = json.loads(r.stdout)
    assert data["counts"]["matched"] == 3
    lines = out.read_text().splitlines()
    assert lines[0].startswith("status,side,row") and len(lines) == 1 + 6 + 7
    same = tmp_path / "same.csv"
    same.write_text("date,amount,reference\n2026-01-01,10,A1\n2026-01-02,20,A2\n")
    assert run_script(SKILL, SCRIPT, str(same), str(same)).returncode == 0
    assert run_script(SKILL, SCRIPT, str(same), str(same), "--no-ref").returncode == 0
    assert run_script(SKILL, SCRIPT, str(same), str(tmp_path / "nope.csv")).returncode == 2
    assert run_script(SKILL, SCRIPT, str(same), str(same), "--amount-tolerance", "x").returncode == 2
