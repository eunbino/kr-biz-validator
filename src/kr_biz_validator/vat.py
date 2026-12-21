"""VAT and estimated price <-> base amount conversions."""

from __future__ import annotations

import re
from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP
from typing import Union

MoneyInput = Union[int, str, Decimal]

_VAT_RATE = Decimal("0.10")
_BASE_MULTIPLIER = Decimal("1.10")
_AMOUNT_STRING_RE = re.compile(r"^[-+]?\d+(?:\.\d+)?$")


@dataclass(frozen=True)
class VatBreakdown:
    supply_krw: int
    vat_krw: int
    total_krw: int

    def to_dict(self) -> dict[str, int]:
        return {
            "supply_krw": self.supply_krw,
            "vat_krw": self.vat_krw,
            "total_krw": self.total_krw,
        }


def _to_won(value: MoneyInput) -> int:
    """Convert int, Decimal or numeric string to an integer won amount."""
    if isinstance(value, bool):
        raise TypeError("bool cannot be used as an amount")
    if isinstance(value, int):
        amount = Decimal(value)
    elif isinstance(value, Decimal):
        amount = value
    elif isinstance(value, str):
        cleaned = value.strip().replace(",", "").replace(" ", "")
        if cleaned.endswith("원"):
            cleaned = cleaned[:-1]
        if not cleaned or not _AMOUNT_STRING_RE.fullmatch(cleaned):
            raise ValueError(f"could not parse amount string: {value!r}")
        amount = Decimal(cleaned)
    else:
        raise TypeError("amount must be int, Decimal or str (e.g. '198,000,000원')")

    if not amount.is_finite():
        raise ValueError("amount is not finite")
    if amount != amount.to_integral_value():
        raise ValueError(f"amount is below 1 KRW: {value!r}")
    if amount < 0:
        raise ValueError(f"negative amounts are not supported: {value!r}")
    return int(amount)


def _round_won(value: Decimal) -> int:
    return int(value.quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def vat_amount(supply_krw: MoneyInput) -> int:
    """10% VAT on a supply amount, rounded to the won."""
    supply = _to_won(supply_krw)
    return _round_won(Decimal(supply) * _VAT_RATE)


def total_with_vat(supply_krw: MoneyInput) -> int:
    """Supply amount plus VAT."""
    supply = _to_won(supply_krw)
    return supply + vat_amount(supply)


def base_amount_from_estimate(estimate_krw: MoneyInput) -> int:
    """Base amount (VAT included) = estimated price x 1.1, rounded to the won."""
    return total_with_vat(estimate_krw)


def supply_from_total(total_krw: MoneyInput) -> int:
    """Supply amount from a VAT-inclusive total: total / 1.1, rounded."""
    total = _to_won(total_krw)
    return _round_won(Decimal(total) / _BASE_MULTIPLIER)


def estimate_from_base_amount(base_amount_krw: MoneyInput) -> int:
    """Estimated price (VAT excluded) from a base amount."""
    return supply_from_total(base_amount_krw)


def split_total(total_krw: MoneyInput) -> VatBreakdown:
    """Break a VAT-inclusive total into supply and VAT amounts."""
    total = _to_won(total_krw)
    supply = supply_from_total(total)
    return VatBreakdown(supply_krw=supply, vat_krw=total - supply, total_krw=total)
