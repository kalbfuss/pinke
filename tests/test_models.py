from pinke.models import LineItem, format_amount, line_total, project_total


def test_project_total_matches_spec_scenario():
    items = [
        LineItem(project_id=1, description="a", quantity=2, unit_price=50.00),
        LineItem(project_id=1, description="b", quantity=3, unit_price=10.50),
    ]
    assert project_total(items) == 131.50


def test_project_total_empty_project_is_zero():
    assert project_total([]) == 0.00


def test_line_total():
    item = LineItem(project_id=1, description="a", quantity=4, unit_price=2.5)
    assert line_total(item) == 10.0


def test_format_amount_two_decimals():
    assert format_amount(131.5) == "131.50"
    assert format_amount(0) == "0.00"
    assert format_amount(7) == "7.00"


def test_format_amount_german_locale():
    """Amounts use the comma decimal separator in the German UI."""
    from pinke.i18n import GERMAN, set_language

    set_language(GERMAN)
    try:
        assert format_amount(131.5) == "131,50"
        assert format_amount(0) == "0,00"
    finally:
        set_language("en")


def test_format_amount_with_suffix_symbol():
    """A currency symbol after the amount is separated by a space."""
    from pinke.models import Currency, SUFFIX

    eur = Currency(code="EUR", symbol="€", symbol_position=SUFFIX)
    assert format_amount(100, eur) == "100.00 €"
    assert format_amount(0, eur) == "0.00 €"


def test_format_amount_with_prefix_symbol():
    """A currency symbol before the amount is written without a space."""
    from pinke.models import Currency, PREFIX

    usd = Currency(code="USD", symbol="$", symbol_position=PREFIX)
    assert format_amount(100, usd) == "$100.00"


def test_format_amount_currency_without_symbol_falls_back_to_code():
    """A currency without a symbol renders its 3-letter code instead."""
    from pinke.models import Currency, PREFIX, SUFFIX

    chf_suffix = Currency(code="CHF", symbol="", symbol_position=SUFFIX)
    assert format_amount(100, chf_suffix) == "100.00 CHF"
    chf_prefix = Currency(code="CHF", symbol="", symbol_position=PREFIX)
    assert format_amount(100, chf_prefix) == "CHF 100.00"


def test_format_amount_without_currency_stays_plain():
    """Without a currency the amount keeps its plain format."""
    assert format_amount(100) == "100.00"
    assert format_amount(100, None) == "100.00"
