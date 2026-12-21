# 0004 — Company dedupe compares a normalised exact key, not fuzzy similarity

- Status: live
- Date: 2026-12-21

## Context

Vendor lists repeat the same company in different clothing: `(주)가나 테크`,
`주식회사 가나 테크`, `㈜가나테크`, `가나, 테크`. Two genuinely different
companies can also differ by one word (`가나테크` vs `가나테크놀로지`).

## Decision

`normalize_company_name()` strips corporate-form tokens and tidies spaces for
display. `company_key()` is the comparison key: NFKC, lowercase, remove all
whitespace and punctuation. Equal keys mean the same company. No fuzzy
matching, no edit distance. First spelling seen wins in
`deduplicate_companies()`; `group_companies()` keeps every original spelling.

## Rejected

- **`difflib`/Levenshtein similarity threshold.** One threshold cannot separate
  spelling variants from distinct short company names; a false merge in a
  vendor master is expensive to undo.
- **Case/space-sensitive exact match.** Misses the most common variants, as the
  benchmark shows (3,000 names → 1,000 companies).

## Consequences

- Zero false merges by construction; misses only variants that change actual
  letters (English `Co., Ltd.` forms are out of scope).
- The key is a plain string, so it can be a dict key, a SQL index or a
  dedupe column in a spreadsheet.
