"""Tests for the project detail tree: line items, code picker, currency."""
import pytest
from PySide6.QtCore import QLocale, QSettings, Qt
from PySide6.QtWidgets import (
    QAbstractItemDelegate,
    QAbstractItemView,
    QApplication,
    QComboBox,
    QHeaderView,
    QMessageBox,
    QTreeWidget,
)
from pinke.app import MainWindow
from pinke.ui_columns import ColumnWidths
from pinke.ui_tables import make_table
from ui_helpers import (
    confirm_dialog,
    project_total_text,
    trigger_action,
    tree_items,
    tree_headers,
    item_rows,
    select_item_row,
    make_project,
    open_project_tab,
    items_header,
    seeded_db_copy,
    restart_window,
    drag_handle,
    settle,
)


def grand_total_texts(panel):
    """The grand-total texts of the table's last row (local, project currency)."""
    local_cell, default_cell = panel.grand_total_cells()
    return (local_cell.text(), default_cell.text())


def set_alloc_qty(panel, qty, row=0):
    """Enter a quantity into an allocation-table row of the item panel."""
    panel.alloc_table.item(row, panel.QUANTITY_COL).setText(str(qty))
    QApplication.processEvents()  # run the deferred empty-row append



def _template_entries(window, project):
    template = window.storage.get_template(project.cbs_template_id)
    return window.storage.entries_for_template(template.id)


def _combo_codes(combo):
    return [combo.itemData(index) for index in range(combo.count())]


def _visible_columns(header):
    """The visible column indices of a header, in visual order."""
    return sorted(
        (c for c in range(header.count()) if not header.isSectionHidden(c)),
        key=lambda c: header.visualIndex(c),
    )


def _set_alloc_choice(panel, row, col, text, value):
    """Set a phase/subproject cell of the allocation table (text + id)."""
    cell = panel.alloc_table.item(row, col)
    cell.setText(text)
    cell.setData(Qt.ItemDataRole.UserRole, value)
    QApplication.processEvents()  # run the deferred empty-row append


def _pick_combo_cell_via_editor(panel, qapp, row, col, value):
    """Pick a combo-cell value through the real editor commit path of the view."""
    table = panel.alloc_table
    table.editItem(table.item(row, col))
    qapp.processEvents()
    combo = table.viewport().findChildren(QComboBox)[-1]
    combo.setCurrentIndex(combo.findData(value))
    table.commitData(combo)
    table.closeEditor(combo, QAbstractItemDelegate.EndEditHint.NoHint)
    qapp.processEvents()



def make_phase_sub(window, project):
    """Create one phase and one subproject on the project and return them."""
    return (
        window.storage.create_phase(project.id, "Planung"),
        window.storage.create_subproject(project.id, "Building"),
    )


def fill_complete_row(panel, phase, sub, qty="1", row=0):
    """Set phase, subproject and quantity of an allocation row (a complete row:
    both phase and subproject assigned, so the row survives Save)."""
    _set_alloc_choice(panel, row, panel.PHASE_COL, phase.name, phase.id)
    _set_alloc_choice(panel, row, panel.SUBPROJECT_COL, sub.name, sub.id)
    set_alloc_qty(panel, qty, row=row)


def test_detail_panel_code_picker_opens_at_first_level(window):
    """The picker's model shows only the template's first-level entries."""
    project = make_project(window)
    detail = open_project_tab(window, project)
    detail.add_item()
    combo = detail.panel.code_combo
    entries = _template_entries(window, project)
    roots = {e.code for e in entries if e.parent_id is None}
    assert set(_combo_codes(combo)) == roots  # first level only
    assert "01" not in _combo_codes(combo) and "011" not in _combo_codes(combo)
    # opening the dropdown installs the search field at the popup's top edge
    combo.showPopup()
    search = combo.popup_search()
    assert search is not None
    container = combo.view().parentWidget()
    assert search.parent() is container
    assert container.layout().indexOf(search) == 0  # top edge, above the list
    assert search.text() == ""  # cleared on open
    combo.hidePopup()
    # reopening the dropdown resets to the first level
    combo._level = next(e.id for e in entries if e.code == "01")
    combo._populate()
    combo.showPopup()
    combo.hidePopup()
    assert set(_combo_codes(combo)) == roots


def test_detail_selecting_row_opens_edit_panel(window):
    """Selecting a line-item row opens the panel prefilled with its values."""
    project = make_project(window)
    phase, sub = make_phase_sub(window, project)
    detail = open_project_tab(window, project)
    window.storage.add_line_item(project.id, "a", 2, 50.0, "011")
    detail.refresh()

    select_item_row(detail, 0)
    panel = detail.panel
    assert not panel.isHidden() and not panel.creating
    assert panel.item_id is not None
    assert panel.description_input.text() == "a"  # prefilled with the item's values
    assert panel.alloc_table.item(0, panel.QUANTITY_COL).text() == "2"  # legacy: one row
    assert panel.selected_code() == "011"

    panel.description_input.setText("edited")
    _set_alloc_choice(panel, 0, panel.PHASE_COL, phase.name, phase.id)
    _set_alloc_choice(panel, 0, panel.SUBPROJECT_COL, sub.name, sub.id)
    set_alloc_qty(panel, "1")
    panel.price_input.setText("99")
    panel.save_button.click()

    items = window.storage.line_items_for_project(project.id)
    assert len(items) == 1
    assert items[0].description == "edited"
    assert items[0].quantity == 1
    assert items[0].unit_price == 99.0
    assert project_total_text(detail) == "SFr. 99"
    assert item_rows(detail)[0].text(1) == "edited"


def test_detail_tree_numbers_duplicate_codes(window, monkeypatch):
    """Items sharing a code are numbered; selection/edit/delete follow rows."""
    confirm_dialog(monkeypatch, QMessageBox.Yes)
    project = make_project(window)
    phase, sub = make_phase_sub(window, project)
    detail = open_project_tab(window, project)
    window.storage.add_line_item(project.id, "ten", 10, 1.0, "011")
    window.storage.add_line_item(project.id, "two", 2, 1.0, "011")
    detail.refresh()

    # both items sit under entry 011, numbered in storage order
    rows = item_rows(detail)
    assert [row.text(0) for row in rows] == ["011.01", "011.02"]
    assert [row.text(1) for row in rows] == ["ten", "two"]

    items = window.storage.line_items_for_project(project.id)  # insertion order
    select_item_row(detail, 0)
    assert detail._selected_item_id == items[0].id

    # the panel edits the item of the selected row
    panel = detail.panel
    assert panel.description_input.text() == "ten"
    panel.description_input.setText("TEN")
    _set_alloc_choice(panel, 0, panel.PHASE_COL, phase.name, phase.id)
    _set_alloc_choice(panel, 0, panel.SUBPROJECT_COL, sub.name, sub.id)
    panel.save_button.click()
    descriptions = {
        i.description for i in window.storage.line_items_for_project(project.id)
    }
    assert descriptions == {"TEN", "two"}

    # toolbar Delete removes the selected row's item
    select_item_row(detail, 0)
    trigger_action(window, "Delete")
    remaining = [
        i.description for i in window.storage.line_items_for_project(project.id)
    ]
    assert remaining == ["two"]
    # one item left: the plain code returns
    assert [row.text(0) for row in item_rows(detail)] == ["011.01"]


def test_detail_panel_code_field_empty_for_new_items(window):
    """A new line item starts with an empty CBS code field; saving without a code fails."""
    project = make_project(window)
    phase, sub = make_phase_sub(window, project)
    detail = open_project_tab(window, project)
    detail.add_item()
    panel = detail.panel
    assert panel.selected_code() == ""
    assert panel.code_combo.lineEdit().text() == ""
    panel.description_input.setText("a")
    fill_complete_row(panel, phase, sub, "2")
    panel.price_input.setText("50")
    panel.save_button.click()  # no code picked
    assert window.storage.line_items_for_project(project.id) == []
    assert "must not be empty" in panel.error_label.text()
    # picking a code (here via the popup search) makes saving succeed
    panel.code_combo.showPopup()
    panel.code_combo.popup_search().setText("011")
    panel.code_combo.activated.emit(0)
    panel.code_combo.hidePopup()
    assert panel.selected_code() == "011"
    assert "011" in panel.code_combo.lineEdit().text()
    panel.save_button.click()
    assert len(window.storage.line_items_for_project(project.id)) == 1
    assert panel.error_label.text() == ""


def test_detail_tree_aggregates_higher_levels(window):
    """Entry rows aggregate their subtree; the aggregation survives refreshes."""
    project = make_project(window)
    detail = open_project_tab(window, project)
    window.storage.add_line_item(project.id, "a", 2, 50.0, "011")  # under 01
    window.storage.add_line_item(project.id, "b", 1, 10.0, "012")  # under 01
    detail.refresh()

    rows = tree_items(detail.items_tree)
    by_code = {}
    for row in rows:
        kind, key = row.data(0, Qt.ItemDataRole.UserRole)
        by_code.setdefault(key, row)
    # both leaves sit under 01, whose parent 0 aggregates everything
    # (entry rows aggregate in the "Grand total" column 6 only)
    assert by_code["01"].text(6) == "SFr. 110"  # 100.00 + 10.00
    assert by_code["0"].text(6) == "SFr. 110"
    assert by_code["011"].text(6) == "SFr. 100"
    assert by_code["012"].text(6) == "SFr. 10"
    # entry rows carry no Qty/Unit price/item-currency; the local total is "-"
    assert by_code["01"].text(2) == ""
    assert by_code["01"].text(3) == ""
    assert by_code["01"].text(4) == "-"
    assert by_code["01"].text(5) == ""

    window.storage.add_line_item(project.id, "c", 1, 1.0, "012")
    detail.refresh()
    rows = tree_items(detail.items_tree)
    by_code = {
        row.data(0, Qt.ItemDataRole.UserRole)[1]: row
        for row in rows
        if row.data(0, Qt.ItemDataRole.UserRole)[0] == "entry"
    }
    assert by_code["01"].text(6) == "SFr. 111"  # aggregation updated
    assert by_code["012"].text(6) == "SFr. 11"
    # the two items on 012 are numbered
    item_rows_012 = [
        row
        for row in rows
        if row.data(0, Qt.ItemDataRole.UserRole)[0] == "item"
        and row.text(0).startswith("012")
    ]
    assert [row.text(0) for row in item_rows_012] == ["012.01", "012.02"]


def test_detail_screen_amounts_follow_a_currency_change(window):
    """Changing the primary currency re-renders the detail tab's amounts."""
    project = make_project(window)
    window.storage.add_line_item(project.id, "a", 1, 10.0, "011")
    detail = open_project_tab(window, project)
    assert project_total_text(detail) == "SFr. 10"

    window.storage.update_project(
        project.id, project.name, project.cbs_template_id, currency_code="EUR"
    )
    detail.project = window.storage.get_project(project.id)
    detail.refresh()
    assert project_total_text(detail) == "10 €"


def test_detail_delete_acts_on_selected_row(window, monkeypatch):
    """Selecting a line-item row and pressing the toolbar Delete removes it after confirmation."""
    confirm_dialog(monkeypatch, QMessageBox.Yes)
    project = make_project(window)
    detail = open_project_tab(window, project)
    window.storage.add_line_item(project.id, "a", 2, 50.0, "011")
    window.storage.add_line_item(project.id, "b", 3, 10.5, "011")
    detail.refresh()

    select_item_row(detail, 0)
    assert detail._selected_item_id is not None

    trigger_action(window, "Delete")
    assert len(window.storage.line_items_for_project(project.id)) == 1
    assert project_total_text(detail) == "SFr. 32"
    assert detail._selected_item_id is None

    # Delete without a selection shows an error
    detail.delete_selected_item()
    assert "select" in detail.error_label.text()


def test_expand_to_level_reexpands_collapsed_project_root(window):
    """Regression: a manually collapsed project root is re-expanded by Expand-to-Level."""
    project = make_project(window)
    detail = open_project_tab(window, project)
    window.storage.add_line_item(project.id, "x", 2, 50.0, "011")
    detail.refresh()
    tree = detail.items_tree
    assert [row.text(0) for row in tree_items(tree)] == ["Project", "0", "01", "011", "011.01"]

    # the user collapses the project root manually: only the root row is visible
    tree.topLevelItem(0).setExpanded(False)
    assert [row.text(0) for row in tree_items(tree)] == ["Project"]

    # Expand to Level 3 re-expands the root and reveals the rows up to level 3
    detail.expand_to_level(3)
    assert tree.topLevelItem(0).isExpanded()
    assert [row.text(0) for row in tree_items(tree)] == ["Project", "0", "01"]

    # Level 1 still shows only the project root row
    detail.expand_to_level(1)
    assert [row.text(0) for row in tree_items(tree)] == ["Project"]


def test_detail_delete_cancel_keeps_item_selection_and_panel(window, monkeypatch):
    """Cancelling the confirmation keeps the line item, the selection, and the open panel."""
    confirm_dialog(monkeypatch, QMessageBox.Cancel)
    project = make_project(window)
    detail = open_project_tab(window, project)
    window.storage.add_line_item(project.id, "a", 2, 50.0, "011")
    detail.refresh()
    select_item_row(detail, 0)
    panel = detail.panel

    trigger_action(window, "Delete")  # toolbar path, cancelled
    assert len(window.storage.line_items_for_project(project.id)) == 1
    assert detail._selected_item_id is not None

    panel.delete_button.click()  # panel path, cancelled
    assert len(window.storage.line_items_for_project(project.id)) == 1
    assert not panel.isHidden()
    assert project_total_text(detail) == "SFr. 100"


def test_detail_add_item_invalid_input_adds_nothing(window):
    """Invalid panel input shows an error, keeps the panel open, adds nothing."""
    project = make_project(window)
    detail = open_project_tab(window, project)

    detail.add_item()
    panel = detail.panel
    panel.description_input.setText("bad")
    set_alloc_qty(panel, "0")
    panel.price_input.setText("1")
    panel.save_button.click()
    assert window.storage.line_items_for_project(project.id) == []
    assert len(item_rows(detail)) == 0
    assert project_total_text(detail) == "SFr. 0"
    assert "greater than zero" in panel.error_label.text()
    assert not panel.isHidden()  # the panel stays open on invalid input


def test_detail_screen_amounts_use_the_projects_currency(window):
    """The detail tab renders line items and total with the project currency."""
    project = make_project(window)
    window.storage.update_project(
        project.id, project.name, project.cbs_template_id, currency_code="USD"
    )
    window.storage.add_line_item(project.id, "a", 2, 50.0, "011")
    project = window.storage.get_project(project.id)
    detail = open_project_tab(window, project)
    detail.refresh()

    assert project_total_text(detail) == "$ 100"
    item_row = item_rows(detail)[0]
    assert item_row.text(3) == "$ 50"
    assert item_row.text(4) == "$ 100"


def test_detail_panel_allows_empty_description(window):
    """The Description field is optional; saving without it succeeds."""
    project = make_project(window)
    detail = open_project_tab(window, project)

    phase, sub = make_phase_sub(window, project)
    detail.add_item()
    panel = detail.panel
    fill_complete_row(panel, phase, sub, "2")
    panel.price_input.setText("50")
    panel._select_code("011")
    panel.save_button.click()
    items = window.storage.line_items_for_project(project.id)
    assert len(items) == 1
    assert items[0].description == ""
    assert panel.error_label.text() == ""


def test_detail_panel_code_picker_drills_down_on_click(window):
    """Clicking an entry with children opens the next level; a leaf selects its code."""
    project = make_project(window)
    detail = open_project_tab(window, project)
    detail.add_item()
    panel = detail.panel
    combo = panel.code_combo
    entries = _template_entries(window, project)
    id_of = {e.code: e.id for e in entries}

    combo.activated.emit(_combo_codes(combo).index("0"))  # root "0" has children
    codes = _combo_codes(combo)
    assert set(codes) == {e.code for e in entries if e.parent_id == id_of["0"]}
    assert "011" not in codes  # one level deeper only

    combo.activated.emit(codes.index("01"))  # "01" has children too
    codes = _combo_codes(combo)
    assert set(codes) == {e.code for e in entries if e.parent_id == id_of["01"]}
    assert "011" in codes

    combo.activated.emit(codes.index("011"))  # lowest-level entry: select its code
    assert panel.selected_code() == "011"


def test_detail_panel_legacy_code_must_be_reassigned(window):
    """A legacy item keeps its higher-level code until reassigned to a leaf."""
    from pinke.storage import LineItemRow

    project = make_project(window)
    phase, sub = make_phase_sub(window, project)
    detail = open_project_tab(window, project)
    item = window.storage.add_line_item(project.id, "a", 2, 50.0, "011")
    row = window.storage._session.get(LineItemRow, item.id)
    row.cbs_code = "01"
    window.storage._session.commit()
    detail.refresh()

    select_item_row(detail, 0)
    panel = detail.panel
    assert panel.selected_code() == "01"  # the legacy code stays selected
    # assign phase+subproject so the row counts; the legacy code is still rejected
    _set_alloc_choice(panel, 0, panel.PHASE_COL, phase.name, phase.id)
    _set_alloc_choice(panel, 0, panel.SUBPROJECT_COL, sub.name, sub.id)
    panel.save_button.click()  # unchanged: rejected by the leaf rule
    assert "lowest-level" in panel.error_label.text()
    assert window.storage.line_items_for_project(project.id)[0].cbs_code == "01"

    panel._select_code("011")
    panel.save_button.click()
    assert window.storage.line_items_for_project(project.id)[0].cbs_code == "011"
    assert panel.error_label.text() == ""


def test_detail_header_shows_only_the_project_title(window):
    """The detail header holds only the project title: no template name, no total line."""
    project = make_project(window)
    detail = open_project_tab(window, project)
    header = detail.layout().itemAt(0).layout()
    assert header.count() == 1
    assert header.itemAt(0).widget() is detail.title_label
    assert detail.title_label.text() == "Demo"


def test_detail_panel_code_field_shows_existing_items_code(window):
    """Opening the panel for an existing item shows its CBS code in the field."""
    project = make_project(window)
    detail = open_project_tab(window, project)
    window.storage.add_line_item(project.id, "a", 2, 50.0, "011")
    detail.refresh()
    select_item_row(detail, 0)
    panel = detail.panel
    assert panel.selected_code() == "011"
    # the field displays the code although the model shows the first level
    assert "011" in panel.code_combo.lineEdit().text()
    assert "Land acquisition" in panel.code_combo.lineEdit().text()
    assert panel.code_combo.currentIndex() == -1  # not part of the shown level
    # opening and closing the dropdown keeps the field text
    panel.code_combo.showPopup()
    panel.code_combo.hidePopup()
    assert "011" in panel.code_combo.lineEdit().text()
    assert panel.selected_code() == "011"


def test_detail_add_item_via_panel(window):
    """Add item opens the panel in create mode; Save adds the line item."""
    project = make_project(window)
    phase, sub = make_phase_sub(window, project)
    detail = open_project_tab(window, project)
    assert detail.title_label.text() == "Demo"
    assert project_total_text(detail) == "SFr. 0"

    trigger_action(window, "Add item")
    panel = detail.panel
    assert not panel.isHidden() and panel.creating
    panel.description_input.setText("a")
    fill_complete_row(panel, phase, sub, "2")
    panel.price_input.setText("50")
    panel._select_code("011")
    panel.save_button.click()
    assert project_total_text(detail) == "SFr. 100"
    assert len(item_rows(detail)) == 1
    assert item_rows(detail)[0].text(1) == "a"  # text in the Description column
    assert not panel.creating  # switches to edit mode after saving

    trigger_action(window, "Add item")
    panel.description_input.setText("b")
    fill_complete_row(panel, phase, sub, "3")
    panel.price_input.setText("10.5")
    panel._select_code("011")
    panel.save_button.click()
    assert project_total_text(detail) == "SFr. 132"
    assert len(item_rows(detail)) == 2


def test_detail_panel_delete_removes_item(window, monkeypatch):
    """Delete in the panel removes the line item after confirmation and hides the panel."""
    confirm_dialog(monkeypatch, QMessageBox.Yes)
    project = make_project(window)
    detail = open_project_tab(window, project)
    window.storage.add_line_item(project.id, "a", 2, 50.0, "011")
    detail.refresh()

    select_item_row(detail, 0)
    panel = detail.panel
    panel.delete_button.click()
    assert window.storage.line_items_for_project(project.id) == []
    assert panel.isHidden()
    assert project_total_text(detail) == "SFr. 0"


def test_detail_panel_code_picker_search_filters_by_code_and_description(window):
    """The search field filters candidate lowest-level entries by code/description."""
    from pinke.cbs import leaf_entry_codes

    project = make_project(window)
    detail = open_project_tab(window, project)
    detail.add_item()
    panel = detail.panel
    combo = panel.code_combo
    entries = _template_entries(window, project)
    leaves = leaf_entry_codes(entries)

    combo.showPopup()
    search = combo.popup_search()
    search.setText("011")  # by code
    assert _combo_codes(combo) == ["011"]

    search.setText("land acquisition")  # by description (English title)
    assert "011" in _combo_codes(combo)
    texts = [combo.itemText(i) for i in range(combo.count())]
    assert any("Land acquisition" in text for text in texts)
    # only lowest-level entries are candidates
    assert set(_combo_codes(combo)) <= leaves

    search.setText("land")  # ancestor description ("Land parcel") matches, too
    assert "011" in _combo_codes(combo)  # via own title "Land acquisition"
    assert set(_combo_codes(combo)) <= leaves

    search.clear()  # clearing restores the level view
    roots = {e.code for e in entries if e.parent_id is None}
    assert set(_combo_codes(combo)) == roots
    combo.hidePopup()


def test_detail_line_items_rendered_as_tree(window):
    """Line items appear as child rows of their CBS entry in a tree widget."""
    project = make_project(window)
    detail = open_project_tab(window, project)
    window.storage.add_line_item(project.id, "a", 2, 50.0, "011")
    detail.refresh()

    tree = detail.items_tree
    assert isinstance(tree, QTreeWidget)
    assert tree.selectionBehavior() == QAbstractItemView.SelectRows
    assert tree_headers(tree) == [
        "CBS code",
        "Description",
        "Qty",
        "Unit price",
        "Local total",
        "Currency",
        "Grand total",
    ]
    # hierarchy Project -> 0 -> 01 -> 011 (entry) -> item row, all expanded
    rows = tree_items(tree)
    assert [row.text(0) for row in rows] == ["Project", "0", "01", "011", "011.01"]
    project_row = rows[0]
    assert project_row.data(0, Qt.ItemDataRole.UserRole) == ("project", project.id)
    assert project_row.text(6) == "SFr. 100"  # project total on the root row
    entry_row = rows[3]
    assert entry_row.text(1) == "Land acquisition"  # the CBS entry's title
    # entry rows aggregate exclusively in the "Grand total" column (column 6)
    assert entry_row.text(4) == "-"  # no local-currency total on entry rows
    assert entry_row.text(5) == ""
    assert entry_row.text(6) == "SFr. 100"  # aggregated subtree total
    item_row = rows[4]
    assert item_row.text(0) == "011.01"  # a single item is numbered 01
    assert item_row.text(1) == "a"  # the item's text in the Description column
    assert item_row.text(2) == "2"
    assert item_row.text(3) == "SFr. 50"
    assert item_row.text(4) == "SFr. 100"  # total in the item's currency
    assert item_row.text(5) == "CHF"  # the item's currency
    assert item_row.text(6) == "SFr. 100"  # converted total ("Grand total" column)
