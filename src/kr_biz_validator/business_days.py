"""Business-day arithmetic excluding weekends and Korean public holidays."""

from __future__ import annotations

from datetime import date, timedelta
from typing import Iterable

from .holidays import COVERED_YEARS, HOLIDAYS


class HolidayDataError(ValueError):
    """Raised when a date falls outside the bundled holiday years."""


def _normalize_holidays(holidays: Iterable[date] | None) -> frozenset[date] | None:
    if holidays is None:
        return None
    return frozenset(holidays)


def _require_year(day: date, custom: frozenset[date] | None) -> None:
    if custom is None and day.year not in COVERED_YEARS:
        low, high = min(COVERED_YEARS), max(COVERED_YEARS)
        raise HolidayDataError(
            f"The year {day.year} is outside the bundled holiday data range ({low}-{high}). "
            "Pass that year's holidays explicitly via the holidays argument."
        )


def _is_business(day: date, holiday_set: frozenset[date], custom: frozenset[date] | None) -> bool:
    _require_year(day, custom)
    if day.weekday() >= 5:
        return False
    return day not in holiday_set


def is_business_day(day: date, holidays: Iterable[date] | None = None) -> bool:
    """True when ``day`` is Monday-Friday and not a public holiday."""
    custom = _normalize_holidays(holidays)
    holiday_set = HOLIDAYS if custom is None else custom
    return _is_business(day, holiday_set, custom)


def next_business_day(day: date, holidays: Iterable[date] | None = None) -> date:
    """Return ``day`` itself if it is a business day, else the next one."""
    custom = _normalize_holidays(holidays)
    holiday_set = HOLIDAYS if custom is None else custom
    current = day
    while not _is_business(current, holiday_set, custom):
        current += timedelta(days=1)
    return current


def add_business_days(
    start: date, days: int, holidays: Iterable[date] | None = None
) -> date:
    """Add ``days`` business days to ``start`` (Excel WORKDAY semantics).

    ``days`` may be negative. ``days=0`` returns ``start`` unchanged even if
    it is a weekend. The start date itself is never counted.
    """
    if isinstance(days, bool) or not isinstance(days, int):
        raise TypeError("days must be an int")
    if days == 0:
        return start
    custom = _normalize_holidays(holidays)
    holiday_set = HOLIDAYS if custom is None else custom
    step = timedelta(days=1 if days > 0 else -1)
    remaining = abs(days)
    current = start
    while remaining > 0:
        current += step
        if _is_business(current, holiday_set, custom):
            remaining -= 1
    return current


def business_days_between(
    start: date, end: date, holidays: Iterable[date] | None = None
) -> int:
    """Count business days in ``[start, end]`` (Excel NETWORKDAYS semantics).

    Both endpoints are included. If ``start > end`` the result is negative.
    """
    if start == end:
        return 1 if is_business_day(start, holidays) else 0
    sign = 1
    if start > end:
        start, end = end, start
        sign = -1
    custom = _normalize_holidays(holidays)
    holiday_set = HOLIDAYS if custom is None else custom
    count = 0
    current = start
    while current <= end:
        if _is_business(current, holiday_set, custom):
            count += 1
        current += timedelta(days=1)
    return sign * count


def business_days_left(
    target: date, today: date, holidays: Iterable[date] | None = None
) -> int:
    """Business days remaining after ``today`` up to and including ``target``.

    Negative when ``target`` is in the past. When ``target == today`` the
    result is 0.
    """
    if target > today:
        return business_days_between(today + timedelta(days=1), target, holidays)
    if target < today:
        return -business_days_between(target + timedelta(days=1), today, holidays)
    return 0


def d_day_label(target: date, today: date) -> str:
    """D-day label: ``D-5``, ``D-day`` or ``D+3``."""
    diff = (target - today).days
    if diff == 0:
        return "D-day"
    if diff > 0:
        return f"D-{diff}"
    return f"D+{-diff}"


def d_day(
    target: date, today: date | None = None, holidays: Iterable[date] | None = None
) -> dict[str, object]:
    """Return calendar days, label and business days for a target date."""
    if today is None:
        today = date.today()
    diff = (target - today).days
    return {
        "today": today.isoformat(),
        "target": target.isoformat(),
        "days": diff,
        "label": d_day_label(target, today),
        "business_days_left": business_days_left(target, today, holidays),
        "target_is_business_day": is_business_day(target, holidays),
    }
