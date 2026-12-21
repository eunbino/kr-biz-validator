"""Accuracy and throughput benchmark for kr-biz-validator.

Builds a deterministic dataset of 10,000 corporate registration numbers
(5,000 valid, 5,000 invalid) from the public checksum rule, then scores
``is_valid_business_number`` and a format-only regex baseline against those
labels. Also measures company-name deduplication on 3,000 names that cover
1,000 companies.

The checksum formula here is re-implemented locally, independently of the
package, so the labels do not come from the code under test.

Usage:

    python benchmarks/run_benchmark.py [--repeats 5] [--json]
"""

from __future__ import annotations

import argparse
import json
import platform
import random
import re
import statistics
import sys
import time
from pathlib import Path

BENCH_DIR = Path(__file__).resolve().parent
REPO_ROOT = BENCH_DIR.parent
SRC_DIR = REPO_ROOT / "src"

if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from kr_biz_validator import (  # noqa: E402
    __version__,
    deduplicate_companies,
    is_valid_business_number,
)

SEED = 20261221
WEIGHTS = (1, 3, 7, 1, 3, 7, 1, 3, 5)


def expected_check_digit(first_nine: str) -> int:
    total = sum(int(digit) * weight for digit, weight in zip(first_nine, WEIGHTS))
    total += (int(first_nine[8]) * 5) // 10
    return (10 - total % 10) % 10


def make_valid_rng(rng: random.Random) -> str:
    while True:
        first_nine = str(rng.randint(100_000_000, 999_999_999))
        digit = expected_check_digit(first_nine)
        if first_nine + str(digit) != "0000000000":
            return first_nine + str(digit)


def make_dataset(size: int = 10_000) -> list[tuple[str, bool, str]]:
    """Return (value, is_valid, group) tuples, deterministically shuffled."""
    rng = random.Random(SEED)
    rows: list[tuple[str, bool, str]] = []

    valid = [make_valid_rng(rng) for _ in range(size // 2)]
    for i, digits in enumerate(valid):
        if i % 2 == 0:
            value = f"{digits[:3]}-{digits[3:5]}-{digits[5:]}"
        else:
            value = digits
        rows.append((value, True, "valid"))

    # checksum mismatch: right shape, wrong last digit (2,000)
    for _ in range(size // 5):
        digits = make_valid_rng(rng)
        wrong = (int(digits[9]) + 1) % 10
        rows.append((digits[:9] + str(wrong), False, "checksum"))

    # wrong length (1,500)
    for _ in range(size * 3 // 20):
        length = rng.choice((8, 9, 11))
        if length == 9:
            value = str(rng.randint(10**8, 10**9 - 1))
        elif length == 8:
            value = str(rng.randint(10**7, 10**8 - 1))
        else:
            value = str(rng.randint(10**10, 10**11 - 1))
        rows.append((value, False, "length"))

    # all zeros (500)
    for _ in range(size // 20):
        rows.append(("000-00-00000", False, "all_zeros"))

    # single-digit typo in the first nine digits, last digit untouched
    typo_target = size - len(rows)
    for _ in range(typo_target):
        while True:
            digits = make_valid_rng(rng)
            position = rng.randrange(9)
            replacement = str((int(digits[position]) + rng.randint(1, 9)) % 10)
            mutated = digits[:position] + replacement + digits[position + 1 :]
            if expected_check_digit(mutated[:9]) != int(mutated[9]):
                rows.append((mutated, False, "typo"))
                break
            # 1-in-10 mutations stay valid; redraw the digit instead of counting it

    rng.shuffle(rows)
    return rows


def format_only_baseline(value: str) -> bool:
    digits = re.sub(r"\D", "", value)
    return len(digits) == 10


def score(rows: list[tuple[str, bool, str]], predictor) -> dict:
    tp = tn = fp = fn = 0
    for value, valid, _group in rows:
        predicted = predictor(value)
        if valid and predicted:
            tp += 1
        elif valid and not predicted:
            fn += 1
        elif not valid and predicted:
            fp += 1
        else:
            tn += 1
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    accuracy = (tp + tn) / len(rows)
    false_accept = fp / (fp + tn) if fp + tn else 0.0
    return {
        "tp": tp,
        "tn": tn,
        "fp": fp,
        "fn": fn,
        "precision": precision,
        "recall": recall,
        "accuracy": accuracy,
        "false_accept_rate": false_accept,
    }


def throughput(rows: list[tuple[str, bool, str]], predictor, repeats: int) -> float:
    values = [value for value, _, _ in rows]
    samples = []
    for _ in range(repeats):
        start = time.perf_counter()
        for value in values:
            predictor(value)
        samples.append(time.perf_counter() - start)
    seconds = statistics.median(samples)
    return len(values) / seconds


COMPANY_HEAD = ("가나", "다온", "한빛", "누리", "새봄", "하람", "미르", "온새미", "청솔", "해든")
COMPANY_TAIL = ("테크", "식품", "물류", "시스템", "산업", "유통", "정밀", "솔루션", "무역", "건설")
COMPANY_SUFFIX = ("", "원", "플러스", "코리아", "그룹", "테크놀로지", "월드", "파트너스", "홀딩스", "랩")
COMPANY_FORMATS = (
    "(주){}",
    "주식회사 {}",
    "㈜{}",
)


def make_company_names(companies: int = 1000, variants: int = 3) -> tuple[list[str], int]:
    rng = random.Random(SEED + 1)
    bases: list[str] = []
    for head in COMPANY_HEAD:
        for tail in COMPANY_TAIL:
            for suffix in COMPANY_SUFFIX:
                bases.append(f"{head}{tail}{suffix}")
    bases = bases[:companies]
    names: list[str] = []
    for base in bases:
        for template in rng.sample(COMPANY_FORMATS, variants):
            names.append(template.format(base))
    rng.shuffle(names)
    return names, len(bases)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--repeats", type=int, default=5)
    parser.add_argument("--json", action="store_true", help="JSON으로 출력")
    args = parser.parse_args(argv)

    rows = make_dataset()
    results = {}
    for label, predictor in (
        ("kr-biz-validator", is_valid_business_number),
        ("format-only baseline", format_only_baseline),
    ):
        results[label] = {
            **score(rows, predictor),
            "ops_per_sec": throughput(rows, predictor, args.repeats),
        }

    names, company_count = make_company_names()
    inputs = set(names)
    naive_unique = len(inputs)
    deduped = deduplicate_companies(names)

    payload = {
        "env": {
            "package_version": __version__,
            "python": platform.python_version(),
            "platform": f"{platform.system()} {platform.release()} ({platform.machine()})",
            "rows": len(rows),
            "repeats": args.repeats,
            "seed": SEED,
        },
        "brn": results,
        "company_dedupe": {
            "names": len(names),
            "companies": company_count,
            "naive_unique": naive_unique,
            "kr_biz_validator_unique": len(deduped),
        },
    }

    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0

    print(f"Rows: {len(rows):,} (5,000 valid / 5,000 invalid), seed {SEED}, {args.repeats} repeats")
    print()
    print("| predictor | accuracy | precision | recall | false accepts | throughput (ops/s) |")
    print("| --- | ---: | ---: | ---: | ---: | ---: |")
    for label, r in results.items():
        print(
            f"| {label} | {r['accuracy']:.3f} | {r['precision']:.3f} | {r['recall']:.3f} "
            f"| {r['fp']:,}/{r['fp'] + r['tn']:,} | {r['ops_per_sec']:,.0f} |"
        )
    print()
    print("Company-name dedupe (1,000 companies x 3 formats, shuffled):")
    print()
    print("| method | unique names returned |")
    print("| --- | ---: |")
    print(f"| exact string set | {naive_unique:,} |")
    print(f"| kr-biz-validator deduplicate_companies | {len(deduped):,} |")
    print()
    print(f"- kr-biz-validator {payload['env']['package_version']}")
    print(f"- Python {payload['env']['python']}, {payload['env']['platform']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
