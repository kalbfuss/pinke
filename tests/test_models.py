import uuid

from pinke.models import (
    LineItem,
    LineItemAllocation,
    Project,
    allocation_local_amount,
    format_amount,
    item_allocations,
    line_total,
    project_total,
)


def test_project_uuid_is_canonical_uuid4_and_distinct():
    first = Project(name="First")
    second = Project(name="Second")

    for value in (first.uuid, second.uuid):
        parsed = uuid.UUID(value)
        assert parsed.version == 4
        assert parsed.variant == uuid.RFC_4122
        assert str(parsed) == value
    assert first.uuid != second.uuid


def test_project_uuid_preserves_an_explicit_value():
    value = "123e4567-e89b-42d3-a456-426614174000"

    assert Project(name="Explicit", uuid=value).uuid == value


def test_project_uuid_does_not_shift_existing_positional_fields():
    project = Project(
        "Name", 7, 3, "Sponsor", "Manager", "Location", "Description", 2, 4, "CHF"
    )

    assert (
        project.name,
        project.id,
        project.cbs_template_id,
        project.sponsor,
        project.project_manager,
        project.location,
        project.description,
        project.folder_id,
        project.position,
        project.currency_code,
    ) == (
        "Name",
        7,
        3,
        "Sponsor",
        "Manager",
        "Location",
        "Description",
        2,
        4,
        "CHF",
    )
    assert uuid.UUID(project.uuid).version == 4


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


def test_format_amount_default_format():
    """Default: 0 decimals with a thousands separator (English locale)."""
    assert format_amount(131.5) == "132"
    assert format_amount(0) == "0"
    assert format_amount(7) == "7"
    assert format_amount(1234567.891) == "1,234,568"


def test_format_amount_configured_decimals():
    """The configured number of decimals is used for the display."""
    from pinke.i18n import set_number_format

    set_number_format(2, True)
    try:
        assert format_amount(131.5) == "131.50"
        assert format_amount(0) == "0.00"
        assert format_amount(1234567.891) == "1,234,567.89"
    finally:
        set_number_format(0, True)


def test_format_amount_without_thousands_separator():
    """With the separator disabled, no group separator is rendered."""
    from pinke.i18n import set_number_format

    set_number_format(2, False)
    try:
        assert format_amount(1234567.891) == "1234567.89"
    finally:
        set_number_format(0, True)


def test_format_amount_german_locale():
    """Amounts use the German separators (comma decimal, dot group)."""
    from pinke.i18n import GERMAN, set_language, set_number_format

    set_language(GERMAN)
    set_number_format(2, True)
    try:
        assert format_amount(131.5) == "131,50"
        assert format_amount(0) == "0,00"
        assert format_amount(1234567.891) == "1.234.567,89"
    finally:
        set_language("en")
        set_number_format(0, True)


def test_format_amount_with_suffix_symbol():
    """A currency symbol after the amount is separated by a space."""
    from pinke.models import Currency, SUFFIX

    eur = Currency(code="EUR", symbol="€", symbol_position=SUFFIX)
    assert format_amount(100, eur) == "100 €"
    assert format_amount(0, eur) == "0 €"


def test_format_amount_with_prefix_symbol():
    """A currency symbol before the amount is separated by a space."""
    from pinke.models import Currency, PREFIX

    usd = Currency(code="USD", symbol="$", symbol_position=PREFIX)
    assert format_amount(100, usd) == "$ 100"


def test_format_amount_currency_without_symbol_falls_back_to_code():
    """A currency without a symbol renders its 3-letter code instead."""
    from pinke.models import Currency, PREFIX, SUFFIX

    chf_suffix = Currency(code="CHF", symbol="", symbol_position=SUFFIX)
    assert format_amount(100, chf_suffix) == "100 CHF"
    chf_prefix = Currency(code="CHF", symbol="", symbol_position=PREFIX)
    assert format_amount(100, chf_prefix) == "CHF 100"


def test_format_amount_without_currency_stays_plain():
    """Without a currency the amount keeps its plain format."""
    assert format_amount(100) == "100"
    assert format_amount(100, None) == "100"


def test_format_amount_with_custom_separators():
    """Custom separator overrides replace the locale's characters."""
    from pinke.i18n import set_language, set_number_format

    set_language("de")
    set_number_format(2, True, ".", ",")
    try:
        assert format_amount(1234567.891) == "1,234,567.89"
    finally:
        set_language("en")
        set_number_format(0, True)


def test_convert_to_default_uses_buy_for_costs_and_sell_for_credits():
    import pytest

    from pinke.models import convert_to_default

    assert convert_to_default(100.0, 1.10, 1.05) == pytest.approx(110.0)  # cost: buy price
    assert convert_to_default(-100.0, 1.10, 1.05) == pytest.approx(-105.0)  # credit: sell price
    assert convert_to_default(0.0, 1.10, 1.05) == 0.0


def test_converted_total_prefers_the_stored_field():
    from pinke.models import LineItem, converted_total, line_total

    item = LineItem(project_id=1, description="a", quantity=2, unit_price=50.0)
    assert converted_total(item) == line_total(item) == 100.0  # fallback
    item.total_default = 110.0
    assert converted_total(item) == 110.0


def test_project_total_aggregates_converted_totals_only():
    from pinke.models import LineItem, project_total

    items = [
        LineItem(project_id=1, description="a", quantity=1, unit_price=100.0, total_default=110.0),
        LineItem(project_id=1, description="b", quantity=1, unit_price=50.0),  # fallback: raw
    ]
    assert project_total(items) == 160.0


def test_line_total_without_unit_is_the_direct_amount():
    """With use_unit false the quantity is the direct cost; no multiplication."""
    item = LineItem(project_id=1, description="a", quantity=200.0, unit_price=0.0, use_unit=False)
    assert line_total(item) == 200.0
    credit = LineItem(project_id=1, description="b", quantity=-50.0, unit_price=0.0, use_unit=False)
    assert line_total(credit) == -50.0


def test_line_total_with_unit_multiplies():
    """With use_unit true (the default) quantity x unit_price applies."""
    item = LineItem(project_id=1, description="a", quantity=8, unit_price=120.0)
    assert item.use_unit is True
    assert line_total(item) == 960.0


def test_item_allocations_preserves_stored_rows():
    item = LineItem(project_id=1, description="a", quantity=2, unit_price=50, id=7)
    rows = [LineItemAllocation(line_item_id=7, quantity=2, phase_id=3)]

    assert item_allocations(item, rows) is rows


def test_item_allocations_supplies_legacy_unassigned_fallback():
    item = LineItem(project_id=1, description="a", quantity=2, unit_price=50, id=7)

    for rows in (None, []):
        fallback = item_allocations(item, rows)
        assert len(fallback) == 1
        assert fallback[0].line_item_id == 7
        assert fallback[0].quantity == 2
        assert fallback[0].phase_id is None
        assert fallback[0].subproject_id is None


def test_allocation_local_amount_supports_units_and_direct_costs():
    allocation = LineItemAllocation(line_item_id=7, quantity=3)
    unit_item = LineItem(project_id=1, description="a", quantity=3, unit_price=12.5)
    direct_item = LineItem(
        project_id=1, description="b", quantity=3, unit_price=999, use_unit=False
    )

    assert allocation_local_amount(unit_item, allocation) == 37.5
    assert allocation_local_amount(direct_item, allocation) == 3
