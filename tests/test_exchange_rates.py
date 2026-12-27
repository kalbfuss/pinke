"""Tests for the per-project exchange-rate tab and the line-item currency field."""
from PySide6.QtCore import Qt

from ui_helpers import (
    action_texts,
    item_rows,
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


def test_toolbar_has_exchange_rates_action_only_on_detail_tab(window):
    """The Exchange rates tool appears on the project detail tab, not elsewhere."""
    assert "Exchange rates" not in action_texts(window)  # overview tab
    project = make_project(window)
    open_project_tab(window, project)
    assert action_texts(window).count("Exchange rates") == 1
    window.open_cbs_overview()
    assert "Exchange rates" not in action_texts(window)


def test_exchange_rates_tab_lists_only_used_foreign_currencies(window):
    """The tab opens via the toolbar and lists exactly the used currencies."""
    project = _make_project_with_items(window)
    detail = open_project_tab(window, project)
    trigger_action(window, "Exchange rates")
    screen = window._rate_tabs[project.id]
    assert window.tabs.currentWidget() is screen
    assert table_headers(screen.table) == ["Currency", "Buy price", "Sell price"]
    rows = [table_row(screen.table, r) for r in range(screen.table.rowCount())]
    assert [row[0] for row in rows] == ["EUR", "USD"]  # CHF is the primary currency
    assert rows[0][1:] == ["1", "1"]  # initial rates 1.0/1.0
    # the currency cells are read-only, the price cells editable
    assert not screen.table.item(0, 0).flags() & Qt.ItemFlag.ItemIsEditable
    assert screen.table.item(0, 1).flags() & Qt.ItemFlag.ItemIsEditable
    # reopening focuses the existing tab instead of duplicating it
    detail_tabs = window.tabs.count()
    trigger_action(window, "Exchange rates") if window.tabs.currentWidget() is detail else None
    window.tabs.setCurrentWidget(detail)
    trigger_action(window, "Exchange rates")
    assert window.tabs.count() == detail_tabs
    assert window._rate_tabs[project.id] is screen


def test_exchange_rates_tab_edit_saves_and_recomputes_totals(window, qapp):
    """Editing a buy price stores it and the project total uses the new rate."""
    project = _make_project_with_items(window)
    detail = open_project_tab(window, project)
    trigger_action(window, "Exchange rates")
    screen = window._rate_tabs[project.id]
    for _ in range(2):
        qapp.processEvents()

    screen.table.item(0, 1).setText("1.10")  # EUR buy price
    rate = window.storage.exchange_rates_for_project(project.id)[0]
    assert rate.currency_code == "EUR"
    assert rate.buy_price == 1.10
    detail.refresh()
    assert detail.total_label.text() == "Total: 260.00 CHF"  # 100 + 110 + 50

    # invalid input shows an error and reverts to the stored value
    screen.table.item(0, 1).setText("0")
    assert "greater than zero" in screen.error_label.text()
    assert screen.table.item(0, 1).text() == "1.1"  # reverted to the stored 1.10
    assert window.storage.exchange_rates_for_project(project.id)[0].buy_price == 1.10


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


def test_detail_tree_shows_item_and_default_totals(window, qapp):
    """Item rows show the total in the item's currency and in the project currency."""
    project = _make_project_with_items(window)
    window.storage.set_exchange_rate(project.id, "EUR", 1.10, 1.05)
    detail = open_project_tab(window, project)
    detail.refresh()
    for _ in range(2):
        qapp.processEvents()
    rows = {
        row.text(2): row for row in tree_items(detail.items_tree)
        if row.data(0, Qt.ItemDataRole.UserRole)[0] == "item"
    }
    eur_row = rows["eur item"]
    assert eur_row.text(4) == "100.00 €"  # unit price in EUR
    assert eur_row.text(5) == "100.00 €"  # total in the item's currency
    assert eur_row.text(6) == "EUR"
    assert eur_row.text(7) == "110.00 CHF"  # converted total in the project currency
    chf_row = rows["chf item"]
    assert chf_row.text(5) == "100.00 CHF"
    assert chf_row.text(6) == "CHF"
    assert chf_row.text(7) == "100.00 CHF"
    # aggregation happens exclusively in the default currency
    assert detail.total_label.text() == "Total: 260.00 CHF"


def test_rates_tab_closes_when_project_is_deleted(window, qapp):
    """Deleting the project closes its exchange-rate tab."""
    project = _make_project_with_items(window)
    open_project_tab(window, project)
    trigger_action(window, "Exchange rates")
    assert project.id in window._rate_tabs
    window.storage.delete_project(project.id)
    window._close_stale_tabs()
    for _ in range(2):
        qapp.processEvents()
    assert project.id not in window._rate_tabs
