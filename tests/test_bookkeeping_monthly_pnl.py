import csv
import json

from conftest import FIXTURES, load_script, run_script

SKILL, SCRIPT = "bookkeeping-monthly-pnl", "pnl.py"
pnl = load_script(SKILL, SCRIPT)
cat = load_script("bookkeeping-categorize-statement", "categorize.py")


def categorized(tmp_path):
    rows = []
    for name in ("bank-statement.csv", "bkash-statement.csv"):
        rows += cat.process((FIXTURES / name).read_text(encoding="utf-8"), source=name[:-4])
    rows.sort(key=lambda r: (r["date"], r["source"], r["source_row"]))
    path = tmp_path / "cat.csv"
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=cat.OUT_FIELDS)
        w.writeheader()
        w.writerows(rows)
    return path


def test_monthly_pnl_and_cash_flow(tmp_path):
    rep = pnl.build(pnl.load([str(categorized(tmp_path))]))
    jan, feb = rep["months"]
    assert jan["month"] == "2026-01"
    assert jan["total_income"] == "52500.00"
    assert jan["expense"]["payroll"] == "30000.00"
    assert "cash-withdrawal" not in jan["expense"]  # transfers excluded from P&L
    assert jan["total_expense"] == "58026.00"
    assert jan["net_profit"] == "-5526.00"
    cf = jan["cash_flow"]
    assert cf["opening"] == "100000.00" and cf["closing"] == "83474.00"
    assert cf["outflows"] == "69026.00" and cf["basis"] == "statement balance"
    assert feb["cash_flow"]["opening"] == "83474.00" and feb["cash_flow"]["closing"] == "114474.00"
    assert feb["change_vs_previous"]["income_pct"] == "-23.8"
    assert rep["uncategorized_rows"] == 3


def test_opening_balance_without_balance_column(tmp_path):
    f = tmp_path / "simple.csv"
    f.write_text(
        "date,amount,category,kind\n"
        "2026-03-01,1000,sales-income,income\n"
        "2026-03-05,-400,rent,expense\n"
        "2026-03-06,-100,transfers,transfer\n"
        "2026-04-01,500,sales-income,income\n"
    )
    rep = pnl.build(pnl.load([str(f)]), opening=pnl.dec("200"))
    mar, apr = rep["months"]
    assert mar["net_profit"] == "600.00" and mar["margin_pct"] == "60.0"
    assert mar["cash_flow"]["opening"] == "200.00" and mar["cash_flow"]["closing"] == "700.00"
    assert apr["cash_flow"]["opening"] == "700.00" and apr["cash_flow"]["closing"] == "1200.00"
    assert rep["uncategorized_rows"] == 0
    no_open = pnl.build(pnl.load([str(f)]))
    assert no_open["months"][0]["cash_flow"]["opening"] is None


def test_kind_inferred_from_sign_and_exclude(tmp_path):
    f = tmp_path / "nokind.csv"
    f.write_text(
        "date,amount,category\n2026-05-01,300,consulting\n2026-05-02,-50,software\n2026-05-03,-80,owner-drawings\n"
    )
    rep = pnl.build(pnl.load([str(f)]))
    m = rep["months"][0]
    assert m["income"] == {"consulting": "300.00"} and m["expense"] == {"software": "50.00"}
    rep2 = pnl.build(pnl.load([str(f)]), exclude=set())
    assert rep2["months"][0]["expense"]["owner-drawings"] == "80.00"


def test_cli_markdown_json_csv(tmp_path):
    src = categorized(tmp_path)
    r = run_script(SKILL, SCRIPT, str(src))
    assert r.returncode == 1 and "## 2026-01" in r.stdout and "Net profit" in r.stdout and "Warning" in r.stdout
    r = run_script(SKILL, SCRIPT, str(src), "--json", "--month", "2026-02")
    data = json.loads(r.stdout)
    assert [m["month"] for m in data["months"]] == ["2026-02"]
    out = tmp_path / "pnl.csv"
    run_script(SKILL, SCRIPT, str(src), "--csv", str(out))
    lines = out.read_text().splitlines()
    assert lines[0] == "month,section,line,amount" and "2026-01,total,net_profit,-5526.00" in lines


def test_cli_errors(tmp_path):
    bad = tmp_path / "bad.csv"
    bad.write_text("date,amount\n2026-01-01,5\n")
    r = run_script(SKILL, SCRIPT, str(bad))
    assert r.returncode == 2 and "category" in r.stderr
    bad.write_text("date,amount,category\n01/01/2026,5,x\n")
    assert run_script(SKILL, SCRIPT, str(bad)).returncode == 2
    good = tmp_path / "g.csv"
    good.write_text("date,amount,category,kind\n2026-01-01,5,x,income\n")
    assert run_script(SKILL, SCRIPT, str(good), "--opening", "abc").returncode == 2
    assert run_script(SKILL, SCRIPT, str(good)).returncode == 0
