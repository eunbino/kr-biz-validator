"""Korean company name normalization and deduplication."""

from __future__ import annotations

import re
import unicodedata
from typing import Iterable

_CORP_MARKERS = (
    "주식회사",
    "유한책임회사",
    "유한회사",
    "합자회사",
    "합명회사",
    "재단법인",
    "사단법인",
    "협동조합",
)
_BRACKET_MARKER_RE = re.compile(r"[\(\[]\s*(?:주|유|합|재|사|유한|합자|재단|사단)\s*[\)\]]")
_PUNCT_RE = re.compile(r"[\s·.,\-_/\\&'\"`~!@#$%^*+=?|:;<>(){}\[\]]+")
_EDGE_TRIM_RE = re.compile(r"^[\s·.,\-_/]+|[\s·.,\-_/]+$")


def _nfkc(name: str) -> str:
    if not isinstance(name, str):
        raise TypeError("company names must be passed as strings")
    return unicodedata.normalize("NFKC", name)


def normalize_company_name(name: str) -> str:
    """Normalize a name for display.

    Removes corporate-form markers such as ``(주)``, ``㈜``, ``주식회사``
    and collapses whitespace. ``(주)가나 테크`` becomes ``가나 테크``.
    """
    text = _nfkc(name)
    text = _BRACKET_MARKER_RE.sub(" ", text)
    for marker in _CORP_MARKERS:
        text = text.replace(marker, " ")
    text = re.sub(r"\s+", " ", text)
    return _EDGE_TRIM_RE.sub("", text).strip()


def company_key(name: str) -> str:
    """Return a comparison key: lowercase, no markers, whitespace or punctuation."""
    normalized = normalize_company_name(name).lower()
    return _PUNCT_RE.sub("", normalized)


def same_company(left: str, right: str) -> bool:
    left_key = company_key(left)
    return bool(left_key) and left_key == company_key(right)


def deduplicate_companies(names: Iterable[str]) -> list[str]:
    """Remove duplicates in input order, keeping the first display name.

    Empty names and names made only of markers/punctuation are dropped.
    """
    seen: set[str] = set()
    unique: list[str] = []
    for raw in names:
        display = normalize_company_name(raw)
        key = company_key(raw)
        if not key or key in seen:
            continue
        seen.add(key)
        unique.append(display)
    return unique


def group_companies(names: Iterable[str]) -> dict[str, list[str]]:
    """Group raw names by comparison key, preserving input order."""
    groups: dict[str, list[str]] = {}
    for raw in names:
        key = company_key(raw)
        if not key:
            continue
        cleaned = re.sub(r"\s+", " ", _nfkc(raw)).strip()
        groups.setdefault(key, []).append(cleaned)
    return groups
