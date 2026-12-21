import pytest

from kr_biz_validator.business_number import (
    checksum_digit,
    format_business_number,
    is_valid_business_number,
    validate_business_number,
)


def test_checksum_digit_known_values():
    assert checksum_digit("124810099") == 8
    assert checksum_digit("123456789") == 1
    assert checksum_digit("987654321") == 5


@pytest.mark.parametrize("bad", ["12345678", "1234567890", "abc", ""])
def test_checksum_digit_requires_nine_digits(bad):
    with pytest.raises(ValueError):
        checksum_digit(bad)


@pytest.mark.parametrize(
    ("raw", "formatted"),
    [
        ("124-81-00998", "124-81-00998"),
        ("1248100998", "124-81-00998"),
        ("124 81 00998", "124-81-00998"),
        ("사업자번호 124-81-00998", "124-81-00998"),
        ("123-45-67891", "123-45-67891"),
        ("987-65-43215", "987-65-43215"),
    ],
)
def test_valid_business_numbers(raw, formatted):
    result = validate_business_number(raw)
    assert result.valid is True
    assert result.formatted == formatted
    assert result.reason is None
    assert is_valid_business_number(raw) is True


def test_invalid_checksum():
    result = validate_business_number("123-45-67890")
    assert result.valid is False
    assert result.reason == "checksum"
    assert result.expected_check_digit == 1
    assert result.actual_check_digit == 0
    assert result.formatted == "123-45-67890"


@pytest.mark.parametrize("raw", ["124-81-0099", "124810099812", "", "abc"])
def test_invalid_length(raw):
    result = validate_business_number(raw)
    assert result.valid is False
    assert result.reason == "length"


def test_all_zeros_is_rejected():
    result = validate_business_number("000-00-00000")
    assert result.valid is False
    assert result.reason == "all_zeros"


def test_format_business_number():
    assert format_business_number("1248100998") == "124-81-00998"
    with pytest.raises(ValueError):
        format_business_number("12481")


def test_non_string_input_raises_type_error():
    with pytest.raises(TypeError):
        validate_business_number(1248100998)  # type: ignore[arg-type]


def test_result_to_dict():
    data = validate_business_number("124-81-00998").to_dict()
    assert data == {
        "valid": True,
        "digits": "1248100998",
        "formatted": "124-81-00998",
        "reason": None,
        "expected_check_digit": 8,
        "actual_check_digit": 8,
    }


def test_any_first_nine_digits_match_their_computed_check_digit():
    for first_nine in ("100000000", "200000007", "111111111", "555555555"):
        check = checksum_digit(first_nine)
        candidate = first_nine + str(check)
        assert validate_business_number(candidate).valid is True
