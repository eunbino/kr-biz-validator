# kr-biz-validator

[English](README.en.md)

한국 B2B 거래처·입찰 데이터를 다룰 때 매번 다시 짜게 되는 네 가지를 모은 작은 파이썬 패키지입니다.

1. 사업자등록번호 10자리 검사 숫자 검증과 `XXX-XX-XXXXX` 형식 정리
2. 회사명 정규화(`(주)`, `주식회사`, `㈜`, 공백, 기호 제거)와 중복 제거
3. 추정가격 ↔ 기초금액(부가가치세 10%) 변환과 금액 분리
4. 주말·공휴일을 뺀 영업일 D-day 계산

런타임 의존성은 없으며 표준 라이브러리만 사용합니다. 외부 API를 호출하지 않습니다.

```bash
pip install .
kr-biz-check brn 124-81-00998                      # 124-81-00998 유효
kr-biz-check dday 2026-12-29 --from 2026-12-21      # D-8 (영업일 기준 5일 남음)
```

## API

### 사업자등록번호 (`business_number`)

```python
from kr_biz_validator import validate_business_number, is_valid_business_number

result = validate_business_number("124-81-00998")
result.valid          # True
result.formatted      # "124-81-00998"
result.reason         # None  ("length", "all_zeros", "checksum" 중 실패 사유)

is_valid_business_number("123-45-67890")  # False
```

검사 숫자 규칙: 앞 9자리에 가중치 `1,3,7,1,3,7,1,3,5`를 곱해 더하고, 9번째 자리 × 5를 10으로 나눈 몫을 더한 뒤, `(10 - 합계 % 10) % 10`을 10번째 자리와 비교합니다. 하이픈·공백·한글 라벨이 섞여 있어도 숫자만 뽑아 검사합니다.

### 회사명 (`company`)

```python
from kr_biz_validator import normalize_company_name, company_key, deduplicate_companies

normalize_company_name("(주)가나 테크")   # "가나 테크"
company_key("㈜가나 테크")                # "가나테크"
company_key("주식회사 가나테크")          # "가나테크"
deduplicate_companies(["(주)가나 테크", "주식회사 가나테크", "㈜다온"])
# ["가나 테크", "다온"]
```

- 표시용 정규화는 NFKC 정규화 후 `(주)`, `(유)`, `(합)`, `(재)`, `(사)`, `㈜`, `주식회사`, `유한회사`, `유한책임회사`, `합자회사`, `합명회사`, `재단법인`, `사단법인`, `협동조합` 표기를 제거하고 공백을 정리합니다.
- 중복 판정 키(`company_key`)는 소문자 변환 뒤 공백과 문장부호를 모두 제거한 값입니다. `가나 테크`, `가나테크`, `가나, 테크`, `가나/테크`는 같은 키(`가나테크`)가 됩니다.
- `deduplicate_companies`는 입력 순서를 유지하고 처음 나온 표기를 채택합니다. 빈 이름과 표기만 있는 이름(`(주)`)은 버립니다.

### 부가가치세·추정가격·기초금액 (`vat`)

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

- 반올림은 모두 원 단위 `ROUND_HALF_UP`(0.5원은 올림)입니다.
- 입력은 `int`, `Decimal`, `"180,000,000원"` 같은 문자열을 받습니다. `float`와 `bool`은 부동소수점 오차를 막기 위해 거부합니다.
- 음수, 원 단위 미만, 숫자가 아닌 문자열은 `ValueError`, 허용하지 않는 타입은 `TypeError`입니다.
- 기초금액은 `추정가격 × 1.1`, 추정가격 역산은 `기초금액 ÷ 1.1`입니다. 왕복 변환하면 반올림 경계값에서 1원 이내로 돌아옵니다.

### 영업일 (`business_days`)

```python
from datetime import date
from kr_biz_validator import add_business_days, business_days_left, d_day

add_business_days(date(2026, 12, 21), 5)   # date(2026, 12, 29)
business_days_left(date(2026, 12, 29), date(2026, 12, 21))  # 5
d_day(date(2026, 12, 29), today=date(2026, 12, 21))
# {"today": "2026-12-21", "target": "2026-12-29", "days": 8, "label": "D-8",
#  "business_days_left": 5, "target_is_business_day": True}
```

- `is_business_day(day)` / `next_business_day(day)`: 평일(월–금)이고 공휴일이 아니면 영업일.
- `add_business_days(start, days)`: Excel `WORKDAY`와 같은 방식입니다. 시작일은 세지 않으며, `days=0`이면 주말이어도 `start`를 그대로 돌려줍니다. 음수는 과거 방향으로 셉니다.
- `business_days_between(start, end)`: Excel `NETWORKDAYS`와 같이 양 끝 날을 포함합니다. `start > end`면 음수입니다.
- `business_days_left(target, today)`: `today` 다음 날부터 `target`까지(양 끝 포함)의 영업일 수. 과거면 음수, 당일이면 0입니다.
- `d_day_label(target, today)`: `D-8`, `D-day`, `D+2`.
- `d_day(target, today=None, holidays=None)`: 위 값과 달력 일수(`days`)를 함께 돌려줍니다. `today`를 생략하면 오늘 날짜를 씁니다.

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

종료 코드: `0` 정상, `1` 검증 실패(무효 사업자등록번호), `2` 인자·파일·금액·공휴일 오류. `kr-biz-validator`는 예전 스크립트 이름으로 계속 동작합니다.

출력 예시:

```text
$ kr-biz-check brn 124-81-00998
124-81-00998 유효

$ kr-biz-check brn 123-45-67890
123-45-67890 무효 (검사 숫자가 맞지 않습니다)

$ printf '(주)가나 테크\n주식회사 가나 테크\n㈜다온\n' | kr-biz-check company dedupe
가나 테크
다온

$ kr-biz-check vat estimate-to-base 180000000
198,000,000원

$ kr-biz-check vat split 198000000
공급가액: 180,000,000원
부가가치세: 18,000,000원
합계: 198,000,000원

$ kr-biz-check dday 2026-12-29 --from 2026-12-21
D-8 (영업일 기준 5일 남음)
```

## 내장 공휴일 데이터

`holidays.py`에 2026년(22일)과 2027년(24일) 관공서 공휴일을 넣어 두었습니다. 기준은 「관공서의 공휴일에 관한 규정」과 2026·2027년 월력요항이며, 다음을 포함합니다.

- 2026년부터 공휴일이 된 노동절(5월 1일)과 제헌절(7월 17일) 및 각 대체공휴일
- 설날·추석 연휴, 부처님오신날, 어린이날, 삼일절, 광복절, 개천절, 한글날, 기독탄신일, 신정, 현충일
- 2026년 6월 3일 제9회 전국동시지방선거일
- 2027년 설날 연휴 대체공휴일(2월 9일) 등 주말·일요일과 겹쳐 생긴 대체공휴일

내장 데이터에 없는 연도(2028년 이후)를 계산하면 `HolidayDataError`를 냅니다. 정부가 따로 정한 임시공휴일, 회사 휴무일은 들어 있지 않으므로 `holidays` 인자에 날짜 목록을 넘겨 대체하거나 추가하세요.

```python
is_business_day(date(2026, 12, 25), holidays=[])          # True (내장 공휴일 무시)
is_business_day(date(2028, 1, 3), holidays=[])            # True (범위 밖 연도 허용)
```

`holidays`를 넘기면 내장 목록 전체를 대신합니다. 일부만 추가하려면 내장 날짜를 합쳐서 넘기세요.

## Benchmark

`benchmarks/run_benchmark.py`는 체크섬 규칙으로 10,000개 사업자등록번호(유효 5,000 / 무효 5,000)를 시드 고정으로 만들어 검증 정확도와 처리량을 측정하고, 회사명 1,000곳 × 3표기(3,000줄)의 중복 제거 결과를 비교합니다.

| predictor | accuracy | precision | recall | false accepts | throughput (ops/s) |
| --- | ---: | ---: | ---: | ---: | ---: |
| kr-biz-validator | 1.000 | 1.000 | 1.000 | 0/5,000 | 247,198 |
| format-only baseline | 0.650 | 0.588 | 1.000 | 3,500/5,000 | 1,725,228 |

| method | unique names returned |
| --- | ---: |
| exact string set | 3,000 |
| `deduplicate_companies` | 1,000 |

Python 3.12.16, Linux x86_64, 5회 반복의 중앙값. 재현: `python benchmarks/run_benchmark.py`. 전체 조건은 [`benchmarks/RESULTS.md`](benchmarks/RESULTS.md).

## 설계 메모

- 사업자등록번호는 문자열로 다룹니다. 앞자리 0이 사라지지 않게 하기 위함입니다.
- 회사명 비교는 문자열 완전 일치가 아니라 `company_key` 기준입니다. 표기 차이(`(주)` 유무, 띄어쓰기, 문장부호)는 같은 회사로 묶지만, 유사 이름(`가나테크` vs `가나테크놀로지`)은 합치지 않습니다.
- 금액 함수는 `float`를 받지 않습니다. 원 단위 정수 연산만 허용해 부동소수점 오차를 없앴습니다.
- 공휴일 데이터는 코드에 고정해 두었습니다. 계산 시점에 인터넷이나 공공 API에 의존하지 않아 오프라인에서도 같은 결과가 나옵니다. 대신 연도가 바뀌면 데이터를 갱신해야 합니다.
- 더 긴 이유와 버린 대안은 [`docs/decisions/`](docs/decisions/)에 기록해 두었습니다.

## 범위 밖

- 사업자등록번호 검사는 형식(10자리·검사 숫자)만 봅니다. 국세청에 실제 등록된 번호인지, 휴업·폐업 상태인지는 확인하지 않습니다.
- 회사명 정규화는 한국어 법인 표기와 공백·기호만 다룹니다. 영문 `Co., Ltd.` 같은 표기, 유사 상호 판별, 한글-영문 혼용 상호의 음차 비교는 하지 않습니다.
- 내장 공휴일은 2026–2027년만 포함합니다. 임시공휴일과 회사 자체 휴무일은 포함하지 않습니다.
- 영업일 계산의 기본값은 월요일–금요일입니다. 토요일을 영업일로 쓰는 업종(예: 일부 물류)은 별도 구현이 필요합니다.
- 세법상 부가세 계산은 과세 사업자 일반 원칙(10%, 원 단위 반올림)만 다룹니다. 면세·영세율·간이과세는 다루지 않습니다.

## 개발

```bash
pip install -e ".[dev]"
python -m pytest
```

사업자등록번호, 회사명, 부가세, 영업일·공휴일, CLI 입출력과 종료 코드를 단위 테스트로 확인합니다. GitHub Actions(`.github/workflows/ci.yml`)에서 Python 3.10–3.13으로 테스트와 벤치마크를 실행합니다.

MIT License · [이슈](https://github.com/eunbino/kr-biz-validator/issues) · 문의 bidscope.kr@gmail.com
