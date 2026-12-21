from datetime import date

import pytest

from kr_biz_validator.business_days import (
    HolidayDataError,
    add_business_days,
    business_days_between,
    business_days_left,
    d_day,
    d_day_label,
    is_business_day,
    next_business_day,
)


def test_is_business_day_weekday_and_weekend():
    assert is_business_day(date(2026, 12, 21)) is True  # Monday
    assert is_business_day(date(2026, 12, 19)) is False  # Saturday
    assert is_business_day(date(2026, 12, 20)) is False  # Sunday


@pytest.mark.parametrize(
    "holiday",
    [
        date(2026, 12, 25),  # 기독탄신일 (Friday)
        date(2026, 5, 1),  # 노동절
        date(2026, 5, 5),  # 어린이날
        date(2026, 6, 3),  # 지방선거일
        date(2026, 7, 17),  # 제헌절
        date(2026, 8, 17),  # 광복절 대체공휴일
        date(2026, 10, 5),  # 개천절 대체공휴일
        date(2027, 2, 9),  # 설날 대체공휴일
        date(2027, 10, 11),  # 한글날 대체공휴일
        date(2027, 12, 27),  # 기독탄신일 대체공휴일
    ],
)
def test_public_holidays_are_not_business_days(holiday):
    assert is_business_day(holiday) is False


def test_next_business_day():
    assert next_business_day(date(2026, 12, 24)) == date(2026, 12, 24)
    assert next_business_day(date(2026, 12, 25)) == date(2026, 12, 28)
    assert next_business_day(date(2026, 12, 26)) == date(2026, 12, 28)
    assert next_business_day(date(2026, 12, 27)) == date(2026, 12, 28)


def test_add_business_days_skips_holiday_and_weekend():
    assert add_business_days(date(2026, 12, 21), 5) == date(2026, 12, 29)
    assert add_business_days(date(2026, 12, 21), 1) == date(2026, 12, 22)


def test_add_business_days_across_substitute_holiday():
    assert add_business_days(date(2026, 8, 14), 1) == date(2026, 8, 18)


def test_add_business_days_across_lunar_new_year_2026():
    assert add_business_days(date(2026, 2, 13), 1) == date(2026, 2, 19)


def test_add_business_days_across_lunar_new_year_2027():
    assert add_business_days(date(2027, 2, 5), 1) == date(2027, 2, 10)


def test_add_zero_days_returns_start_even_on_weekend():
    assert add_business_days(date(2026, 12, 26), 0) == date(2026, 12, 26)


def test_add_negative_business_days():
    assert add_business_days(date(2026, 12, 29), -5) == date(2026, 12, 21)


def test_add_business_days_rejects_non_integer():
    with pytest.raises(TypeError):
        add_business_days(date(2026, 12, 21), 1.5)  # type: ignore[arg-type]
    with pytest.raises(TypeError):
        add_business_days(date(2026, 12, 21), True)  # type: ignore[arg-type]


def test_business_days_between_inclusive():
    assert business_days_between(date(2026, 12, 21), date(2026, 12, 25)) == 4
    assert business_days_between(date(2026, 12, 24), date(2026, 12, 28)) == 2
    assert business_days_between(date(2026, 12, 19), date(2026, 12, 20)) == 0


def test_business_days_between_single_day():
    assert business_days_between(date(2026, 12, 21), date(2026, 12, 21)) == 1
    assert business_days_between(date(2026, 12, 25), date(2026, 12, 25)) == 0


def test_business_days_between_reversed_is_negative():
    assert business_days_between(date(2026, 12, 25), date(2026, 12, 21)) == -4


def test_business_days_left():
    today = date(2026, 12, 21)
    assert business_days_left(date(2026, 12, 29), today) == 5
    assert business_days_left(date(2026, 12, 21), today) == 0
    assert business_days_left(date(2026, 12, 25), date(2026, 12, 24)) == 0
    assert business_days_left(date(2026, 12, 21), date(2026, 12, 29)) == -5


def test_d_day_label():
    today = date(2026, 12, 21)
    assert d_day_label(date(2026, 12, 29), today) == "D-8"
    assert d_day_label(date(2026, 12, 21), today) == "D-day"
    assert d_day_label(date(2026, 12, 19), today) == "D+2"


def test_d_day_payload():
    result = d_day(date(2026, 12, 29), today=date(2026, 12, 21))
    assert result == {
        "today": "2026-12-21",
        "target": "2026-12-29",
        "days": 8,
        "label": "D-8",
        "business_days_left": 5,
        "target_is_business_day": True,
    }


def test_d_day_on_holiday_target():
    result = d_day(date(2026, 12, 25), today=date(2026, 12, 21))
    assert result["label"] == "D-4"
    assert result["target_is_business_day"] is False
    assert result["business_days_left"] == 3


def test_custom_holidays_replace_bundled_data():
    assert is_business_day(date(2026, 12, 25), holidays=[]) is True
    assert is_business_day(date(2026, 12, 24), holidays=[date(2026, 12, 24)]) is False


def test_custom_holidays_allow_uncovered_year():
    assert is_business_day(date(2028, 1, 3), holidays=[]) is True
    assert add_business_days(date(2027, 12, 30), 2, holidays=[]) == date(2028, 1, 3)


def test_uncovered_year_raises_without_custom_holidays():
    with pytest.raises(HolidayDataError):
        is_business_day(date(2028, 1, 3))
    with pytest.raises(HolidayDataError):
        add_business_days(date(2027, 12, 30), 2)
    with pytest.raises(HolidayDataError):
        business_days_between(date(2027, 12, 30), date(2028, 1, 4))
