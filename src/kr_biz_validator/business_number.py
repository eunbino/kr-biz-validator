"""Korean Business Registration Number validation."""

from __future__ import annotations

import re
from dataclasses import dataclass

_WEIGHTS = (1, 3, 7, 1, 3, 7, 1, 3, 5)

REASON_LABELS = {
    "length": "not 10 digits",
    "all_zeros": "all-zero numbers are not used",
    "checksum": "check digit does not match",
}


@dataclass(frozen=True)
class BusinessNumberResult:
    valid: bool
    digits: str
    formatted: str
    reason: str | None = None
    expected_check_digit: int | None = None
    actual_check_digit: int | None = None

    def to_dict(self) -> dict[str, object]:
        return {
            "valid": self.valid,
            "digits": self.digits,
            "formatted": self.formatted,
            "reason": self.reason,
            "expected_check_digit": self.expected_check_digit,
            "actual_check_digit": self.actual_check_digit,
        }


def extract_digits(value: str) -> str:
    """Keep only digits. Raises TypeError for non-string input."""
    if not isinstance(value, str):
        raise TypeError("business registration numbers must be passed as strings")
    return re.sub(r"\D", "", value)


def checksum_digit(first_nine: str) -> int:
    """Compute the 10th digit from the first 9 digits.

    Weights 1,3,7,1,3,7,1,3,5 are applied to digits 1-9, then the quotient
    of digit 9 times 5 divided by 10 is added. The check digit is
    ``(10 - total % 10) % 10``.
    """
    if not re.fullmatch(r"\d{9}", first_nine):
        raise ValueError("the first 9 digits are required")
    total = sum(int(digit) * weight for digit, weight in zip(first_nine, _WEIGHTS))
    total += (int(first_nine[8]) * 5) // 10
    return (10 - total % 10) % 10


def format_business_number(value: str) -> str:
    """Format 10 digits as ``XXX-XX-XXXXX``. Raises ValueError otherwise."""
    digits = extract_digits(value)
    if len(digits) != 10:
        raise ValueError(f"10 digits are required: {value!r}")
    return f"{digits[:3]}-{digits[3:5]}-{digits[5:]}"


def validate_business_number(value: str) -> BusinessNumberResult:
    """Validate structure and checksum, returning a detailed result."""
    digits = extract_digits(value)
    if len(digits) != 10:
        return BusinessNumberResult(
            valid=False,
            digits=digits,
            formatted=digits,
            reason="length",
        )
    formatted = f"{digits[:3]}-{digits[3:5]}-{digits[5:]}"
    if digits == "0000000000":
        return BusinessNumberResult(
            valid=False,
            digits=digits,
            formatted=formatted,
            reason="all_zeros",
            expected_check_digit=0,
            actual_check_digit=0,
        )
    expected = checksum_digit(digits[:9])
    actual = int(digits[9])
    return BusinessNumberResult(
        valid=expected == actual,
        digits=digits,
        formatted=formatted,
        reason=None if expected == actual else "checksum",
        expected_check_digit=expected,
        actual_check_digit=actual,
    )


def is_valid_business_number(value: str) -> bool:
    return validate_business_number(value).valid
