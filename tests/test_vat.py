from decimal import Decimal

import pytest

from kr_biz_validator.vat import (
    base_amount_from_estimate,
    estimate_from_base_amount,
    split_total,
    supply_from_total,
    total_with_vat,
    vat_amount,
)


def test_vat_amount_basic():
    assert vat_amount(100_000_000) == 10_000_000
    assert vat_amount(180_000_000) == 18_000_000


def test_vat_amount_rounds_half_up():
    assert vat_amount(5) == 1
    assert vat_amount(4) == 0
    assert vat_amount(15) == 2


def test_total_and_base_amount():
    assert total_with_vat(180_000_000) == 198_000_000
    assert base_amount_from_estimate(180_000_000) == 198_000_000
    assert base_amount_from_estimate(58_000_000) == 63_800_000


def test_estimate_from_base_amount():
    assert estimate_from_base_amount(220_000_000) == 200_000_000
    assert supply_from_total(198_000_000) == 180_000_000


def test_round_trip_for_representative_amounts():
    for estimate in (1, 5, 15, 25, 1_000, 58_000_000, 180_000_000, 12_345_678):
        base = base_amount_from_estimate(estimate)
        assert estimate_from_base_amount(base) == estimate


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("180,000,000원", 18_000_000),
        (" 180000000 ", 18_000_000),
        ("1000000", 100_000),
        (Decimal("5000000"), 500_000),
        (5000000, 500_000),
        (0, 0),
    ],
)
def test_input_formats(raw, expected):
    assert vat_amount(raw) == expected


def test_string_and_decimal_inputs_for_base_conversion():
    assert base_amount_from_estimate("180,000,000원") == 198_000_000
    assert base_amount_from_estimate(Decimal("180000000")) == 198_000_000
    assert estimate_from_base_amount("220,000,000 원") == 200_000_000


@pytest.mark.parametrize("bad", [-1, "-100", Decimal("-5"), "1.5", "abc", "", "1e5"])
def test_invalid_amounts_raise_value_error(bad):
    with pytest.raises(ValueError):
        vat_amount(bad)


@pytest.mark.parametrize("bad", [100.0, True, None])
def test_invalid_types_raise_type_error(bad):
    with pytest.raises(TypeError):
        vat_amount(bad)  # type: ignore[arg-type]


def test_split_total():
    breakdown = split_total(198_000_000)
    assert breakdown.supply_krw == 180_000_000
    assert breakdown.vat_krw == 18_000_000
    assert breakdown.total_krw == 198_000_000
    assert breakdown.to_dict() == {
        "supply_krw": 180_000_000,
        "vat_krw": 18_000_000,
        "total_krw": 198_000_000,
    }


def test_split_total_small_amounts():
    assert split_total(110).to_dict() == {"supply_krw": 100, "vat_krw": 10, "total_krw": 110}
    assert split_total(0).to_dict() == {"supply_krw": 0, "vat_krw": 0, "total_krw": 0}
    assert split_total(10).to_dict() == {"supply_krw": 9, "vat_krw": 1, "total_krw": 10}
