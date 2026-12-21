# 0003 — 2026–2027 public holidays are embedded; other years fail loudly

- Status: live
- Date: 2026-12-21

## Context

Business-day maths (D-day, `WORKDAY`/`NETWORKDAYS`-style helpers) has to
skip weekends and Korean public holidays. Public-holiday data is a small
fixed table per year, but it changes yearly (substitute holidays, temporary
holidays) and lives behind public APIs or a separate package.

## Decision

Ship a fixed table in `holidays.py` for 2026 (22 days) and 2027 (24 days).
No network at call time. Asking for a year outside the table raises
`HolidayDataError` unless the caller passes their own `holidays` list.

## Rejected

- **Fetching holidays from an API.** Makes offline runs, tests and cron jobs
  depend on network and credentials.
- **Assuming "no data means no holidays".** Silent wrong business days are
  worse than an exception; the error names the missing year.
- **Adding a dependency for `holidays`.** The package promises zero runtime
  dependencies and one release adds only two year tables.

## Consequences

- Every new year needs a small, reviewable table update and test.
- `holidays` replaces the built-in table entirely; callers wanting to add one
  day merge the table themselves (documented in the README).
- Temporary holidays declared by the government are never included by default.
