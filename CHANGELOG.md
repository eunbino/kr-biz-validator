# Changelog

## 0.1.0 — 2026-12-21

First release.

- Business registration numbers: checksum validation, formatting, reason codes (`brn`)
- Company names: NFKC normalisation, `company_key()`, `deduplicate_companies()`, `group_companies()` (`company dedupe`)
- VAT: `vat_amount`, `total_with_vat`, `base_amount_from_estimate`, `estimate_from_base_amount`, `split_total` (`vat ...`)
- Business days: `is_business_day`, `add_business_days`, `business_days_between`, `d_day` with built-in 2026–2027 public holidays (`dday`)
- `kr-biz-check` CLI (`python -m kr_biz_validator` also works), library API, pytest suite, and `benchmarks/run_benchmark.py`
