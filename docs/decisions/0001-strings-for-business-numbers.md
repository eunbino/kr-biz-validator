# 0001 — Business registration numbers are strings, never integers

- Status: live
- Date: 2026-12-21

## Context

A corporate registration number is a 10-digit identifier, usually written
`124-81-00998`. Leading zeros exist (for example `0036`-style prefixes), and
the value is never used in arithmetic. Spreadsheets and CSV exports often
turn it into an integer, dropping the hyphen and any leading zero.

## Decision

`validate_business_number()` and its siblings take a string, keep only its
digits, and return `digits`, `formatted`, `valid`, `reason` and the expected
and actual check digits. Non-string input raises `TypeError`.

## Rejected

- **Accepting `int` for convenience.** An integer that lost its leading zero
  cannot be validated truthfully; failing loudly is better than accepting a
  corrupted identifier.
- **Returning just a boolean.** Callers want the reason (`length`,
  `all_zeros`, `checksum`) and the formatted value for display.

## Consequences

- The CLI and library both document the string contract.
- The checksum test vectors use hyphenated, bare and space-separated inputs,
  because digit extraction is part of the contract.
