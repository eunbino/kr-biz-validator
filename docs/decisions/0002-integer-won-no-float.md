# 0002 — Money is integer won; `float` is rejected

- Status: live
- Date: 2026-12-21

## Context

Korean procurement amounts are whole won (VAT, estimated price, base amount).
`0.1` is not representable in binary floating point, so `× 1.1` on a `float`
can land a won off at rounding boundaries. Procurement comparisons care about
exact won values.

## Decision

Accept `int`, `Decimal`, or strings such as `"180,000,000원"`. Compute with
`Decimal` and round `ROUND_HALF_UP` to the won. `float` and `bool` raise
`TypeError`; negative values, sub-won amounts and non-numeric strings raise
`ValueError`.

## Rejected

- **`float` convenience overload.** It would silently introduce errors the
  package exists to avoid.
- **Banker's rounding (`ROUND_HALF_EVEN`).** The 110% and VAT conventions use
  half-up; mixing rules would make round-trips drift.

## Consequences

- `base_amount_from_estimate(180_000_000) == 198_000_000` and the reverse
  round-trip stays within 1 KRW at boundary values.
- Callers with floats must convert explicitly, which makes the rounding point
  visible in their code.
