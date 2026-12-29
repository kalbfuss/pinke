"""Tests for currency, exchange-rate, and unit-of-measure storage."""
import pytest

from pinke.storage import Storage
from pinke.validation import ValidationError
from ui_helpers import seeded_db_copy


def test_currencies_are_seeded_on_first_start(storage):
    """A fresh database starts with CHF, EUR, and USD."""
    currencies = {c.code: c for c in storage.list_currencies()}
    assert set(currencies) == {"CHF", "EUR", "USD"}
    assert currencies["CHF"].symbol == ""
    assert currencies["CHF"].symbol_position == "suffix"
    assert currencies["EUR"].symbol == "€"
    assert currencies["EUR"].symbol_position == "suffix"
    assert currencies["USD"].symbol == "$"
    assert currencies["USD"].symbol_position == "prefix"


def test_new_projects_default_to_chf(storage):
    """A project created without a currency gets the default CHF."""
    project = storage.create_project("Demo")
    assert project.currency_code == "CHF"
    assert storage.default_currency_code() == "CHF"


def test_project_currency_can_be_set_and_changed(storage):
    """Projects store an explicit currency; update with None keeps it."""
    project = storage.create_project("Demo", currency_code="USD")
    assert project.currency_code == "USD"
    updated = storage.update_project(project.id, "Demo", project.cbs_template_id)
    assert updated.currency_code == "USD"  # None leaves it unchanged
    updated = storage.update_project(
        project.id, "Demo", project.cbs_template_id, currency_code="EUR"
    )
    assert updated.currency_code == "EUR"


def test_project_currency_must_exist(storage):
    """Creating or updating with an unknown currency code is rejected."""
    with pytest.raises(ValidationError):
        storage.create_project("Demo", currency_code="XXX")
    project = storage.create_project("Demo")
    with pytest.raises(ValidationError):
        storage.update_project(
            project.id, "Demo", project.cbs_template_id, currency_code="XXX"
        )


def test_currency_crud(storage):
    """Currencies can be created, read, updated, and deleted."""
    created = storage.create_currency("GBP", "£", "prefix")
    assert created.code == "GBP"
    assert storage.get_currency("GBP").symbol == "£"
    updated = storage.update_currency("GBP", "£", "suffix")
    assert updated.symbol_position == "suffix"
    storage.delete_currency("GBP")
    assert storage.get_currency("GBP") is None
    storage.delete_currency("GBP")  # deleting a missing currency is a no-op


def test_currency_code_must_be_unique_and_well_formed(storage):
    """Duplicate and malformed currency codes are rejected."""
    with pytest.raises(ValidationError):
        storage.create_currency("CHF")
    with pytest.raises(ValidationError):
        storage.create_currency("CH")
    with pytest.raises(ValidationError):
        storage.create_currency("GBP", "£", "middle")


def test_currency_in_use_cannot_be_deleted(storage):
    """Deleting a currency that projects use is rejected."""
    storage.create_project("Demo", currency_code="EUR")
    with pytest.raises(ValidationError):
        storage.delete_currency("EUR")
    assert storage.get_currency("EUR") is not None


def test_line_item_currency_defaults_to_project_currency(storage):
    """A line item without an explicit currency gets the project's currency."""
    p = storage.create_project("Demo")  # default CHF
    item = storage.add_line_item(p.id, "a", 2, 50.0, "011")
    assert item.currency_code == "CHF"
    assert item.total_default == 100.0
    assert storage.exchange_rates_for_project(p.id) == []
    # explicit currency equal to the project currency needs no rate row either
    item2 = storage.add_line_item(p.id, "b", 1, 10.0, "012", currency_code="CHF")
    assert item2.currency_code == "CHF"
    assert item2.total_default == 10.0
    assert storage.exchange_rates_for_project(p.id) == []


def test_foreign_currency_creates_rate_row_and_converts(storage):
    """A foreign-currency item creates a 1.0/1.0 rate row; costs use the buy price."""
    p = storage.create_project("Demo")
    item = storage.add_line_item(p.id, "a", 1, 100.0, "011", currency_code="EUR")
    assert item.currency_code == "EUR"
    assert item.total_default == 100.0  # rate 1.0 initially
    rates = storage.exchange_rates_for_project(p.id)
    assert [(r.currency_code, r.buy_price, r.sell_price) for r in rates] == [("EUR", 1.0, 1.0)]

    storage.set_exchange_rate(p.id, "EUR", 1.10, 1.05)
    item = storage.line_items_for_project(p.id)[0]
    assert item.total_default == pytest.approx(110.0)  # cost: amount x buy price
    assert storage.project_total(p.id) == pytest.approx(110.0)


def test_credit_uses_sell_price(storage):
    """A negative line total (Gutschrift) converts with the sell price."""
    p = storage.create_project("Demo")
    storage.add_line_item(p.id, "cost", 1, 100.0, "011", currency_code="EUR")
    credit = storage.add_line_item(p.id, "credit", 1, -100.0, "012", currency_code="EUR")
    storage.set_exchange_rate(p.id, "EUR", 1.10, 1.05)
    items = {i.description: i for i in storage.line_items_for_project(p.id)}
    assert items["cost"].total_default == pytest.approx(110.0)  # buy price
    assert items["credit"].total_default == pytest.approx(-105.0)  # sell price
    assert storage.project_total(p.id) == pytest.approx(5.0)


def test_set_exchange_rate_validation(storage):
    """Rate edits reject unknown/primary/unused currencies and non-positive prices."""
    p = storage.create_project("Demo")
    storage.add_line_item(p.id, "a", 1, 10.0, "011", currency_code="EUR")
    with pytest.raises(ValidationError):
        storage.set_exchange_rate(9999, "EUR", 1.1, 1.1)
    with pytest.raises(ValidationError):
        storage.set_exchange_rate(p.id, "XXX", 1.1, 1.1)  # not configured
    with pytest.raises(ValidationError):
        storage.set_exchange_rate(p.id, "CHF", 1.1, 1.1)  # the primary currency
    with pytest.raises(ValidationError):
        storage.set_exchange_rate(p.id, "USD", 1.1, 1.1)  # not used by items
    with pytest.raises(ValidationError):
        storage.set_exchange_rate(p.id, "EUR", 0, 1.0)
    with pytest.raises(ValidationError):
        storage.set_exchange_rate(p.id, "EUR", 1.0, -1.0)
    # unchanged after all rejections
    assert storage.exchange_rates_for_project(p.id)[0].buy_price == 1.0


def test_rate_row_pruned_when_currency_no_longer_used(storage):
    """The table holds only currencies the project's line items use."""
    p = storage.create_project("Demo")
    item = storage.add_line_item(p.id, "a", 1, 10.0, "011", currency_code="EUR")
    assert [r.currency_code for r in storage.exchange_rates_for_project(p.id)] == ["EUR"]
    # switching the item back to the primary currency removes the row
    storage.update_line_item(item.id, "a", 1, 10.0, "011", currency_code="CHF")
    assert storage.exchange_rates_for_project(p.id) == []
    # deleting the last foreign item removes the row as well
    item2 = storage.add_line_item(p.id, "b", 1, 5.0, "012", currency_code="USD")
    assert [r.currency_code for r in storage.exchange_rates_for_project(p.id)] == ["USD"]
    storage.delete_line_item(item2.id)
    assert storage.exchange_rates_for_project(p.id) == []


def test_default_currency_change_converts_rates_and_totals(storage):
    """Changing the primary currency converts the table and all totals."""
    p = storage.create_project("Demo")  # CHF
    chf_item = storage.add_line_item(p.id, "chf", 1, 100.0, "011")  # CHF
    eur_item = storage.add_line_item(p.id, "eur", 1, 100.0, "012", currency_code="EUR")
    storage.set_exchange_rate(p.id, "EUR", 1.10, 1.05)
    assert storage.project_total(p.id) == pytest.approx(210.0)  # 100 CHF + 100 EUR x 1.10

    storage.update_project(p.id, "Demo", p.cbs_template_id, currency_code="EUR")
    project = storage.get_project(p.id)
    assert project.currency_code == "EUR"
    rates = {r.currency_code: r for r in storage.exchange_rates_for_project(p.id)}
    # the EUR row is gone (now the primary currency); CHF gained 1/1.10 and 1/1.05
    assert set(rates) == {"CHF"}
    assert rates["CHF"].buy_price == pytest.approx(1.0 / 1.10)
    assert rates["CHF"].sell_price == pytest.approx(1.0 / 1.05)
    items = {i.description: i for i in storage.line_items_for_project(p.id)}
    assert items["eur"].total_default == 100.0  # now in the primary currency
    assert items["chf"].total_default == pytest.approx(100.0 / 1.10)
    assert storage.project_total(p.id) == pytest.approx(100.0 + 100.0 / 1.10)


def test_delete_currency_rejects_line_item_and_rate_usage(storage):
    """A currency used by a line item or a rate row cannot be deleted."""
    p = storage.create_project("Demo")
    storage.add_line_item(p.id, "a", 1, 10.0, "011", currency_code="EUR")
    with pytest.raises(ValidationError, match="cannot be deleted"):
        storage.delete_currency("EUR")
    assert storage.get_currency("EUR") is not None


def test_units_are_seeded_on_first_start(storage):
    """A fresh database starts with the six built-in units of measure."""
    units = {u.code: u for u in storage.list_units()}
    assert set(units) == {"h", "pc", "m3", "m2", "m", "kg"}
    assert units["h"].label == "Work hours"
    assert units["pc"].label == "Pieces"
    assert units["m3"].label == "Volume"
    assert units["m2"].label == "Area"
    assert units["m"].label == "Length"
    assert units["kg"].label == "Mass"


def test_unit_crud(storage):
    """Units of measure can be created, read, updated, and deleted."""
    created = storage.create_unit("l", "Liters")
    assert created.code == "l"
    assert storage.get_unit("l").label == "Liters"
    updated = storage.update_unit("l", "Liter")
    assert updated.label == "Liter"
    assert updated.code == "l"  # the code is immutable via update
    assert storage.update_unit("l", "x") is not None
    assert storage.update_unit("nope", "x") is None  # missing unit
    storage.delete_unit("l")
    assert storage.get_unit("l") is None
    storage.delete_unit("l")  # deleting a missing unit is a no-op


def test_unit_code_must_be_unique_and_well_formed(storage):
    """Duplicate, empty, and overlong unit codes are rejected."""
    with pytest.raises(ValidationError):
        storage.create_unit("h")  # duplicate of the seeded unit
    with pytest.raises(ValidationError):
        storage.create_unit("   ")
    with pytest.raises(ValidationError):
        storage.create_unit("x" * 17)


def test_unit_in_use_cannot_be_deleted(storage):
    """Deleting a unit that line items still reference is rejected."""
    p = storage.create_project("Demo")
    storage.add_line_item(p.id, "work", 8, 120.0, "011", unit_code="h")
    with pytest.raises(ValidationError):
        storage.delete_unit("h")
    assert storage.get_unit("h") is not None


def test_line_item_unit_code_add_update_keep_clear(storage):
    """A line item's unit code is set on add, kept on None, changed, and cleared."""
    p = storage.create_project("Demo")
    item = storage.add_line_item(p.id, "work", 8, 120.0, "011", unit_code="h")
    assert item.unit_code == "h"
    assert storage.line_items_for_project(p.id)[0].unit_code == "h"
    updated = storage.update_line_item(item.id, "work", 8, 120.0, "011")
    assert updated.unit_code == "h"  # None keeps the unit
    updated = storage.update_line_item(item.id, "work", 8, 120.0, "011", unit_code="pc")
    assert updated.unit_code == "pc"
    updated = storage.update_line_item(item.id, "work", 8, 120.0, "011", unit_code="")
    assert updated.unit_code is None  # empty string clears the unit


def test_line_item_without_unit_defaults_to_none(storage):
    p = storage.create_project("Demo")
    item = storage.add_line_item(p.id, "x", 1, 1.0, "011")
    assert item.unit_code is None


def test_line_item_unknown_unit_rejected(storage):
    """Assigning a unit code that is not configured fails validation."""
    p = storage.create_project("Demo")
    with pytest.raises(ValidationError):
        storage.add_line_item(p.id, "x", 1, 1.0, "011", unit_code="zzz")
    item = storage.add_line_item(p.id, "x", 1, 1.0, "011", unit_code="h")
    with pytest.raises(ValidationError):
        storage.update_line_item(item.id, "x", 1, 1.0, "011", unit_code="zzz")
    assert storage.line_items_for_project(p.id)[0].unit_code == "h"


