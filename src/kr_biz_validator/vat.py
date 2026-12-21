"""VAT and estimated price (추정가격) <-> base amount (기초금액) conversions."""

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
        raise TypeError("bool은 금액으로 사용할 수 없습니다")
    if isinstance(value, int):
        amount = Decimal(value)
    elif isinstance(value, Decimal):
        amount = value
    elif isinstance(value, str):
        cleaned = value.strip().replace(",", "").replace(" ", "")
        if cleaned.endswith("원"):
            cleaned = cleaned[:-1]
        if not cleaned or not _AMOUNT_STRING_RE.fullmatch(cleaned):
            raise ValueError(f"금액 문자열을 해석하지 못했습니다: {value!r}")
        amount = Decimal(cleaned)
    else:
        raise TypeError("금액은 int, Decimal, str(예: '198,000,000원') 중 하나여야 합니다")

    if not amount.is_finite():
        raise ValueError("유한한 금액이 아닙니다")
    if amount != amount.to_integral_value():
        raise ValueError(f"원 단위 미만의 금액입니다: {value!r}")
    if amount < 0:
        raise ValueError(f"음수 금액은 지원하지 않습니다: {value!r}")
    return int(amount)


def _round_won(value: Decimal) -> int:
    return int(value.quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def vat_amount(supply_krw: MoneyInput) -> int:
    """공급가액의 부가가치세 10% (원 단위 반올림)."""
    supply = _to_won(supply_krw)
    return _round_won(Decimal(supply) * _VAT_RATE)


def total_with_vat(supply_krw: MoneyInput) -> int:
    """공급가액 + 부가가치세."""
    supply = _to_won(supply_krw)
    return supply + vat_amount(supply)


def base_amount_from_estimate(estimate_krw: MoneyInput) -> int:
    """기초금액(부가가치세 포함) = 추정가격 × 1.1, 원 단위 반올림."""
    return total_with_vat(estimate_krw)


def supply_from_total(total_krw: MoneyInput) -> int:
    """총액(부가가치세 포함)에서 공급가액을 역산. 총액 ÷ 1.1 반올림."""
    total = _to_won(total_krw)
    return _round_won(Decimal(total) / _BASE_MULTIPLIER)


def estimate_from_base_amount(base_amount_krw: MoneyInput) -> int:
    """기초금액에서 추정가격(부가가치세 제외)을 역산."""
    return supply_from_total(base_amount_krw)


def split_total(total_krw: MoneyInput) -> VatBreakdown:
    """Break a VAT-inclusive total into supply and VAT amounts."""
    total = _to_won(total_krw)
    supply = supply_from_total(total)
    return VatBreakdown(supply_krw=supply, vat_krw=total - supply, total_krw=total)
