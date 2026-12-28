"""Tests for the exchange-rate dialog (Save/Cancel, sizing) and the panel totals."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QDialog

from pinke.dialogs import ExchangeRatesDialog
from ui_helpers import (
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


def _item_rows_by_description(detail):
    return {
        row.text(1): row
        for row in tree_items(detail.items_tree)
        if row.data(0, Qt.ItemDataRole.UserRole)[0] == "item"
    }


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
    assert emitted == [True]  # rates_changed fired exactly once
    # the open project view was refreshed: the "Grand total" column shows converted values
    assert detail.total_label.text() == "Total: 260.00 CHF"
    rows = _item_rows_by_description(detail)
    assert rows["eur item"].text(6) == "110.00 CHF"  # "Grand total" (project currency)
    assert rows["eur item"].text(4) == "100.00 €"  # "Local total" column
    assert rows["eur item"].text(5) == "EUR"


def test_exchange_rates_dialog_save_stores_and_closes(window):
    """Save validates, stores all edited rows, emits rates_changed once, closes."""
    project = _make_project_with_items(window)
    dialog = ExchangeRatesDialog(window.storage, window, project)
    emitted = []
    dialog.rates_changed.connect(lambda: emitted.append(True))
    dialog.table.item(0, 1).setText("1.10")
    dialog.table.item(1, 2).setText("0.90")
    dialog.accept()
    assert dialog.result() == QDialog.DialogCode.Accepted
    assert emitted == [True]
    assert dialog.error_label.text() == ""
    rates = {r.currency_code: r for r in window.storage.exchange_rates_for_project(project.id)}
    assert rates["EUR"].buy_price == 1.10
    assert rates["USD"].sell_price == 0.90
    dialog.deleteLater()


def test_exchange_rates_dialog_cancel_discards_all_changes(window):
    """Cancel discards staged edits: nothing is stored, no signal, dialog rejected."""
    project = _make_project_with_items(window)
    dialog = ExchangeRatesDialog(window.storage, window, project)
    emitted = []
    dialog.rates_changed.connect(lambda: emitted.append(True))
    dialog.table.item(0, 1).setText("1.10")
    dialog.table.item(1, 2).setText("0.90")
    dialog.reject()
    assert dialog.result() == QDialog.DialogCode.Rejected
    assert emitted == []
    rates = {r.currency_code: r for r in window.storage.exchange_rates_for_project(project.id)}
    assert rates["EUR"].buy_price == 1.0  # unchanged
    assert rates["USD"].sell_price == 1.0  # unchanged
    # a freshly opened dialog shows the stored values, not the discarded edits
    fresh = ExchangeRatesDialog(window.storage, window, project)
    assert fresh.table.item(0, 1).text() == "1"
    fresh.deleteLater()
    dialog.deleteLater()


def test_exchange_rates_dialog_invalid_save_stays_open_and_stores_nothing(window):
    """Save with an invalid rate shows the error, keeps the dialog open, stores nothing."""
    project = _make_project_with_items(window)
    dialog = ExchangeRatesDialog(window.storage, window, project)
    emitted = []
    dialog.rates_changed.connect(lambda: emitted.append(True))
    dialog.table.item(0, 1).setText("0")
    dialog.accept()
    assert dialog.result() != QDialog.DialogCode.Accepted  # still open
    assert "greater than zero" in dialog.error_label.text()
    assert emitted == []
    assert window.storage.exchange_rates_for_project(project.id)[0].buy_price == 1.0
    # fixing the value and saving again succeeds
    dialog.table.item(0, 1).setText("1.25")
    dialog.accept()
    assert dialog.result() == QDialog.DialogCode.Accepted
    assert window.storage.exchange_rates_for_project(project.id)[0].buy_price == 1.25
    dialog.deleteLater()


def test_line_item_panel_readonly_totals_follow_qty_price_and_currency(window):
    """The panel's computed Total cells are read-only and follow qty, price, currency."""
    project = _make_project_with_items(window)
    detail = open_project_tab(window, project)
    detail.add_item()
    panel = detail.panel
    # item currency == project currency (CHF): a single total column labeled "Total"
    assert (
        panel.alloc_table.horizontalHeaderItem(panel.TOTAL_LOCAL_COL).text() == "Total"
    )
    assert not panel.alloc_table.isColumnHidden(panel.TOTAL_LOCAL_COL)
    assert panel.alloc_table.isColumnHidden(panel.TOTAL_DEFAULT_COL)
    # the grand totals live in the table's last row
    local_total, default_total = panel.grand_total_cells()
    assert panel.alloc_table.item(panel.alloc_table.rowCount() - 1, panel.PHASE_COL).text() == "Grand total"
    assert local_total.text() == "0.00 CHF"  # no quantity yet
    assert default_total.text() == "0.00 CHF"
    panel.alloc_table.item(0, panel.QUANTITY_COL).setText("2")
    panel.price_input.setText("50")
    assert panel.alloc_table.item(0, panel.TOTAL_LOCAL_COL).text() == "100.00 CHF"
    assert panel.alloc_table.item(0, panel.TOTAL_DEFAULT_COL).text() == "100.00 CHF"
    local_total, default_total = panel.grand_total_cells()
    assert local_total.text() == "100.00 CHF"  # project currency
    assert default_total.text() == "100.00 CHF"
    # the computed cells are read-only
    assert not (
        panel.alloc_table.item(0, panel.TOTAL_LOCAL_COL).flags() & Qt.ItemFlag.ItemIsEditable
    )
    # switch to EUR (rate 1.0): "Local total" in EUR plus the converted "Total" in CHF
    panel.currency_combo.setCurrentIndex(panel.currency_combo.findData("EUR"))
    assert (
        panel.alloc_table.horizontalHeaderItem(panel.TOTAL_LOCAL_COL).text()
        == "Local total"
    )
    assert not panel.alloc_table.isColumnHidden(panel.TOTAL_LOCAL_COL)
    assert not panel.alloc_table.isColumnHidden(panel.TOTAL_DEFAULT_COL)
    assert panel.alloc_table.horizontalHeaderItem(panel.TOTAL_DEFAULT_COL).text() == "Total"
    assert panel.alloc_table.item(0, panel.TOTAL_LOCAL_COL).text() == "100.00 \u20ac"
    assert panel.alloc_table.item(0, panel.TOTAL_DEFAULT_COL).text() == "100.00 CHF"
    local_total, default_total = panel.grand_total_cells()
    assert local_total.text() == "100.00 \u20ac"
    assert default_total.text() == "100.00 CHF"
    # invalid price clears the row totals, the grand totals fall back to zero
    panel.price_input.setText("abc")
    assert panel.alloc_table.item(0, panel.TOTAL_LOCAL_COL).text() == ""
    local_total, _default_total = panel.grand_total_cells()
    assert local_total.text() == "0.00 \u20ac"


def test_line_item_panel_totals_update_when_rates_change(window):
    """After a rate change + refresh, an open panel's Total reflects the new rate."""
    project = _make_project_with_items(window)
    detail = open_project_tab(window, project)
    items = window.storage.line_items_for_project(project.id)
    eur_item = next(i for i in items if i.currency_code == "EUR")
    detail.panel.show_item(project, eur_item)
    panel = detail.panel
    _local, default_total = panel.grand_total_cells()
    assert default_total.text() == "100.00 CHF"  # rate 1.0
    window.storage.set_exchange_rate(project.id, "EUR", 1.10, 0.90)
    detail.refresh()  # what refresh_project_tabs does after the dialog's Save
    local_total, default_total = panel.grand_total_cells()
    assert local_total.text() == "100.00 \u20ac"
    assert default_total.text() == "110.00 CHF"
    assert panel.alloc_table.item(0, panel.TOTAL_DEFAULT_COL).text() == "110.00 CHF"


def test_line_item_panel_has_currency_field_defaulting_to_project(window):
    """The panel's currency picker defaults to the project's currency."""
    project = make_project(window)
    phase = window.storage.create_phase(project.id, "Planung")
    sub = window.storage.create_subproject(project.id, "Building")
    detail = open_project_tab(window, project)
    detail.add_item()
    panel = detail.panel
    assert panel.currency_label.text() == "Currency"
    assert panel.currency_combo.currentData() == "CHF"
    # pick EUR and save: the item is stored in EUR and a rate row appears
    index = panel.currency_combo.findData("EUR")
    panel.currency_combo.setCurrentIndex(index)
    panel.description_input.setText("foreign")
    # the allocation row needs both phase and subproject to count on save
    phase_cell = panel.alloc_table.item(0, panel.PHASE_COL)
    phase_cell.setText(phase.name)
    phase_cell.setData(Qt.ItemDataRole.UserRole, phase.id)
    sub_cell = panel.alloc_table.item(0, panel.SUBPROJECT_COL)
    sub_cell.setText(sub.name)
    sub_cell.setData(Qt.ItemDataRole.UserRole, sub.id)
    panel.alloc_table.item(0, panel.QUANTITY_COL).setText("1")
    panel.price_input.setText("100")
    panel._select_code("011")
    panel.save_button.click()
    item = window.storage.line_items_for_project(project.id)[0]
    assert item.currency_code == "EUR"
    assert [r.currency_code for r in window.storage.exchange_rates_for_project(project.id)] == ["EUR"]
    # edit mode shows the item's currency
    assert panel.currency_combo.currentData() == "EUR"


