"""Tests for the exchange-rate dialog and the line-item currency field."""
from PySide6.QtCore import Qt

from pinke.dialogs import ExchangeRatesDialog
from ui_helpers import (
    action_texts,
    fake_dialog_exec,
    make_project,
    open_project_tab,
    table_headers,
    table_row,
    tree_items,
    trigger_action,
)


def _make_project_with_items(window, name="Demo"):
    """A CHF project with one CHF item, one EUR item, one USD item."""
    project = make_project(window, name)
    window.storage.add_line_item(project.id, "chf item", 1, 100.0, "011")
    window.storage.add_line_item(project.id, "eur item", 1, 100.0, "012", currency_code="EUR")
    window.storage.add_line_item(project.id, "usd item", 1, 50.0, "013", currency_code="USD")
    return project


def _item_rows_by_details(detail):
    return {
        row.text(2): row
        for row in tree_items(detail.items_tree)
        if row.data(0, Qt.ItemDataRole.UserRole)[0] == "item"
    }


def test_toolbar_has_exchange_rates_action_only_on_detail_tab(window):
    """The Exchange rates tool appears on the project detail tab, not elsewhere."""
    assert "Exchange rates" not in action_texts(window)  # overview tab
    project = make_project(window)
    open_project_tab(window, project)
    assert action_texts(window).count("Exchange rates") == 1
    window.open_cbs_overview()
    assert "Exchange rates" not in action_texts(window)


def test_exchange_rates_action_opens_dialog_not_tab(window, monkeypatch):
    """The Exchange rates tool opens a modal dialog listing the used currencies."""
    project = _make_project_with_items(window)
    open_project_tab(window, project)
    tabs_before = window.tabs.count()

    def fill(dialog):
        assert dialog.windowTitle() == "Exchange rates"
        assert table_headers(dialog.table) == ["Currency", "Buy price", "Sell price"]
        rows = [table_row(dialog.table, r) for r in range(dialog.table.rowCount())]
        assert [row[0] for row in rows] == ["EUR", "USD"]  # only used foreign currencies
        assert rows[0][1:] == ["1", "1"]  # initial rates 1.0/1.0
        # currency cells read-only, price cells editable
        assert not dialog.table.item(0, 0).flags() & Qt.ItemFlag.ItemIsEditable
        assert dialog.table.item(0, 1).flags() & Qt.ItemFlag.ItemIsEditable

    fake_dialog_exec(monkeypatch, ExchangeRatesDialog, fill)
    trigger_action(window, "Exchange rates")
    assert window.tabs.count() == tabs_before  # no tab was opened


def test_exchange_rates_dialog_edit_saves_and_updates_total_column(window, monkeypatch):
    """Editing a buy price stores it and the open project view's Total updates."""
    project = _make_project_with_items(window)
    detail = open_project_tab(window, project)
    detail.refresh()
    assert detail.total_label.text() == "Total: 250.00 CHF"  # rates 1.0

    emitted = []

    def fill(dialog):
        dialog.rates_changed.connect(lambda: emitted.append(True))
        dialog.table.item(0, 1).setText("1.10")  # EUR buy price

    fake_dialog_exec(monkeypatch, ExchangeRatesDialog, fill)
    trigger_action(window, "Exchange rates")

    rate = window.storage.exchange_rates_for_project(project.id)[0]
    assert rate.currency_code == "EUR"
    assert rate.buy_price == 1.10
    assert emitted  # rates_changed fired
    # the open project view was refreshed: the Total column shows converted values
    assert detail.total_label.text() == "Total: 260.00 CHF"
    rows = _item_rows_by_details(detail)
    assert rows["eur item"].text(7) == "110.00 CHF"  # "Total" (project currency)
    assert rows["eur item"].text(5) == "100.00 €"  # "Total in local currency"
    assert rows["eur item"].text(6) == "EUR"


def test_exchange_rates_dialog_invalid_input_reverts(window):
    """A non-positive rate shows an error in the dialog and is not stored."""
    project = _make_project_with_items(window)
    dialog = ExchangeRatesDialog(window.storage, window, project)
    dialog.table.item(0, 1).setText("0")
    assert "greater than zero" in dialog.error_label.text()
    assert dialog.table.item(0, 1).text() == "1"  # reverted to the stored 1.0
    assert window.storage.exchange_rates_for_project(project.id)[0].buy_price == 1.0
    dialog.deleteLater()


def test_line_item_panel_has_currency_field_defaulting_to_project(window):
    """The panel's currency picker defaults to the project's currency."""
    project = make_project(window)
    detail = open_project_tab(window, project)
    detail.add_item()
    panel = detail.panel
    assert panel.currency_label.text() == "Currency"
    assert panel.currency_combo.currentData() == "CHF"
    # pick EUR and save: the item is stored in EUR and a rate row appears
    index = panel.currency_combo.findData("EUR")
    panel.currency_combo.setCurrentIndex(index)
    panel.details_input.setText("foreign")
    panel.qty_input.setText("1")
    panel.price_input.setText("100")
    panel.save_button.click()
    item = window.storage.line_items_for_project(project.id)[0]
    assert item.currency_code == "EUR"
    assert [r.currency_code for r in window.storage.exchange_rates_for_project(project.id)] == ["EUR"]
    # edit mode shows the item's currency
    assert panel.currency_combo.currentData() == "EUR"


def test_items_columns_default_visibility(window):
    """By default Qty, Unit price, and Total in local currency are hidden; Total is shown."""
    project = make_project(window)
    detail = open_project_tab(window, project)
    header = detail.items_tree.header()
    assert not header.isSectionHidden(0)  # CBS code (locked)
    assert header.isSectionHidden(3)  # Qty
    assert header.isSectionHidden(4)  # Unit price
    assert header.isSectionHidden(5)  # Total in local currency
    assert not header.isSectionHidden(7)  # Total (project currency)
