"""Command line interface for kr-biz-validator."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from pathlib import Path

from . import __version__
from .business_days import HolidayDataError, d_day, d_day_label
from .business_number import REASON_LABELS, validate_business_number
from .company import deduplicate_companies, group_companies
from .vat import (
    base_amount_from_estimate,
    estimate_from_base_amount,
    split_total,
)


def _parse_date(value: str) -> date:
    try:
        return date.fromisoformat(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(f"expected YYYY-MM-DD: {value!r}") from exc


def _read_text(path: str) -> str:
    if path == "-":
        return sys.stdin.read()
    data = Path(path).read_bytes()
    for encoding in ("utf-8-sig", "cp949"):
        try:
            return data.decode(encoding)
        except UnicodeDecodeError:
            continue
    raise UnicodeDecodeError(
        "utf-8-sig/cp949", data, 0, len(data), "지원하는 인코딩으로 읽을 수 없습니다"
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="kr-biz-check",
        description="Korean B2B data validation and normalisation (business number, company name, VAT, business days).",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    brn = sub.add_parser("brn", help="validate and format a business registration number")
    brn.add_argument("value", help="business registration number (e.g. 124-81-00998)")
    brn.add_argument("--json", action="store_true", help="output JSON")

    company = sub.add_parser("company", help="normalise and deduplicate company names")
    company_sub = company.add_subparsers(dest="company_command", required=True)
    dedupe = company_sub.add_parser("dedupe", help="deduplicate a newline-separated list of company names")
    dedupe.add_argument(
        "files",
        nargs="*",
        default=[],
        help="company-name file path (UTF-8/CP949); omit or use '-' for stdin",
    )
    dedupe.add_argument("--json", action="store_true", help="output JSON")

    vat = sub.add_parser("vat", help="VAT, estimated price and base amount conversions")
    vat_sub = vat.add_subparsers(dest="vat_command", required=True)
    for name, help_text in (
        ("estimate-to-base", "추정가격에서 기초금액(부가세 포함) 계산"),
        ("base-to-estimate", "기초금액에서 추정가격(부가세 제외) 역산"),
        ("split", "부가세 포함 금액을 공급가액과 부가세로 분리"),
    ):
        cmd = vat_sub.add_parser(name, help=help_text)
        cmd.add_argument("amount", help="amount in KRW (e.g. 180000000 or '180,000,000원')")
        cmd.add_argument("--json", action="store_true", help="output JSON")

    dday = sub.add_parser("dday", help="calendar and business days until a target date")
    dday.add_argument("target", type=_parse_date, help="target date YYYY-MM-DD")
    dday.add_argument("--from", dest="from_date", type=_parse_date, default=None, help="reference date YYYY-MM-DD (default: today)")
    dday.add_argument(
        "--holidays",
        default=None,
        help="comma-separated holidays YYYY-MM-DD,... (replaces the bundled table)",
    )
    dday.add_argument("--json", action="store_true", help="output JSON")
    return parser


def _run_brn(args: argparse.Namespace) -> int:
    result = validate_business_number(args.value)
    if args.json:
        print(json.dumps(result.to_dict(), ensure_ascii=False))
    elif result.valid:
        print(f"{result.formatted} valid")
    else:
        reason = REASON_LABELS.get(result.reason or "", result.reason or "")
        print(f"{result.formatted} invalid ({reason})")
    return 0 if result.valid else 1


def _run_company(args: argparse.Namespace) -> int:
    lines: list[str] = []
    try:
        sources = args.files or ["-"]
        for source in sources:
            lines.extend(_read_text(source).splitlines())
    except OSError as exc:
        print(f"Could not read file: {exc}", file=sys.stderr)
        return 2
    except UnicodeDecodeError as exc:
        print(f"Could not decode file: {exc}", file=sys.stderr)
        return 2

    stripped = [line.strip() for line in lines if line.strip()]
    unique = deduplicate_companies(stripped)
    if args.json:
        groups = group_companies(stripped)
        duplicates = {key: names for key, names in groups.items() if len(names) > 1}
        payload = {
            "input_count": len(stripped),
            "unique_count": len(unique),
            "unique": unique,
            "duplicates": duplicates,
        }
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        for name in unique:
            print(name)
    return 0


def _run_vat(args: argparse.Namespace) -> int:
    try:
        if args.vat_command == "estimate-to-base":
            value = base_amount_from_estimate(args.amount)
            label = "base_amount_krw"
        elif args.vat_command == "base-to-estimate":
            value = estimate_from_base_amount(args.amount)
            label = "estimate_krw"
        else:
            breakdown = split_total(args.amount)
            if args.json:
                print(json.dumps(breakdown.to_dict(), ensure_ascii=False))
            else:
                print(f"Supply amount: {breakdown.supply_krw:,} KRW")
                print(f"VAT: {breakdown.vat_krw:,} KRW")
                print(f"Total: {breakdown.total_krw:,} KRW")
            return 0
    except (ValueError, TypeError) as exc:
        print(f"Could not convert amount: {exc}", file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps({label: value}, ensure_ascii=False))
    else:
        print(f"{value:,} KRW")
    return 0


def _run_dday(args: argparse.Namespace) -> int:
    holidays = None
    if args.holidays is not None:
        holidays = []
        for token in args.holidays.split(","):
            token = token.strip()
            if not token:
                continue
            try:
                holidays.append(date.fromisoformat(token))
            except ValueError:
                print(f"Not a valid holiday date: {token!r}", file=sys.stderr)
                return 2
    try:
        today = args.from_date or date.today()
        result = d_day(args.target, today=today, holidays=holidays)
    except HolidayDataError as exc:
        print(str(exc), file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps(result, ensure_ascii=False))
        return 0

    label = d_day_label(args.target, today)
    remaining = int(result["business_days_left"])
    if remaining > 0:
        suffix = f"{remaining} business days left"
    elif remaining < 0:
        suffix = f"{abs(remaining)} business days overdue"
    else:
        suffix = "no business days left"
    print(f"{label} ({suffix})")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command == "brn":
        return _run_brn(args)
    if args.command == "company":
        return _run_company(args)
    if args.command == "vat":
        return _run_vat(args)
    if args.command == "dday":
        return _run_dday(args)
    parser.print_help()
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
