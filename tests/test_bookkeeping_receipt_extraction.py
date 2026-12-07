import csv
import io
import json

from conftest import FIXTURES, load_script, run_script

SKILL, SCRIPT = "bookkeeping-receipt-extraction", "receipt_to_csv.py"
rc = load_script(SKILL, SCRIPT)
R = FIXTURES / "receipts"


def ex(name):
    return rc.extract((R / name).read_text(encoding="utf-8"))


def test_vat_receipt_high_confidence():
    r = ex("shop-vat.txt")
    assert r["date"] == "2026-03-14" and r["vendor"] == "EXAMPLE SUPER SHOP LTD"
    assert r["receipt_no"] == "ESS-2026-00042" and r["bin"] == "0000000000101"
    assert (r["subtotal"], r["vat"], r["total"]) == ("830.00", "124.50", "954.50")
    assert r["payment_method"] == "bkash" and r["currency"] == "BDT"
    assert r["confidence"] == "high" and r["needs_review"] is False


def test_bangla_receipt():
    r = ex("cafe-bangla.txt")
    assert r["date"] == "2026-04-02" and r["vendor"] == "উদাহরণ ক্যাফে"
    assert r["receipt_no"] == "CF-771" and r["total"] == "120.00" and r["payment_method"] == "cash"
    assert r["confidence"] == "medium" and r["needs_review"] is True


def test_usd_receipt_month_name_date():
    r = ex("usd-saas.txt")
    assert r["date"] == "2026-03-15" and r["currency"] == "USD" and r["total"] == "20.00"
    assert r["payment_method"] == "card" and r["receipt_no"] == "2026-0315"


def test_unclear_receipt_flagged():
    r = ex("unclear.txt")
    assert r["confidence"] == "low" and r["needs_review"] is True
    assert "largest amount" in r["review_reasons"] and "no date" in r["review_reasons"]


def test_consistency_checks():
    text = "Example Store\nDate: 01/02/2026\nSub Total 100.00\nVAT 15.00\nGrand Total 150.00\nBIN: 1234567890\n"
    r = rc.extract(text)
    assert "does not equal total" in r["review_reasons"] and "BIN should have" in r["review_reasons"]
    inclusive = "Example Store\nDate: 01/02/2026\nSub Total 115.00\nVAT (incl) 15.00\nGrand Total 115.00\nCash\n"
    r = rc.extract(inclusive)
    assert r["needs_review"] is False and r["vat"] == "15.00"


def test_amounts_ignore_times_dates_and_percent():
    assert [str(a) for a in rc.amounts("14/03/2026 05:42 PM VAT 15% 124.50")] == ["124.50"]
    assert [str(a) for a in rc.amounts("Total 1,50,000.00")] == ["150000.00"]


def test_cli_dir_out_json_and_stdin(tmp_path):
    out = tmp_path / "exp.csv"
    r = run_script(SKILL, SCRIPT, str(R), "--out", str(out))
    assert r.returncode == 1 and "need review" in r.stdout
    rows = list(csv.DictReader(io.StringIO(out.read_text(encoding="utf-8"))))
    assert [x["file"] for x in rows] == ["cafe-bangla.txt", "shop-vat.txt", "unclear.txt", "usd-saas.txt"]
    r = run_script(SKILL, SCRIPT, str(R / "shop-vat.txt"), "--json")
    assert r.returncode == 0 and json.loads(r.stdout)[0]["total"] == "954.50"
    r = run_script(SKILL, SCRIPT, "-", stdin="Example Shop\nDate: 2026-05-01\nNet Payable Tk 500\n")
    assert r.returncode == 0 and "Example Shop" in r.stdout
    assert run_script(SKILL, SCRIPT, str(tmp_path / "none.txt")).returncode == 2
    empty = tmp_path / "empty"
    empty.mkdir()
    assert run_script(SKILL, SCRIPT, str(empty)).returncode == 2
