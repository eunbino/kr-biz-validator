"""Validation and normalization helpers for Korean B2B data."""

from .business_days import (
    HolidayDataError,
    add_business_days,
    business_days_between,
    business_days_left,
    d_day,
    d_day_label,
    is_business_day,
    next_business_day,
)
from .business_number import (
    BusinessNumberResult,
    checksum_digit,
    format_business_number,
    is_valid_business_number,
    validate_business_number,
)
from .company import (
    company_key,
    deduplicate_companies,
    group_companies,
    normalize_company_name,
    same_company,
)
from .vat import (
    VatBreakdown,
    base_amount_from_estimate,
    estimate_from_base_amount,
    split_total,
    total_with_vat,
    vat_amount,
)

__version__ = "0.1.0"

__all__ = [
    "BusinessNumberResult",
    "HolidayDataError",
    "VatBreakdown",
    "add_business_days",
    "base_amount_from_estimate",
    "business_days_between",
    "business_days_left",
    "checksum_digit",
    "company_key",
    "d_day",
    "d_day_label",
    "deduplicate_companies",
    "estimate_from_base_amount",
    "format_business_number",
    "group_companies",
    "is_business_day",
    "is_valid_business_number",
    "next_business_day",
    "normalize_company_name",
    "same_company",
    "split_total",
    "total_with_vat",
    "validate_business_number",
    "vat_amount",
    "__version__",
]
