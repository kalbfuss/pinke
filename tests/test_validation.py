import pytest

from pinke.validation import (
    ValidationError,
    parse_number,
    require_non_empty,
    require_non_negative_price,
    require_positive_quantity,
)


def test_require_non_empty_rejects_blank():
    for bad in ["", "   ", None]:
        with pytest.raises(ValidationError):
            require_non_empty(bad, "description")


def test_require_non_empty_strips_and_returns():
    assert require_non_empty("  hello ", "description") == "hello"


def test_require_positive_quantity():
    with pytest.raises(ValidationError):
        require_positive_quantity(0)
    with pytest.raises(ValidationError):
        require_positive_quantity(-1)
    assert require_positive_quantity(0.5) == 0.5


def test_require_non_negative_price():
    with pytest.raises(ValidationError):
        require_non_negative_price(-0.01)
    assert require_non_negative_price(0) == 0
    assert require_non_negative_price(12.5) == 12.5


def test_parse_number():
    assert parse_number("3.5", "quantity") == 3.5
    with pytest.raises(ValidationError):
        parse_number("abc", "quantity")
    with pytest.raises(ValidationError):
        parse_number("", "quantity")
