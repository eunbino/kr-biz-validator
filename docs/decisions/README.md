# Decision records

Short records of choices that shaped the package: what was chosen, what was
rejected, and what follows from it. One file per decision, numbered in order.

| # | Status | Decision |
| --- | --- | --- |
| [0001](0001-strings-for-business-numbers.md) | live | Business registration numbers are strings, never integers |
| [0002](0002-integer-won-no-float.md) | live | Money is integer won; `float` is rejected |
| [0003](0003-embedded-holiday-table.md) | live | 2026–2027 public holidays are embedded; other years fail loudly |
| [0004](0004-exact-key-company-dedupe.md) | live | Company dedupe compares a normalised exact key, not fuzzy similarity |
