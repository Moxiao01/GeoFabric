from __future__ import annotations

import pytest

from src.ui.main_window import (
    _parse_optional_scale_denominator,
    _parse_scale_denominator,
)


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("50000", 50000.0),
        (" 50000.5 ", 50000.5),
        ("1:50000", 50000.0),
        ("1 : 25000", 25000.0),
    ],
)
def test_parse_scale_denominator_accepts_denominator_and_ratio(
    text: str, expected: float
) -> None:
    assert _parse_scale_denominator(text) == expected


@pytest.mark.parametrize(
    "text",
    ["", "abc", "0", "-1", "1:0", "2:50000", "nan", "inf"],
)
def test_parse_scale_denominator_rejects_invalid_values(text: str) -> None:
    with pytest.raises(ValueError):
        _parse_scale_denominator(text)


def test_parse_optional_scale_denominator_treats_blank_as_auto_fit() -> None:
    assert _parse_optional_scale_denominator("") is None
    assert _parse_optional_scale_denominator("   ") is None


def test_parse_optional_scale_denominator_accepts_explicit_scale() -> None:
    assert _parse_optional_scale_denominator("1:50000") == 50000.0
