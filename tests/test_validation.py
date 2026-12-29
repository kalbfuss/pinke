import pytest

from pinke.cbs import CbsEntry, CbsTemplate
from pinke.validation import (
    ValidationError,
    parse_number,
    require_cbs_code,
    require_entry_code,
    require_entry_parent,
    require_entry_type,
    require_non_empty,
    require_positive_rate,
    require_price,
    require_positive_quantity,
    require_template_name,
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


def test_require_price_allows_negative_credits():
    assert require_price(-0.01) == -0.01
    assert require_price(0) == 0
    assert require_price(12.5) == 12.5


def test_require_positive_rate():
    with pytest.raises(ValidationError):
        require_positive_rate(0, "buy price")
    with pytest.raises(ValidationError):
        require_positive_rate(-1, "sell price")
    assert require_positive_rate(1.1, "buy price") == 1.1


def test_parse_number():
    assert parse_number("3.5", "quantity") == 3.5
    with pytest.raises(ValidationError):
        parse_number("abc", "quantity")
    with pytest.raises(ValidationError):
        parse_number("", "quantity")


def test_parse_number_accepts_comma_decimal_separator():
    """Comma-decimal input (e.g. German-prefilled fields) parses back."""
    assert parse_number("50,00", "unit price") == 50.0
    assert parse_number("3,5", "quantity") == 3.5
    with pytest.raises(ValidationError):
        parse_number("1,2,3", "quantity")


def test_require_template_name():
    with pytest.raises(ValidationError):
        require_template_name("   ")
    with pytest.raises(ValidationError):
        require_template_name(None)
    assert require_template_name("  My plan ") == "My plan"


def test_require_entry_code():
    with pytest.raises(ValidationError):
        require_entry_code("")
    with pytest.raises(ValidationError):
        require_entry_code(None)
    assert require_entry_code(" 211 ") == "211"


@pytest.mark.parametrize("entry_type", [None, "direct", "indirect", "reserves"])
def test_require_entry_type_accepts_supported_keys_and_unassigned(entry_type):
    assert require_entry_type(entry_type) == entry_type


@pytest.mark.parametrize("entry_type", ["", "Direct", "other", 0, False, [], {}])
def test_require_entry_type_rejects_unsupported_values(entry_type):
    with pytest.raises(ValidationError):
        require_entry_type(entry_type)


def test_require_cbs_code():
    template = CbsTemplate(name="Plan", entries=[CbsEntry(code="2")])
    assert require_cbs_code("2", template) == "2"
    with pytest.raises(ValidationError):
        require_cbs_code("", template)
    with pytest.raises(ValidationError):
        require_cbs_code("99", template)


def test_require_cbs_code_rejects_higher_levels():
    """Only lowest-level (childless) entries are valid line-item codes."""
    template = make_tree_template()  # 2 -> 21 -> 211
    assert require_cbs_code("211", template) == "211"
    with pytest.raises(ValidationError):
        require_cbs_code("2", template)
    with pytest.raises(ValidationError):
        require_cbs_code("21", template)


def make_tree_template() -> CbsTemplate:
    """A small hierarchy: 2 -> 21 -> 211."""
    return CbsTemplate(
        name="Plan",
        entries=[
            CbsEntry(code="2", id=1),
            CbsEntry(code="21", id=2, parent_id=1),
            CbsEntry(code="211", id=3, parent_id=2),
        ],
    )


def test_require_entry_parent_accepts_none_and_same_template():
    template = make_tree_template()
    assert require_entry_parent(None, template) is None
    assert require_entry_parent(1, template) == 1
    assert require_entry_parent(2, template, self_id=3) == 2


def test_require_entry_parent_rejects_unknown_or_foreign_parent():
    template = make_tree_template()
    with pytest.raises(ValidationError):
        require_entry_parent(99, template)
    other = CbsTemplate(name="Other", entries=[CbsEntry(code="2", id=7)])
    with pytest.raises(ValidationError):
        require_entry_parent(7, template)
    assert require_entry_parent(7, other) == 7


def test_require_entry_parent_rejects_self_and_cycles():
    template = make_tree_template()
    with pytest.raises(ValidationError):
        require_entry_parent(1, template, self_id=1)
    # making 2 a child of its own descendant 211 would create a cycle
    with pytest.raises(ValidationError):
        require_entry_parent(3, template, self_id=2)
    # 211 may move under 2: that is not a cycle
    assert require_entry_parent(1, template, self_id=3) == 1


def test_german_validation_messages():
    """Validation messages and field names are translated to German."""
    from pinke.i18n import GERMAN, set_language

    set_language(GERMAN)
    try:
        with pytest.raises(ValidationError, match="Projektname darf nicht leer sein"):
            require_non_empty("", "project name")
        with pytest.raises(ValidationError, match="Die Menge muss größer als null sein"):
            require_positive_quantity(0)
        with pytest.raises(ValidationError, match="Menge muss eine Zahl sein"):
            parse_number("abc", "quantity")
        with pytest.raises(ValidationError, match="Der Vorlagenname darf nicht leer sein"):
            require_template_name("")
        with pytest.raises(ValidationError, match="CBS-Eintragstyp"):
            require_entry_type("invalid")
    finally:
        set_language("en")


def test_require_currency_code_normalizes_and_accepts_three_letters():
    from pinke.validation import require_currency_code

    assert require_currency_code("CHF") == "CHF"
    assert require_currency_code(" chf ") == "CHF"
    assert require_currency_code("eur") == "EUR"


@pytest.mark.parametrize("code", ["", "CH", "CHF1", "1234", "ÄBC", "EU RO"])
def test_require_currency_code_rejects_malformed_codes(code):
    from pinke.validation import require_currency_code

    with pytest.raises(ValidationError):
        require_currency_code(code)


def test_require_symbol_position_accepts_prefix_and_suffix():
    from pinke.validation import require_symbol_position

    assert require_symbol_position("prefix") == "prefix"
    assert require_symbol_position("suffix") == "suffix"


def test_require_symbol_position_rejects_other_values():
    from pinke.validation import require_symbol_position

    with pytest.raises(ValidationError):
        require_symbol_position("middle")


def test_require_unit_code_normalizes_and_accepts_short_codes():
    from pinke.validation import require_unit_code

    assert require_unit_code(" h ") == "h"
    assert require_unit_code("m²") == "m²"
    assert require_unit_code("x" * 16) == "x" * 16


@pytest.mark.parametrize("code", ["", "   ", None, "x" * 17])
def test_require_unit_code_rejects_empty_and_too_long_codes(code):
    from pinke.validation import require_unit_code

    with pytest.raises(ValidationError):
        require_unit_code(code)


def test_require_separator_accepts_a_single_character():
    from pinke.validation import require_separator

    assert require_separator(".", "decimal separator") == "."
    assert require_separator(" ", "group separator") == " "


@pytest.mark.parametrize("text", ["", ".x", "..", None])
def test_require_separator_rejects_not_exactly_one_character(text):
    from pinke.validation import require_separator

    with pytest.raises(ValidationError) as excinfo:
        require_separator(text, "decimal separator")
    assert "decimal separator must be a single character" in str(excinfo.value)


def test_require_distinct_separators():
    from pinke.validation import require_distinct_separators

    require_distinct_separators(".", ",")  # different: fine
    with pytest.raises(ValidationError) as excinfo:
        require_distinct_separators(".", ".")
    assert "must differ" in str(excinfo.value)
