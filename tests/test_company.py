import pytest

from kr_biz_validator.company import (
    company_key,
    deduplicate_companies,
    group_companies,
    normalize_company_name,
    same_company,
)


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("(주)가나 테크", "가나 테크"),
        ("주식회사 가나", "가나"),
        ("가나 주식회사", "가나"),
        ("가나(주)", "가나"),
        ("㈜가나", "가나"),
        ("（주）가나", "가나"),
        ("(유)다온", "다온"),
        ("유한회사 다온", "다온"),
        ("(합)한빛물산", "한빛물산"),
        ("재단법인 미래", "미래"),
        ("  (주)  가나   테크  ", "가나 테크"),
    ],
)
def test_normalize_company_name(raw, expected):
    assert normalize_company_name(raw) == expected


def test_company_key_ignores_markers_spacing_and_punctuation():
    assert company_key("(주)가나 테크") == "가나테크"
    assert company_key("주식회사 가나테크") == "가나테크"
    assert company_key("가나, 테크") == "가나테크"
    assert company_key("가나 / 테크") == "가나테크"
    assert company_key("㈜가나") == "가나"


def test_company_key_lowercases_latin():
    assert company_key("ABC Tech") == company_key("abc tech") == "abctech"
    assert company_key("ABC-Tech Co.") == "abctechco"


def test_same_company():
    assert same_company("(주)가나 테크", "주식회사 가나테크") is True
    assert same_company("(주)가나", "(주)다온") is False
    assert same_company("", "") is False
    assert same_company("(주)", "주식회사") is False


def test_deduplicate_companies_preserves_order():
    names = [
        "(주)가나 테크",
        "(주)다온",
        "주식회사 가나 테크",
        "㈜다온",
        "가나/테크",
    ]
    assert deduplicate_companies(names) == ["가나 테크", "다온"]


def test_deduplicate_drops_empty_and_marker_only_names():
    names = ["", "   ", "(주)", "주식회사", "(주)가나"]
    assert deduplicate_companies(names) == ["가나"]


def test_deduplicate_empty_input():
    assert deduplicate_companies([]) == []


def test_group_companies_collects_variants():
    names = ["(주)가나", "가나", "주식회사 가나", "(주)다온"]
    groups = group_companies(names)
    assert groups == {
        "가나": ["(주)가나", "가나", "주식회사 가나"],
        "다온": ["(주)다온"],
    }


def test_non_string_raises_type_error():
    with pytest.raises(TypeError):
        normalize_company_name(None)  # type: ignore[arg-type]
