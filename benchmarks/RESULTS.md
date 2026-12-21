# Benchmark — 2026-12-21

Reproduce with `python benchmarks/run_benchmark.py`. The dataset is generated
deterministically (seed `20261221`) from the public corporate-number checksum
rule, re-implemented inside the benchmark script so the labels do not come from
the package under test.

10,000 corporate numbers: 5,000 valid, 5,000 invalid (2,000 checksum
mismatches, 1,500 wrong length, 500 all-zero, 1,000 single-digit typos). Five
timing repeats, median.

| predictor | accuracy | precision | recall | false accepts | throughput (ops/s) |
| --- | ---: | ---: | ---: | ---: | ---: |
| kr-biz-validator | 1.000 | 1.000 | 1.000 | 0/5,000 | 247,198 |
| format-only baseline | 0.650 | 0.588 | 1.000 | 3,500/5,000 | 1,725,228 |

Company-name dedupe: 1,000 companies × 3 written forms (`(주)X`, `주식회사 X`,
`㈜X`), shuffled.

| method | unique names returned |
| --- | ---: |
| exact string set | 3,000 |
| kr-biz-validator `deduplicate_companies` | 1,000 |

- kr-biz-validator 0.1.0
- Python 3.12.16, Linux 6.12.123-guest-1.2 (x86_64)

The checksum check runs at roughly 247k numbers/s in pure Python, about 7x
slower than a bare `len(digits) == 10` check and the only one of the two that
rejects the 3,500 invalid numbers that still have ten digits. Both numbers are
in-process timings; CLI start-up cost is not included.
