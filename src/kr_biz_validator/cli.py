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
        raise argparse.ArgumentTypeError(f"YYYY-MM-DD 형식이 아닙니다: {value!r}") from exc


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
        prog="kr-biz-validator",
        description="한국 B2B 데이터 검증·정규화 도구 (사업자등록번호, 회사명, 부가세, 영업일).",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    brn = sub.add_parser("brn", help="사업자등록번호 검증 및 형식 정리")
    brn.add_argument("value", help="사업자등록번호 (예: 124-81-00998)")
    brn.add_argument("--json", action="store_true", help="JSON으로 출력")

    company = sub.add_parser("company", help="회사명 정규화 및 중복 제거")
    company_sub = company.add_subparsers(dest="company_command", required=True)
    dedupe = company_sub.add_parser("dedupe", help="줄 단위 회사명 목록에서 중복 제거")
    dedupe.add_argument(
        "files",
        nargs="*",
        default=[],
        help="회사명 파일 경로(UTF-8/CP949). 생략하거나 '-'이면 표준입력",
    )
    dedupe.add_argument("--json", action="store_true", help="JSON으로 출력")

    vat = sub.add_parser("vat", help="부가가치세·추정가격·기초금액 변환")
    vat_sub = vat.add_subparsers(dest="vat_command", required=True)
    for name, help_text in (
        ("estimate-to-base", "추정가격에서 기초금액(부가세 포함) 계산"),
        ("base-to-estimate", "기초금액에서 추정가격(부가세 제외) 역산"),
        ("split", "부가세 포함 금액을 공급가액과 부가세로 분리"),
    ):
        cmd = vat_sub.add_parser(name, help=help_text)
        cmd.add_argument("amount", help="원 단위 금액 (예: 180000000 또는 '180,000,000원')")
        cmd.add_argument("--json", action="store_true", help="JSON으로 출력")

    dday = sub.add_parser("dday", help="목표일까지 남은 달력·영업일 계산")
    dday.add_argument("target", type=_parse_date, help="목표일 YYYY-MM-DD")
    dday.add_argument("--from", dest="from_date", type=_parse_date, default=None, help="기준일 YYYY-MM-DD (기본: 오늘)")
    dday.add_argument(
        "--holidays",
        default=None,
        help="쉼표로 구분한 추가 공휴일 YYYY-MM-DD,... (지정 시 내장 공휴일 대신 사용)",
    )
    dday.add_argument("--json", action="store_true", help="JSON으로 출력")
    return parser


def _run_brn(args: argparse.Namespace) -> int:
    result = validate_business_number(args.value)
    if args.json:
        print(json.dumps(result.to_dict(), ensure_ascii=False))
    elif result.valid:
        print(f"{result.formatted} 유효")
    else:
        reason = REASON_LABELS.get(result.reason or "", result.reason or "")
        print(f"{result.formatted} 무효 ({reason})")
    return 0 if result.valid else 1


def _run_company(args: argparse.Namespace) -> int:
    lines: list[str] = []
    try:
        sources = args.files or ["-"]
        for source in sources:
            lines.extend(_read_text(source).splitlines())
    except OSError as exc:
        print(f"파일을 읽지 못했습니다: {exc}", file=sys.stderr)
        return 2
    except UnicodeDecodeError as exc:
        print(f"인코딩을 해석하지 못했습니다: {exc}", file=sys.stderr)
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
                print(f"공급가액: {breakdown.supply_krw:,}원")
                print(f"부가가치세: {breakdown.vat_krw:,}원")
                print(f"합계: {breakdown.total_krw:,}원")
            return 0
    except (ValueError, TypeError) as exc:
        print(f"금액을 변환하지 못했습니다: {exc}", file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps({label: value}, ensure_ascii=False))
    else:
        print(f"{value:,}원")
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
                print(f"공휴일 날짜 형식이 아닙니다: {token!r}", file=sys.stderr)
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
        suffix = f"영업일 기준 {remaining}일 남음"
    elif remaining < 0:
        suffix = f"영업일 기준 {abs(remaining)}일 지남"
    else:
        suffix = "영업일 기준 남은 일 없음"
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
