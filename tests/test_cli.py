import io
import json
import os
import subprocess
import sys
from pathlib import Path

from kr_biz_validator import __version__
from kr_biz_validator.cli import main

REPO_ROOT = Path(__file__).resolve().parents[1]


def test_brn_valid(capsys):
    code = main(["brn", "124-81-00998"])
    captured = capsys.readouterr()
    assert code == 0
    assert "124-81-00998" in captured.out
    assert "valid" in captured.out


def test_brn_invalid_exits_one(capsys):
    code = main(["brn", "123-45-67890"])
    captured = capsys.readouterr()
    assert code == 1
    assert "invalid" in captured.out


def test_brn_json(capsys):
    code = main(["brn", "1248100998", "--json"])
    data = json.loads(capsys.readouterr().out)
    assert code == 0
    assert data["valid"] is True
    assert data["formatted"] == "124-81-00998"


def test_company_dedupe_stdin_text(monkeypatch, capsys):
    names = "(주)가나 테크\n주식회사 가나 테크\n㈜다온\n\n(주)다온\n"
    monkeypatch.setattr(sys, "stdin", io.StringIO(names))
    code = main(["company", "dedupe"])
    out = capsys.readouterr().out.splitlines()
    assert code == 0
    assert out == ["가나 테크", "다온"]


def test_company_dedupe_json(monkeypatch, capsys):
    names = "(주)가나 테크\n가나테크\n다온\n"
    monkeypatch.setattr(sys, "stdin", io.StringIO(names))
    code = main(["company", "dedupe", "--json"])
    data = json.loads(capsys.readouterr().out)
    assert code == 0
    assert data["input_count"] == 3
    assert data["unique_count"] == 2
    assert data["unique"] == ["가나 테크", "다온"]
    assert data["duplicates"] == {"가나테크": ["(주)가나 테크", "가나테크"]}


def test_company_dedupe_reads_file(tmp_path, capsys):
    path = tmp_path / "companies.txt"
    path.write_text("주식회사 가나\n(주)가나\n(주)다온\n", encoding="cp949")
    code = main(["company", "dedupe", str(path)])
    out = capsys.readouterr().out.splitlines()
    assert code == 0
    assert out == ["가나", "다온"]


def test_vat_estimate_to_base(capsys):
    code = main(["vat", "estimate-to-base", "180,000,000원"])
    out = capsys.readouterr().out.strip()
    assert code == 0
    assert out == "198,000,000 KRW"


def test_vat_base_to_estimate_json(capsys):
    code = main(["vat", "base-to-estimate", "220000000", "--json"])
    data = json.loads(capsys.readouterr().out)
    assert code == 0
    assert data == {"estimate_krw": 200_000_000}


def test_vat_split(capsys):
    code = main(["vat", "split", "198000000"])
    out = capsys.readouterr().out.splitlines()
    assert code == 0
    assert out == ["Supply amount: 180,000,000 KRW", "VAT: 18,000,000 KRW", "Total: 198,000,000 KRW"]


def test_vat_invalid_amount_returns_two(capsys):
    code = main(["vat", "estimate-to-base", "abc"])
    captured = capsys.readouterr()
    assert code == 2
    assert captured.err.strip()


def test_dday_text(capsys):
    code = main(["dday", "2026-12-29", "--from", "2026-12-21"])
    out = capsys.readouterr().out.strip()
    assert code == 0
    assert out == "D-8 (5 business days left)"


def test_dday_json(capsys):
    code = main(["dday", "2026-12-29", "--from", "2026-12-21", "--json"])
    data = json.loads(capsys.readouterr().out)
    assert code == 0
    assert data["label"] == "D-8"
    assert data["business_days_left"] == 5


def test_dday_custom_holidays(capsys):
    code = main(
        ["dday", "2026-12-25", "--from", "2026-12-24", "--holidays", "2026-12-24,2026-12-25"]
    )
    out = capsys.readouterr().out.strip()
    assert code == 0
    assert out == "D-1 (no business days left)"


def test_dday_uncovered_year_returns_two(capsys):
    code = main(["dday", "2028-01-03", "--from", "2027-12-30"])
    captured = capsys.readouterr()
    assert code == 2
    assert "holiday" in captured.err


def test_invalid_date_argument_exits_two():
    try:
        main(["dday", "2026/12/29"])
    except SystemExit as exc:
        assert exc.code == 2
    else:  # pragma: no cover
        raise AssertionError("SystemExit expected")


def test_version_flag(capsys):
    try:
        main(["--version"])
    except SystemExit as exc:
        assert exc.code == 0
    captured = capsys.readouterr()
    assert __version__ in captured.out


def test_module_entrypoint():
    env = dict(os.environ)
    env["PYTHONPATH"] = str(REPO_ROOT / "src")
    proc = subprocess.run(
        [sys.executable, "-m", "kr_biz_validator", "brn", "1248100998", "--json"],
        capture_output=True,
        text=True,
        env=env,
        check=False,
    )
    assert proc.returncode == 0
    assert json.loads(proc.stdout)["valid"] is True
