# kr-biz-validator

[Korean](README.ko.md)

A small Python package for the four chores you rewrite for every Korean B2B
vendor list or bid spreadsheet:

1. Korean Business Registration Number (사업자등록번호): 10-digit checksum validation and `XXX-XX-XXXXX` formatting
2. Company names: normalisation (`(주)`, `주식회사`, `㈜`, spaces, punctuation) and deduplication
3. VAT: estimated price ↔ base amount (10% VAT) conversion and splitting a VAT-inclusive total
4. Business-day D-day maths that skips weekends and Korean public holidays

Zero runtime dependencies — standard library only. No external API calls.

```bash
pip install .
kr-biz-check brn 124-81-00998                      # 124-81-00998 유효
kr-biz-check dday 2026-12-29 --from 2026-12-21      # D-8 (영업일 기준 5일 남음)
```

(CLI text output is Korean.)

## API

### Business registration number (`business_number`)

```python
from kr_biz_validator import validate_business_number, is_valid_business_number

result = validate_business_number("124-81-00998")
result.valid          # True
result.formatted      # "124-81-00998"
result.reason         # None  ("length", "all_zeros", "checksum" on failure)

is_valid_business_number("123-45-67890")  # False
```

Checksum rule: multiply the first nine digits by weights
`1,3,7,1,3,7,1,3,5`, add the quotient of (9th digit × 5) ÷ 10, and compare
`(10 - total % 10) % 10` with the 10th digit. Digits are extracted first, so
hyphens, spaces and Korean labels around the number are fine.

### Company names (`company`)

```python
from kr_biz_validator import normalize_company_name, company_key, deduplicate_companies

normalize_company_name("(주)가나 테크")   # "가나 테크"
company_key("㈜가나 테크")                # "가나테크"
company_key("주식회사 가나테크")          # "가나테크"
deduplicate_companies(["(주)가나 테크", "주식회사 가나테크", "㈜다온"])
# ["가나 테크", "다온"]
```

- Display normalisation: NFKC, then strip `(주)`, `(유)`, `(합)`, `(재)`,
  `(사)`, `㈜`, `주식회사`, `유한회사`, `유한책임회사`, `합자회사`,
  `합명회사`, `재단법인`, `사단법인`, `협동조합` and tidy spaces.
- The comparison key (`company_key`) is lowercased with all whitespace and
  punctuation removed: `가나 테크`, `가나테크`, `가나, 테크`, `가나/테크` all
  become one key (`가나테크`).
- `deduplicate_companies` keeps input order and the first spelling seen; empty
  names and form-only strings such as `(주)` are dropped.

### VAT, estimated price and base amount (`vat`)

```python
from kr_biz_validator import vat_amount, total_with_vat, base_amount_from_estimate
from kr_biz_validator import estimate_from_base_amount, split_total

vat_amount(5_000_000)                     # 500_000
total_with_vat(100_000_000)               # 110_000_000
base_amount_from_estimate(180_000_000)    # 198_000_000
estimate_from_base_amount(220_000_000)    # 200_000_000
split_total(198_000_000)
# VatBreakdown(supply_krw=180000000, vat_krw=18000000, total_krw=198000000)
```

- All rounding is `ROUND_HALF_UP` to the won.
- Inputs may be `int`, `Decimal`, or strings like `"180,000,000원"`. `float`
  and `bool` are rejected to keep floating-point error out.
- Negative values, sub-won amounts and non-numeric strings raise `ValueError`;
  unsupported types raise `TypeError`.
- Base amount is `estimated × 1.1`; the inverse is `base ÷ 1.1`. A round trip
  returns within 1 KRW at rounding boundaries.

### Business days (`business_days`)

```python
from datetime import date
from kr_biz_validator import add_business_days, business_days_left, d_day

add_business_days(date(2026, 12, 21), 5)   # date(2026, 12, 29)
business_days_left(date(2026, 12, 29), date(2026, 12, 21))  # 5
d_day(date(2026, 12, 29), today=date(2026, 12, 21))
# {"today": "2026-12-21", "target": "2026-12-29", "days": 8, "label": "D-8",
#  "business_days_left": 5, "target_is_business_day": True}
```

- `is_business_day(day)` / `next_business_day(day)`: weekday (Mon–Fri) and not a public holiday.
- `add_business_days(start, days)`: Excel `WORKDAY` style. Start day is not
  counted; `days=0` returns `start` even on a weekend; negative counts backwards.
- `business_days_between(start, end)`: Excel `NETWORKDAYS` style, both ends
  included; negative when `start > end`.
- `business_days_left(target, today)`: business days from the day after `today`
  to `target` inclusive; negative for the past, 0 on the day itself.
- `d_day_label(target, today)`: `D-8`, `D-day`, `D+2`.
- `d_day(target, today=None, holidays=None)`: all of the above plus calendar
  days. `today` defaults to the current date.

## CLI

```bash
kr-biz-check brn 124-81-00998
kr-biz-check brn 1248100998 --json

printf '(주)가나 테크\n주식회사 가나 테크\n㈜다온\n' | kr-biz-check company dedupe
kr-biz-check company dedupe vendors.txt --json

kr-biz-check vat estimate-to-base 180000000
kr-biz-check vat base-to-estimate 220,000,000원
kr-biz-check vat split 198000000 --json

kr-biz-check dday 2026-12-29 --from 2026-12-21
kr-biz-check dday 2027-01-08 --from 2026-12-21 --json
```

Exit codes: `0` ok, `1` invalid business number, `2` argument / file / amount /
holiday-data error. `kr-biz-validator` remains as an alias for the old script
name. Sample output is in the [Korean README](README.ko.md#cli).

## Built-in public holidays

`holidays.py` carries Korean public holidays for 2026 (22 days) and 2027 (24
days), based on the Official Public Holidays regulation and the 2026–2027
calendars: substitute holidays, the 2026 local elections (June 3), Labour Day
and Constitution Day (now holidays from 2026), and so on.

A year outside the table (2028+) raises `HolidayDataError` unless you pass
your own `holidays` list. Temporary government holidays and company shutdown
days are never included.

```python
is_business_day(date(2026, 12, 25), holidays=[])   # True (ignore built-in table)
is_business_day(date(2028, 1, 3), holidays=[])     # True (out-of-range year allowed)
```

Passing `holidays` replaces the whole built-in list; to add a day, merge the
built-in dates and pass the combined list.

## Benchmark

`benchmarks/run_benchmark.py` generates 10,000 deterministic corporate numbers
(5,000 valid / 5,000 invalid) from the checksum rule — re-implemented inside
the script, not taken from the package — and measures accuracy and throughput.
It also dedupes 1,000 companies × 3 written forms (3,000 strings).

| predictor | accuracy | precision | recall | false accepts | throughput (ops/s) |
| --- | ---: | ---: | ---: | ---: | ---: |
| kr-biz-validator | 1.000 | 1.000 | 1.000 | 0/5,000 | 247,198 |
| format-only baseline | 0.650 | 0.588 | 1.000 | 3,500/5,000 | 1,725,228 |

| method | unique names returned |
| --- | ---: |
| exact string set | 3,000 |
| `deduplicate_companies` | 1,000 |

Python 3.12.16, Linux x86_64, median of 5 repeats. Reproduce with
`python benchmarks/run_benchmark.py`; conditions are in
[`benchmarks/RESULTS.md`](benchmarks/RESULTS.md).

## Design notes

- Business numbers are strings so a leading zero never disappears.
- Company comparison uses `company_key`, not exact string equality: spelling
  variants merge, similar names (`가나테크` vs `가나테크놀로지`) do not.
- Money functions refuse `float`; integer-won arithmetic only.
- Holiday data is fixed in the code so results are identical offline; the
  table needs a yearly update.
- Longer rationale and rejected alternatives: [`docs/decisions/`](docs/decisions/).

## Out of scope

- Business-number validation checks shape only (10 digits + checksum). It does
  not confirm registration, suspension or closure with the NTS.
- Company normalisation covers Korean corporate forms, spaces and punctuation.
  English `Co., Ltd.`, fuzzy matching and cross-script transliteration are not
  handled.
- Built-in holidays cover 2026–2027 only; temporary holidays and company days
  off are not included.
- Weeks are Monday–Friday by default. Industries that work Saturday need their
  own logic.
- VAT follows the general taxable rule (10%, rounded to the won). Zero-rated,
  exempt and simplified-taxpayer rules are not covered.

## Development

```bash
pip install -e ".[dev]"
python -m pytest
```

Unit tests cover business numbers, company names, VAT, business days/holidays
and the CLI. GitHub Actions (`.github/workflows/ci.yml`) runs tests and the
benchmark on Python 3.10–3.13.

MIT License · [Issues](https://github.com/eunbino/kr-biz-validator/issues) · Contact: bidscope.kr@gmail.com
