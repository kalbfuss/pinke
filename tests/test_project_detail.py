"""Tests for the project detail screen: line items, CBS hierarchy, item panel, item columns."""
import pytest
from PySide6.QtCore import QLocale, QSettings, Qt
from PySide6.QtGui import QPalette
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
)


def grand_total_texts(panel):
    """The grand-total texts of the table's last row (local, project currency)."""
    local_cell, default_cell = panel.grand_total_cells()
    return (local_cell.text(), default_cell.text())


def set_alloc_qty(panel, qty, row=0):
    """Enter a quantity into an allocation-table row of the item panel."""
    panel.alloc_table.item(row, panel.QUANTITY_COL).setText(str(qty))
    QApplication.processEvents()  # run the deferred empty-row append


def test_detail_header_shows_only_the_project_title(window):
    """The detail header holds only the project title: no template name, no total line."""
    project = make_project(window)
    detail = open_project_tab(window, project)
    header = detail.layout().itemAt(0).layout()
    assert header.count() == 1
    assert header.itemAt(0).widget() is detail.title_label
    assert detail.title_label.text() == "Demo"


def test_detail_add_item_via_panel(window):
    """Add item opens the panel in create mode; Save adds the line item."""
    project = make_project(window)
    phase, sub = make_phase_sub(window, project)
    detail = open_project_tab(window, project)
    assert detail.title_label.text() == "Demo"
    assert project_total_text(detail) == "0 CHF"

    trigger_action(window, "Add item")
    panel = detail.panel
    assert not panel.isHidden() and panel.creating
    panel.description_input.setText("a")
    fill_complete_row(panel, phase, sub, "2")
    panel.price_input.setText("50")
    panel._select_code("011")
    panel.save_button.click()
    assert project_total_text(detail) == "100 CHF"
    assert len(item_rows(detail)) == 1
    assert item_rows(detail)[0].text(1) == "a"  # text in the Description column
    assert not panel.creating  # switches to edit mode after saving

    trigger_action(window, "Add item")
    panel.description_input.setText("b")
    fill_complete_row(panel, phase, sub, "3")
    panel.price_input.setText("10.5")
    panel._select_code("011")
    panel.save_button.click()
    assert project_total_text(detail) == "132 CHF"
    assert len(item_rows(detail)) == 2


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
    assert project_total_text(detail) == "0 CHF"
    assert "greater than zero" in panel.error_label.text()
    assert not panel.isHidden()  # the panel stays open on invalid input


def test_detail_panel_new_item_starts_with_one_empty_alloc_row(window):
    """A new line item starts with one empty allocation row; totals follow qty x price."""
    project = make_project(window)
    detail = open_project_tab(window, project)
    detail.add_item()
    panel = detail.panel
    # one empty data row + the grand-total row
    assert panel.alloc_table.rowCount() == 2
    assert panel.alloc_table.item(0, panel.QUANTITY_COL).text() == ""
    assert panel.alloc_table.item(1, panel.PHASE_COL).text() == "Grand total"
    assert grand_total_texts(panel) == ("0 CHF", "0 CHF")  # no quantity yet
    panel.price_input.setText("50")
    # still no quantity: the row totals stay empty
    assert panel.alloc_table.item(0, panel.TOTAL_LOCAL_COL).text() == ""
    assert grand_total_texts(panel)[0] == "0 CHF"
    set_alloc_qty(panel, "2")  # fills the row, inserts a new empty row before the totals
    assert panel.alloc_table.rowCount() == 3
    assert panel.alloc_table.item(0, panel.TOTAL_LOCAL_COL).text() == "100 CHF"
    assert panel.alloc_table.item(0, panel.TOTAL_DEFAULT_COL).text() == "100 CHF"
    assert grand_total_texts(panel) == ("100 CHF", "100 CHF")


def test_detail_panel_notes_roundtrip(window):
    """Notes entered in the panel are stored and shown again in edit mode."""
    project = make_project(window)
    phase, sub = make_phase_sub(window, project)
    detail = open_project_tab(window, project)
    detail.add_item()
    panel = detail.panel
    assert panel.notes_edit.toPlainText() == ""  # empty for a new item
    panel.description_input.setText("a")
    fill_complete_row(panel, phase, sub, "1")
    panel.price_input.setText("50")
    panel.notes_edit.setPlainText("call the supplier")
    panel._select_code("011")
    panel.save_button.click()
    item = window.storage.line_items_for_project(project.id)[0]
    assert item.notes == "call the supplier"
    assert not panel.creating  # edit mode after save
    assert panel.notes_edit.toPlainText() == "call the supplier"
    # reopening the item fills the notes field from storage
    panel.show_item(project, item)
    assert panel.notes_edit.toPlainText() == "call the supplier"
    # editing the notes and saving updates storage
    panel.notes_edit.setPlainText("updated note")
    panel.save_button.click()
    assert window.storage.line_items_for_project(project.id)[0].notes == "updated note"


@pytest.mark.slow
def test_item_notes_height_persists_across_restarts(tmp_path, qtbot, qapp):
    """A user-adjusted Notes height in the item panel is saved and restored."""
    settings = QSettings(str(tmp_path / "settings.ini"), QSettings.IniFormat)
    win = MainWindow(str(seeded_db_copy(tmp_path, "app.db")), settings=settings)
    qtbot.addWidget(win)
    project = make_project(win)
    detail = open_project_tab(win, project)
    win.show()
    for _ in range(3):
        qapp.processEvents()
    detail.add_item()
    panel = detail.panel
    panel.show()
    for _ in range(3):
        qapp.processEvents()
    before = panel.notes.height()
    drag_handle(qapp, panel.notes.handle, 60)  # same effect as a user drag
    saved = int(str(settings.value("itemPanel/notesHeight")))
    assert saved > before + 30
    assert panel.notes.height() == saved
    win2 = restart_window(win, qtbot)
    detail2 = open_project_tab(win2, win2.storage.list_projects()[0])
    detail2.add_item()
    win2.show()
    for _ in range(3):
        qapp.processEvents()
    # the push-mode field applies the saved height at construction already
    assert abs(detail2.panel.notes.height() - saved) <= 4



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
    assert project_row.text(6) == "100 CHF"  # project total on the root row
    entry_row = rows[3]
    assert entry_row.text(1) == "Land acquisition"  # the CBS entry's title
    # entry rows aggregate exclusively in the "Grand total" column (column 6)
    assert entry_row.text(4) == "-"  # no local-currency total on entry rows
    assert entry_row.text(5) == ""
    assert entry_row.text(6) == "100 CHF"  # aggregated subtree total
    item_row = rows[4]
    assert item_row.text(0) == "011.01"  # a single item is numbered 01
    assert item_row.text(1) == "a"  # the item's text in the Description column
    assert item_row.text(2) == "2"
    assert item_row.text(3) == "50 CHF"
    assert item_row.text(4) == "100 CHF"  # total in the item's currency
    assert item_row.text(5) == "CHF"  # the item's currency
    assert item_row.text(6) == "100 CHF"  # converted total ("Grand total" column)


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


def _confirm_deletion(monkeypatch, answer):
    """Patch the delete-confirmation dialog to answer Yes or Cancel."""
    monkeypatch.setattr(
        QMessageBox, "question", staticmethod(lambda *a, **k: answer)
    )


def test_detail_delete_acts_on_selected_row(window, monkeypatch):
    """Selecting a line-item row and pressing the toolbar Delete removes it after confirmation."""
    _confirm_deletion(monkeypatch, QMessageBox.Yes)
    project = make_project(window)
    detail = open_project_tab(window, project)
    window.storage.add_line_item(project.id, "a", 2, 50.0, "011")
    window.storage.add_line_item(project.id, "b", 3, 10.5, "011")
    detail.refresh()

    select_item_row(detail, 0)
    assert detail._selected_item_id is not None

    trigger_action(window, "Delete")
    assert len(window.storage.line_items_for_project(project.id)) == 1
    assert project_total_text(detail) == "32 CHF"
    assert detail._selected_item_id is None

    # Delete without a selection shows an error
    detail.delete_selected_item()
    assert "select" in detail.error_label.text()


def test_detail_delete_cancel_keeps_item_selection_and_panel(window, monkeypatch):
    """Cancelling the confirmation keeps the line item, the selection, and the open panel."""
    _confirm_deletion(monkeypatch, QMessageBox.Cancel)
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
    assert project_total_text(detail) == "100 CHF"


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
    assert project_total_text(detail) == "99 CHF"
    assert item_rows(detail)[0].text(1) == "edited"


def test_detail_panel_delete_removes_item(window, monkeypatch):
    """Delete in the panel removes the line item after confirmation and hides the panel."""
    _confirm_deletion(monkeypatch, QMessageBox.Yes)
    project = make_project(window)
    detail = open_project_tab(window, project)
    window.storage.add_line_item(project.id, "a", 2, 50.0, "011")
    detail.refresh()

    select_item_row(detail, 0)
    panel = detail.panel
    panel.delete_button.click()
    assert window.storage.line_items_for_project(project.id) == []
    assert panel.isHidden()
    assert project_total_text(detail) == "0 CHF"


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


def test_detail_tree_numbers_duplicate_codes(window, monkeypatch):
    """Items sharing a code are numbered; selection/edit/delete follow rows."""
    _confirm_deletion(monkeypatch, QMessageBox.Yes)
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
    assert by_code["01"].text(6) == "110 CHF"  # 100.00 + 10.00
    assert by_code["0"].text(6) == "110 CHF"
    assert by_code["011"].text(6) == "100 CHF"
    assert by_code["012"].text(6) == "10 CHF"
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
    assert by_code["01"].text(6) == "111 CHF"  # aggregation updated
    assert by_code["012"].text(6) == "11 CHF"
    # the two items on 012 are numbered
    item_rows_012 = [
        row
        for row in rows
        if row.data(0, Qt.ItemDataRole.UserRole)[0] == "item"
        and row.text(0).startswith("012")
    ]
    assert [row.text(0) for row in item_rows_012] == ["012.01", "012.02"]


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


def _template_entries(window, project):
    template = window.storage.get_template(project.cbs_template_id)
    return window.storage.entries_for_template(template.id)


def _combo_codes(combo):
    return [combo.itemData(index) for index in range(combo.count())]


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

    assert project_total_text(detail) == "$100"
    item_row = item_rows(detail)[0]
    assert item_row.text(3) == "$50"
    assert item_row.text(4) == "$100"


def test_detail_screen_amounts_follow_a_currency_change(window):
    """Changing the primary currency re-renders the detail tab's amounts."""
    project = make_project(window)
    window.storage.add_line_item(project.id, "a", 1, 10.0, "011")
    detail = open_project_tab(window, project)
    assert project_total_text(detail) == "10 CHF"

    window.storage.update_project(
        project.id, project.name, project.cbs_template_id, currency_code="EUR"
    )
    detail.project = window.storage.get_project(project.id)
    detail.refresh()
    assert project_total_text(detail) == "10 €"


def test_items_columns_menu_applies_and_persists(tmp_path, qtbot, qapp):
    """The gear button opens a popup menu under the icon: unchecking a column
    hides it and stores the configuration (surviving a restart); the CBS code
    entry stays checked; the "Local total" and the group columns are not listed
    in the menu, and the stored order still contains every column key."""
    settings = QSettings(str(tmp_path / "settings.ini"), QSettings.IniFormat)
    win = MainWindow(str(seeded_db_copy(tmp_path, "app.db")), settings=settings)
    qtbot.addWidget(win)
    project = make_project(win)
    detail = open_project_tab(win, project)

    detail.column_config.button.click()
    qapp.processEvents()
    menu = detail.column_config._columns_menu
    assert menu is not None and menu.isVisible()
    labels = [menu.list.item(row).text() for row in range(menu.list.count())]
    assert labels == [
        "CBS code",
        "Description",
        "Qty",
        "Unit price",
        "Currency",
    ]
    assert "Local total" not in labels  # filtered out of the possible columns
    assert "Grand total" not in labels  # group columns not configurable here
    header = items_header(detail)
    assert header.isSectionHidden(4)  # the "Local total" column stays hidden

    items = {
        menu.list.item(row).text(): menu.list.item(row)
        for row in range(menu.list.count())
    }
    code_item = items["CBS code"]
    assert code_item.checkState() == Qt.Checked
    code_item.setCheckState(Qt.Unchecked)
    assert code_item.checkState() == Qt.Checked  # the locked column stays checked
    items["Currency"].setCheckState(Qt.Unchecked)
    qapp.processEvents()

    assert header.isSectionHidden(5)  # Currency hidden
    assert not header.isSectionHidden(1)  # Description shown
    assert settings.value("columns/project-itemsVisible") == (
        "code,description"
    )
    # the order is stored too, and the filtered "Local total" keeps its place
    assert settings.value("columns/project-itemsOrder") == (
        "code,description,qty,price,total,currency"
    )
    win2 = restart_window(win, qtbot)
    detail2 = open_project_tab(win2, win2.storage.list_projects()[0])
    header2 = items_header(detail2)
    assert header2.isSectionHidden(5)
    assert not header2.isSectionHidden(1)
    assert header2.isSectionHidden(4)  # "Local total" still hidden after restart


def test_items_columns_menu_has_no_drag_reorder(window, qapp):
    """The columns menu offers no drag'n'drop reordering: the list is not in
    a drag mode and no entry is draggable, so the entries keep their order;
    the column order changes only via the header sections (covered by the
    order-persistence test) and is stored with all column keys."""
    project = make_project(window)
    detail = open_project_tab(window, project)
    detail.column_config.button.click()
    qapp.processEvents()
    menu = detail.column_config._columns_menu
    assert menu.list.dragDropMode() == QAbstractItemView.DragDropMode.NoDragDrop
    for row in range(menu.list.count()):
        assert not menu.list.item(row).flags() & Qt.ItemFlag.ItemIsDragEnabled
    # the menu reports the full persisted order, including the filtered key
    assert menu.ordered_keys() == [
        "code",
        "description",
        "qty",
        "price",
        "total",
        "currency",
    ]
    # a check toggle stores visibility and order together
    menu.list.item(0).setCheckState(Qt.Checked)  # locked: no change, no apply
    item = next(
        menu.list.item(row)
        for row in range(menu.list.count())
        if menu.list.item(row).text() == "Qty"
    )
    item.setCheckState(Qt.CheckState.Checked)
    qapp.processEvents()
    assert window.settings.value("columns/project-itemsVisible") == (
        "code,description,qty,currency"
    )
    assert window.settings.value("columns/project-itemsOrder") == (
        "code,description,qty,price,total,currency"
    )


def test_items_columns_menu_fits_content_with_margin_and_dialog_gray(window, qapp):
    """The columns menu sizes itself automatically to its content (no fixed
    220 px minimum, all rows fit without a scrollbar) with a sufficient
    margin around the list, and its background is the same gray as the other
    dialogs (the application palette's Window color)."""
    project = make_project(window)
    detail = open_project_tab(window, project)
    detail.column_config.button.click()
    qapp.processEvents()
    menu = detail.column_config._columns_menu
    assert menu.isVisible()
    gray = QApplication.palette().color(QPalette.ColorRole.Window).name()
    assert f"QMenu {{ background-color: {gray}; }}" in menu.styleSheet()
    assert f"QListWidget {{ background-color: {gray}; }}" in menu.styleSheet()
    # content-fitted: the list is as wide as the widest entry, not 220 px
    assert menu.list.width() < 220
    assert menu.list.verticalScrollBar().maximum() == 0  # all rows fit
    # sufficient margin: the menu wraps the list with the menu margin, no more
    margin = 2 * menu.MENU_MARGIN
    assert 0 < menu.width() - menu.list.width() <= margin + 4
    assert 0 < menu.height() - menu.list.height() <= margin + 4


@pytest.mark.slow
def test_items_column_order_persists_across_restarts(tmp_path, qtbot, qapp):
    """A dragged items-column order is restored; CBS code stays first."""
    settings = QSettings(str(tmp_path / "settings.ini"), QSettings.IniFormat)
    win = MainWindow(str(seeded_db_copy(tmp_path, "app.db")), settings=settings)
    qtbot.addWidget(win)
    project = make_project(win)
    detail = open_project_tab(win, project)
    win.show()
    qapp.processEvents()
    header = items_header(detail)
    header.moveSection(header.visualIndex(4), 1)  # "Local total" column to visual position 1
    qapp.processEvents()
    assert header.visualIndex(0) == 0  # CBS code still first
    assert win.settings.value("columns/project-itemsOrder") == (
        "code,total,description,qty,price,currency"
    )
    win2 = restart_window(win, qtbot)
    detail2 = open_project_tab(win2, win2.storage.list_projects()[0])
    header2 = items_header(detail2)
    assert header2.visualIndex(4) == 1  # "Local total" still second
    assert header2.visualIndex(0) == 0  # CBS code still first


def _visible_columns(header):
    """The visible column indices of a header, in visual order."""
    return sorted(
        (c for c in range(header.count()) if not header.isSectionHidden(c)),
        key=lambda c: header.visualIndex(c),
    )


def _settle(qapp, rounds=3):
    """Process events so the debounced column-layout passes run."""
    for _ in range(rounds):
        qapp.processEvents()


def test_items_tree_columns_fit_content_in_a_wide_window(window, qapp):
    """In a wide window the items tree does not stretch its last column to
    fill the width: every visible column is exactly as wide as its content
    (header label plus cell texts) needs."""
    project = make_project(window)
    window.storage.add_line_item(project.id, "a", 2, 50.0, "011")
    detail = open_project_tab(window, project)
    window.show()
    window.resize(1600, 900)
    _settle(qapp)
    header = items_header(detail)
    widths = detail.column_widths
    assert header.sectionResizeMode(0) == QHeaderView.Interactive
    visible = _visible_columns(header)
    assert len(visible) > 1
    for column in visible:
        assert header.sectionSize(column) == widths._minimum(column)
    # the content-fitted columns leave unused space at the right
    used = sum(header.sectionSize(c) for c in visible)
    assert used < header.width()


def test_items_tree_column_grows_with_long_content(window, qapp):
    """A longer line-item description widens the Description column so the
    text is fully shown; the width follows the content automatically."""
    project = make_project(window)
    window.storage.add_line_item(project.id, "short", 1, 10.0, "011")
    detail = open_project_tab(window, project)
    window.show()
    _settle(qapp)
    header = items_header(detail)
    widths = detail.column_widths
    description = 1  # the "Description" column
    before = header.sectionSize(description)
    assert before == widths._minimum(description)
    long_text = "A very long line item description that needs much more room"
    window.storage.add_line_item(project.id, long_text, 1, 20.0, "011")
    detail.refresh()
    _settle(qapp)
    after = header.sectionSize(description)
    assert after == widths._minimum(description)
    assert after > before


def test_items_tree_drag_resizes_clamps_and_persists(window, qapp):
    """Dragging a column boundary of the items tree (any column, including
    the last) applies the dragged width — it does not snap back — clamps at
    the content minimum (never narrower than the content), and persists the
    registry columns under columns/project-items."""
    project = make_project(window)
    window.storage.add_line_item(project.id, "a", 2, 50.0, "011")
    detail = open_project_tab(window, project)
    window.show()
    _settle(qapp)
    header = items_header(detail)
    widths = detail.column_widths
    visible = _visible_columns(header)
    for column in (visible[1], visible[-1]):  # a middle and the last column
        minimum = widths._minimum(column)
        header.resizeSection(column, minimum + 200)  # simulate a user drag
        _settle(qapp)
        assert header.sectionSize(column) == minimum + 200  # applied, no snap-back
        header.resizeSection(column, 1)  # drag far below the content minimum
        _settle(qapp)
        assert header.sectionSize(column) == minimum  # clamped at the minimum
        header.resizeSection(column, minimum + 200)
        _settle(qapp)
    saved = str(window.settings.value("columns/project-items"))
    assert "description:" in saved  # registry columns persisted by key


def test_items_tree_dragged_width_survives_restart(tmp_path, qtbot, qapp):
    """A column width dragged in the items tree is restored after a restart."""
    settings = QSettings(str(tmp_path / "settings.ini"), QSettings.IniFormat)
    win = MainWindow(str(seeded_db_copy(tmp_path, "app.db")), settings=settings)
    qtbot.addWidget(win)
    project = make_project(win)
    win.storage.add_line_item(project.id, "a", 2, 50.0, "011")
    detail = open_project_tab(win, project)
    win.show()
    _settle(qapp)
    header = items_header(detail)
    description = 1
    header.resizeSection(description, 333)  # user drag
    _settle(qapp)
    assert header.sectionSize(description) == 333
    win2 = restart_window(win, qtbot)
    detail2 = open_project_tab(win2, win2.storage.list_projects()[0])
    win2.show()
    for _ in range(3):
        qapp.processEvents()
    assert items_header(detail2).sectionSize(description) == 333


def test_items_tree_restores_persisted_widths_but_never_below_content(
    tmp_path, qtbot, qapp
):
    """Saved widths under columns/project-items are restored on start, but a
    column is never narrower than its content: a saved width below the content
    minimum is raised to the minimum."""
    settings = QSettings(str(tmp_path / "settings.ini"), QSettings.IniFormat)
    settings.setValue(
        "columns/project-items",
        "code:400,description:20,qty:60,price:80,total:120,currency:70",
    )
    win = MainWindow(str(seeded_db_copy(tmp_path, "app.db")), settings=settings)
    qtbot.addWidget(win)
    project = make_project(win)
    win.storage.add_line_item(
        project.id, "a very long line item description text", 2, 50.0, "011"
    )
    detail = open_project_tab(win, project)
    win.show()
    _settle(qapp)
    header = items_header(detail)
    widths = detail.column_widths
    assert header.sectionSize(0) == 400  # saved width restored
    # description: saved 20 px is below the content minimum -> raised to it
    assert header.sectionSize(1) == widths._minimum(1)
    assert header.sectionSize(1) > 20


def test_columned_views_have_no_cell_padding_stylesheet(window):
    """The spacing between columns comes from the column width, not from
    stylesheet cell padding: no columned view (overview tree, items tree,
    allocation table, make_table tables incl. dialogs) carries a padding
    rule, so header and content share the same column boundaries."""
    project = make_project(window)
    detail = open_project_tab(window, project)
    plain = make_table(["Code", "Label"], sortable=False)
    views = [
        window.overview.tree,
        detail.items_tree,
        detail.panel.alloc_table,
        plain,
    ]
    for view in views:
        assert "padding" not in view.styleSheet()
        assert "QAbstractItemView::item" not in view.styleSheet()
        assert "QHeaderView::section" not in view.styleSheet()


def test_column_minimum_width_gives_content_spacing(window, qapp):
    """The content-based minimum column width is the content plus the spacing
    allowance: content fully visible, sufficient distance to the neighboring
    columns, and never narrower than the content."""
    project = make_project(window)
    window.storage.add_line_item(project.id, "a", 2, 50.0, "011")
    detail = open_project_tab(window, project)
    window.show()
    _settle(qapp)
    tree = detail.items_tree
    header = items_header(detail)
    widths = detail.column_widths
    metrics = tree.fontMetrics()
    assert ColumnWidths.CELL_PADDING >= 16  # sufficient gap (~8 px per side)
    for column in _visible_columns(header):
        label = header.model().headerData(column, Qt.Orientation.Horizontal)
        widest = metrics.horizontalAdvance(str(label)) if label else 0
        for item in tree_items(tree):
            widest = max(widest, metrics.horizontalAdvance(item.text(column)))
        # never narrower than the content, plus the spacing allowance
        assert widths._minimum(column) >= widest + ColumnWidths.CELL_PADDING


def _set_alloc_choice(panel, row, col, text, value):
    """Set a phase/subproject cell of the allocation table (text + id)."""
    cell = panel.alloc_table.item(row, col)
    cell.setText(text)
    cell.setData(Qt.ItemDataRole.UserRole, value)
    QApplication.processEvents()  # run the deferred empty-row append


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


def test_alloc_table_appends_row_computes_and_fits_height(window):
    """Filling the last allocation row appends an empty one; totals are computed,
    read-only, color-distinguished, and the table height follows the row count."""
    project = make_project(window)
    detail = open_project_tab(window, project)
    detail.add_item()
    panel = detail.panel
    assert panel.alloc_table.rowCount() == 2  # empty data row + totals row
    height_one_row = panel.alloc_table.maximumHeight()

    panel.price_input.setText("10")
    set_alloc_qty(panel, "2")  # fills row 0 -> a new empty row is inserted before the totals
    assert panel.alloc_table.rowCount() == 3
    assert panel.alloc_table.item(0, panel.TOTAL_LOCAL_COL).text() == "20 CHF"
    assert panel.alloc_table.item(0, panel.TOTAL_DEFAULT_COL).text() == "20 CHF"
    assert grand_total_texts(panel) == ("20 CHF", "20 CHF")

    # the computed cells are read-only and color-distinguished from editable ones
    local_cell = panel.alloc_table.item(0, panel.TOTAL_LOCAL_COL)
    qty_cell = panel.alloc_table.item(0, panel.QUANTITY_COL)
    assert not (local_cell.flags() & Qt.ItemFlag.ItemIsEditable)
    assert local_cell.background() != qty_cell.background()

    # the table height grows with the row count (fixed height = content height)
    assert panel.alloc_table.maximumHeight() > height_one_row
    assert panel.alloc_table.minimumHeight() == panel.alloc_table.maximumHeight()


def test_alloc_table_total_columns_follow_unit_of_measure_and_currency(window):
    """Total columns follow the item's state: hidden for direct costs, the
    project-currency "Total" only on currency mismatch, and the local column
    labeled "Total" when both currencies match."""
    project = make_project(window)
    detail = open_project_tab(window, project)
    detail.add_item()
    panel = detail.panel
    table = panel.alloc_table
    panel.price_input.setText("50")
    set_alloc_qty(panel, "2")

    # unit of measure + project currency: a single total column labeled "Total"
    assert panel.use_unit_checkbox.isChecked()
    assert table.horizontalHeaderItem(panel.TOTAL_LOCAL_COL).text() == "Total"
    assert not table.isColumnHidden(panel.TOTAL_LOCAL_COL)
    assert table.isColumnHidden(panel.TOTAL_DEFAULT_COL)
    assert table.item(0, panel.TOTAL_LOCAL_COL).text() == "100 CHF"

    # unit of measure + foreign currency: "Local total" plus the converted "Total"
    panel.currency_combo.setCurrentIndex(panel.currency_combo.findData("EUR"))
    assert table.horizontalHeaderItem(panel.TOTAL_LOCAL_COL).text() == "Local total"
    assert not table.isColumnHidden(panel.TOTAL_LOCAL_COL)
    assert not table.isColumnHidden(panel.TOTAL_DEFAULT_COL)
    assert table.horizontalHeaderItem(panel.TOTAL_DEFAULT_COL).text() == "Total"
    assert table.item(0, panel.TOTAL_LOCAL_COL).text() == "100 €"
    assert table.item(0, panel.TOTAL_DEFAULT_COL).text() == "100 CHF"  # rate 1.0

    # direct costs (no unit of measure) + foreign currency: the cost column is
    # headed "Local total", the local-total column is hidden
    panel.use_unit_checkbox.setChecked(False)
    assert table.horizontalHeaderItem(panel.QUANTITY_COL).text() == "Local total"
    assert table.isColumnHidden(panel.TOTAL_LOCAL_COL)
    assert not table.isColumnHidden(panel.TOTAL_DEFAULT_COL)
    set_alloc_qty(panel, "100")  # the quantity is now the direct cost in EUR
    assert table.item(0, panel.TOTAL_DEFAULT_COL).text() == "100 CHF"
    # the grand total of the entered costs sits in the cost column's last cell,
    # and the entered cost displays with the currency (edit value stays raw)
    totals_row = table.rowCount() - 1
    assert table.item(totals_row, panel.QUANTITY_COL).text() == "100 €"
    assert table.item(0, panel.QUANTITY_COL).text() == "100"  # raw edit value
    assert panel._cost_delegate.displayText("100", QLocale()) == "100 €"

    # direct costs + project currency: cost column headed "Total", both total
    # columns hidden, grand total in the cost column's last cell
    panel.currency_combo.setCurrentIndex(panel.currency_combo.findData("CHF"))
    assert table.horizontalHeaderItem(panel.QUANTITY_COL).text() == "Total"
    assert table.isColumnHidden(panel.TOTAL_LOCAL_COL)
    assert table.isColumnHidden(panel.TOTAL_DEFAULT_COL)
    assert table.item(0, panel.QUANTITY_COL).text() == "100"  # the direct cost itself
    assert table.item(totals_row, panel.QUANTITY_COL).text() == "100 CHF"
    assert panel._cost_delegate.displayText("100", QLocale()) == "100 CHF"

    # back in unit mode the cost cells display the raw number again
    panel.use_unit_checkbox.setChecked(True)
    assert table.horizontalHeaderItem(panel.QUANTITY_COL).text() == "Quantity"
    assert panel._cost_delegate.displayText("100", QLocale()) == "100"
    assert table.item(totals_row, panel.QUANTITY_COL).text() == ""


def test_alloc_table_choices_limited_to_the_projects_entries(window):
    """The phase/subproject combos offer the project's own entries plus the empty one."""
    project = make_project(window)
    other = make_project(window, "Other")
    phase = window.storage.create_phase(project.id, "Planning")
    foreign_phase = window.storage.create_phase(other.id, "Foreign")
    sub = window.storage.create_subproject(project.id, "Part A")
    detail = open_project_tab(window, project)
    detail.add_item()
    panel = detail.panel
    assert ("—", None) in panel._phase_delegate.choices
    assert ("Planning", phase.id) in panel._phase_delegate.choices
    assert ("Foreign", foreign_phase.id) not in panel._phase_delegate.choices
    assert ("—", None) in panel._subproject_delegate.choices
    assert ("Part A", sub.id) in panel._subproject_delegate.choices


def test_save_stores_allocations_and_sums_the_quantity(window):
    """Saving stores the allocation rows; the item's quantity is their sum."""
    project = make_project(window)
    phase = window.storage.create_phase(project.id, "Planning")
    sub = window.storage.create_subproject(project.id, "Part A")
    sub_b = window.storage.create_subproject(project.id, "Part B")
    detail = open_project_tab(window, project)
    detail.add_item()
    panel = detail.panel
    panel.description_input.setText("a")
    panel.price_input.setText("10")
    panel._select_code("011")
    _set_alloc_choice(panel, 0, panel.PHASE_COL, "Planning", phase.id)
    _set_alloc_choice(panel, 0, panel.SUBPROJECT_COL, "Part A", sub.id)
    set_alloc_qty(panel, "2")  # row 0 filled -> row 1 appended
    _set_alloc_choice(panel, 1, panel.PHASE_COL, "Planning", phase.id)
    _set_alloc_choice(panel, 1, panel.SUBPROJECT_COL, "Part B", sub_b.id)
    set_alloc_qty(panel, "3", row=1)  # row 1: another combination, qty 3
    panel.save_button.click()
    assert panel.error_label.text() == ""
    items = window.storage.line_items_for_project(project.id)
    assert len(items) == 1
    assert items[0].quantity == 5.0
    assert items[0].total_default == 50.0
    allocs = window.storage.allocations_for_item(items[0].id)
    assert [(a.phase_id, a.subproject_id, a.quantity) for a in allocs] == [
        (phase.id, sub.id, 2.0),
        (phase.id, sub_b.id, 3.0),
    ]
    # edit mode shows the stored rows, one empty row, and the totals row
    assert panel.alloc_table.rowCount() == 4
    assert panel.alloc_table.item(0, panel.QUANTITY_COL).text() == "2"
    assert panel.alloc_table.item(2, panel.QUANTITY_COL).text() == ""
    assert panel.alloc_table.item(2, panel.PHASE_COL).text() == "—"
    assert panel.alloc_table.item(3, panel.PHASE_COL).text() == "Grand total"


def test_save_with_duplicate_phase_subproject_combination_fails(window):
    """Two rows with the same (phase, subproject) combination are rejected."""
    project = make_project(window)
    phase = window.storage.create_phase(project.id, "Planning")
    detail = open_project_tab(window, project)
    detail.add_item()
    panel = detail.panel
    panel.description_input.setText("a")
    panel.price_input.setText("10")
    panel._select_code("011")
    sub = window.storage.create_subproject(project.id, "Part A")
    _set_alloc_choice(panel, 0, panel.PHASE_COL, "Planning", phase.id)
    _set_alloc_choice(panel, 0, panel.SUBPROJECT_COL, "Part A", sub.id)
    set_alloc_qty(panel, "1")  # row 1 appended
    _set_alloc_choice(panel, 1, panel.PHASE_COL, "Planning", phase.id)
    _set_alloc_choice(panel, 1, panel.SUBPROJECT_COL, "Part A", sub.id)
    set_alloc_qty(panel, "2", row=1)
    panel.save_button.click()
    assert "only once" in panel.error_label.text()
    assert window.storage.line_items_for_project(project.id) == []


def test_tree_group_columns_show_phase_and_subproject_totals(window):
    """Two-level grouping: a phase band above the header, one column per subproject
    headed with its name, a phase "Total" column, and the "Grand total" last."""
    project = make_project(window)
    phase = window.storage.create_phase(project.id, "Planning")
    sub = window.storage.create_subproject(project.id, "Part A")
    detail = open_project_tab(window, project)
    item = window.storage.add_line_item(project.id, "a", 5, 10.0, "011")
    window.storage.set_allocations(
        item.id, [(phase.id, sub.id, 2.0), (None, None, 3.0)]
    )
    detail.refresh()

    tree = detail.items_tree
    # columns: 6 = (Planning, Part A) headed "Part A", 7 = phase "Total", 8 = "Grand total"
    assert tree_headers(tree) == [
        "CBS code",
        "Description",
        "Qty",
        "Unit price",
        "Local total",
        "Currency",
        "Part A",
        "Total",
        "Grand total",
    ]
    # the first level (phase) is a labeled band above the column headers
    assert not detail.group_band.isHidden()
    assert [label for label, _x, _w in detail.group_band.group_rects()] == ["Planning"]
    # the band span covers the phase's columns 6..7 (subproject + phase Total)
    _label, x, width = detail.group_band.group_rects()[0]
    assert x == tree.frameWidth() + tree.header().sectionViewportPosition(6)
    assert width == sum(tree.header().sectionSize(c) for c in (6, 7))
    rows = tree_items(tree)
    item_row = rows[-1]
    assert item_row.text(6) == "20 CHF"  # (Planning, Part A): 2 x 10
    assert item_row.text(7) == "20 CHF"  # phase Total: only the Planning allocation
    assert item_row.text(8) == "50 CHF"  # Grand total: all allocations (2+3) x 10
    entry_row = rows[2]  # the "011" entry row aggregates its subtree
    assert entry_row.text(6) == "20 CHF"
    assert entry_row.text(7) == "20 CHF"
    assert entry_row.text(8) == "50 CHF"
    # headers of the group columns are right-aligned like the numeric columns
    assert tree.headerItem().textAlignment(6) & Qt.AlignRight
    assert tree.headerItem().textAlignment(7) & Qt.AlignRight
    assert tree.headerItem().textAlignment(8) & Qt.AlignRight


def test_tree_two_level_grouping_multiple_phases(window):
    """Each phase gets its own band span with its subproject columns + Total;
    the Grand total is the last column on the far right."""
    project = make_project(window)
    p1 = window.storage.create_phase(project.id, "Planning")
    p2 = window.storage.create_phase(project.id, "Execution")
    s1 = window.storage.create_subproject(project.id, "Part A")
    s2 = window.storage.create_subproject(project.id, "Part B")
    detail = open_project_tab(window, project)
    item = window.storage.add_line_item(project.id, "a", 6, 10.0, "011")
    window.storage.set_allocations(
        item.id,
        [(p1.id, s1.id, 1.0), (p2.id, s2.id, 2.0), (p2.id, None, 3.0)],
    )
    detail.refresh()

    tree = detail.items_tree
    # 6 static + P1: s1, s2, Total (6..8) + P2: s1, s2, Total (9..11) + Grand (12)
    assert tree_headers(tree)[6:] == [
        "Part A",
        "Part B",
        "Total",
        "Part A",
        "Part B",
        "Total",
        "Grand total",
    ]
    assert [label for label, _x, _w in detail.group_band.group_rects()] == [
        "Planning",
        "Execution",
    ]
    item_row = item_rows(detail)[0]
    assert item_row.text(6) == "10 CHF"  # (P1, A): 1 x 10
    assert item_row.text(7) == "-"  # (P1, B): nothing
    assert item_row.text(8) == "10 CHF"  # P1 Total
    assert item_row.text(9) == "-"  # (P2, A): nothing
    assert item_row.text(10) == "20 CHF"  # (P2, B): 2 x 10
    assert item_row.text(11) == "50 CHF"  # P2 Total: (P2,B) 20 + (P2,None) 30
    assert item_row.text(12) == "60 CHF"  # Grand total: all allocations


def test_tree_group_columns_phase_without_subproject_counts_in_phase_total(window):
    """An allocation with a phase but no subproject lands only in the phase
    Total and the Grand total; one with a subproject but no phase only in the
    Grand total."""
    project = make_project(window)
    phase = window.storage.create_phase(project.id, "Planning")
    sub = window.storage.create_subproject(project.id, "Part A")
    detail = open_project_tab(window, project)
    item = window.storage.add_line_item(project.id, "a", 3, 10.0, "011")
    window.storage.set_allocations(
        item.id, [(phase.id, None, 1.0), (None, sub.id, 2.0)]
    )
    detail.refresh()
    item_row = item_rows(detail)[0]
    assert tree_headers(detail.items_tree)[6:] == ["Part A", "Total", "Grand total"]
    assert item_row.text(6) == "-"  # (Planning, Part A): no such combination
    assert item_row.text(7) == "10 CHF"  # phase Total includes the no-subproject row
    assert item_row.text(8) == "30 CHF"  # Grand total includes both rows


def test_tree_zero_and_missing_costs_shown_as_dash(window):
    """Missing or zero costs in the items tree are shown as "-": a
    (phase, subproject) column without allocation, a zero phase "Total",
    a zero "Grand total", and a zero "Local total"."""
    project = make_project(window)
    phase = window.storage.create_phase(project.id, "Planning")
    sub = window.storage.create_subproject(project.id, "Part A")
    detail = open_project_tab(window, project)
    item = window.storage.add_line_item(project.id, "a", 2, 0.0, "011")  # zero total
    window.storage.set_allocations(item.id, [(phase.id, None, 2.0)])
    detail.refresh()
    item_row = item_rows(detail)[0]
    assert item_row.text(4) == "-"  # zero "Local total"
    assert item_row.text(6) == "-"  # (Planning, Part A): no allocation
    assert item_row.text(7) == "-"  # zero phase "Total"
    assert item_row.text(8) == "-"  # zero "Grand total"
    entry_row = [r for r in tree_items(detail.items_tree) if r.data(0, Qt.ItemDataRole.UserRole)[0] == "entry" and r.data(0, Qt.ItemDataRole.UserRole)[1] == "011"][0]
    assert entry_row.text(4) == "-"  # entry row: no local-currency total
    assert entry_row.text(8) == "-"  # zero aggregate


def test_tree_group_columns_legacy_item_without_allocations(window):
    """A legacy item without stored allocations shows its full total in the
    Grand total column and dashes in the group cells without costs."""
    project = make_project(window)
    phase = window.storage.create_phase(project.id, "Planning")
    sub = window.storage.create_subproject(project.id, "Part A")
    detail = open_project_tab(window, project)
    window.storage.add_line_item(project.id, "a", 2, 50.0, "011")  # no allocations
    detail.refresh()
    item_row = item_rows(detail)[0]
    assert tree_headers(detail.items_tree)[6:] == ["Part A", "Total", "Grand total"]
    assert item_row.text(6) == "-"
    assert item_row.text(7) == "-"  # zero phase total shown as a dash
    assert item_row.text(8) == "100 CHF"  # the whole quantity counts as unassigned


def test_tree_subprojects_without_phases_show_unnamed_group(window):
    """With subprojects but no phases, the subproject columns appear in one
    group without a phase band; the Grand total is the last column."""
    project = make_project(window)
    sub = window.storage.create_subproject(project.id, "Part A")
    detail = open_project_tab(window, project)
    item = window.storage.add_line_item(project.id, "a", 2, 10.0, "011")
    window.storage.set_allocations(item.id, [(None, sub.id, 2.0)])
    detail.refresh()
    tree = detail.items_tree
    assert tree_headers(tree)[6:] == ["Part A", "Grand total"]
    assert detail.group_band.isHidden()  # no phases -> no band
    item_row = item_rows(detail)[0]
    assert item_row.text(6) == "20 CHF"
    assert item_row.text(7) == "20 CHF"


def test_items_tree_ignores_stored_removed_total_column_key(tmp_path, qtbot, qapp):
    """A persisted column config naming the removed static "Total" column
    (total_default) is tolerated: the key is dropped, no error, the
    project-currency total shows in the "Grand total" column."""
    settings = QSettings(str(tmp_path / "settings.ini"), QSettings.IniFormat)
    settings.setValue(
        "columns/project-itemsVisible", "code,description,details,total_default"
    )
    settings.setValue(
        "columns/project-itemsOrder",
        "code,description,details,qty,price,total,currency,total_default",
    )
    win = MainWindow(str(seeded_db_copy(tmp_path, "app.db")), settings=settings)
    qtbot.addWidget(win)
    project = make_project(win)
    detail = open_project_tab(win, project)
    win.show()
    qapp.processEvents()
    assert detail.column_config.visible_keys() == ["code", "description"]
    headers = tree_headers(detail.items_tree)
    assert "Total" not in headers[:6]  # no static "Total" column
    assert headers[-1] == "Grand total"
    header = items_header(detail)
    assert not header.isSectionHidden(0) and not header.isSectionHidden(1)
    assert header.isSectionHidden(2)  # Qty not in the stored visible set


def test_group_columns_work_with_persisted_column_widths(tmp_path, qtbot, qapp):
    """Regression: with persisted column widths (interactive header mode), the
    dynamic group columns beyond the column registry must not crash the width
    machinery — the tree renders, drags persist only registry columns, and
    saving from the panel keeps the tree populated."""
    settings = QSettings(str(tmp_path / "settings.ini"), QSettings.IniFormat)
    settings.setValue(
        "columns/project-items",
        "code:100,description:180,qty:60,price:80,total:120,currency:70",
    )
    win = MainWindow(str(seeded_db_copy(tmp_path, "app.db")), settings=settings)
    qtbot.addWidget(win)
    project = make_project(win)
    phase = win.storage.create_phase(project.id, "Planning")
    sub = win.storage.create_subproject(project.id, "Part A")
    item = win.storage.add_line_item(project.id, "a", 2, 50.0, "011")
    win.storage.set_allocations(item.id, [(phase.id, sub.id, 2.0)])
    detail = open_project_tab(win, project)
    win.show()
    for _ in range(3):
        qapp.processEvents()
    # the tree renders although group columns exist beyond the registry
    assert [row.text(0) for row in tree_items(detail.items_tree)] == [
        "Project",
        "0",
        "01",
        "011",
        "011.01",
    ]
    # a column drag persists only the registry columns (no IndexError)
    header = items_header(detail)
    header.moveSection(header.visualIndex(1), 2)
    qapp.processEvents()
    assert set(win.settings.value("columns/project-itemsOrder").split(",")) == {
        "code",
        "description",
        "qty",
        "price",
        "total",
        "currency",
    }
    # saving a new item from the panel keeps the tree populated
    detail.add_item()
    panel = detail.panel
    panel.description_input.setText("b")
    panel.price_input.setText("10")
    panel._select_code("011")
    fill_complete_row(panel, phase, sub, "3")
    panel.save_button.click()
    for _ in range(3):
        qapp.processEvents()
    assert panel.error_label.text() == ""
    codes = [row.text(0) for row in tree_items(detail.items_tree)]
    assert "011.01" in codes and "011.02" in codes
    assert len(win.storage.line_items_for_project(project.id)) == 2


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


def test_alloc_combo_pick_via_editor_keeps_ids_on_save(window, qapp):
    """Regression: picking phase/subproject in the combo editor (the view's
    real commit path) must store the ids — the auto-appended empty row must not
    clobber the delegate's pending UserRole write inside setModelData."""
    project = make_project(window)
    phase = window.storage.create_phase(project.id, "Planung")
    sub = window.storage.create_subproject(project.id, "Building")
    detail = open_project_tab(window, project)
    window.storage.add_line_item(project.id, "Parcel", 1, 10.0, "011")
    detail.refresh()
    select_item_row(detail, 0)
    panel = detail.panel
    qapp.processEvents()

    _pick_combo_cell_via_editor(panel, qapp, 0, panel.PHASE_COL, phase.id)
    _pick_combo_cell_via_editor(panel, qapp, 0, panel.SUBPROJECT_COL, sub.id)
    qapp.processEvents()
    assert panel.allocations() == [(phase.id, sub.id, "1")]
    panel.save_button.click()
    qapp.processEvents()
    assert panel.error_label.text() == ""
    allocs = window.storage.allocations_for_item(panel.item_id)
    assert [(a.phase_id, a.subproject_id, a.quantity) for a in allocs] == [
        (phase.id, sub.id, 1.0)
    ]
    # the reloaded edit panel shows the names, not the empty entry
    assert panel.alloc_table.item(0, panel.PHASE_COL).text() == "Planung"
    assert panel.alloc_table.item(0, panel.SUBPROJECT_COL).text() == "Building"


def test_edit_mode_has_empty_row_for_adding_costs(window, qapp):
    """Opening an existing item appends one empty row at the end of the
    allocation table; filling it adds the cost on save."""
    project = make_project(window)
    phase = window.storage.create_phase(project.id, "Planung")
    sub = window.storage.create_subproject(project.id, "Building")
    detail = open_project_tab(window, project)
    item = window.storage.add_line_item(project.id, "Parcel", 2, 10.0, "011")
    window.storage.set_allocations(item.id, [(phase.id, sub.id, 2.0)])
    detail.refresh()
    select_item_row(detail, 0)
    panel = detail.panel
    qapp.processEvents()
    # stored row + trailing empty data row + totals row
    assert panel.alloc_table.rowCount() == 3
    assert panel.alloc_table.item(0, panel.QUANTITY_COL).text() == "2"
    assert panel.alloc_table.item(1, panel.QUANTITY_COL).text() == ""
    assert panel.alloc_table.item(2, panel.PHASE_COL).text() == "Grand total"
    # fill the empty row with another combination (phase + second subproject)
    sub2 = window.storage.create_subproject(project.id, "Process")
    _set_alloc_choice(panel, 1, panel.PHASE_COL, "Planung", phase.id)
    _set_alloc_choice(panel, 1, panel.SUBPROJECT_COL, "Process", sub2.id)
    set_alloc_qty(panel, "3", row=1)
    qapp.processEvents()
    assert panel.alloc_table.rowCount() == 4  # another empty row before the totals row
    panel.save_button.click()
    qapp.processEvents()
    assert panel.error_label.text() == ""
    allocs = window.storage.allocations_for_item(item.id)
    assert [(a.phase_id, a.subproject_id, a.quantity) for a in allocs] == [
        (phase.id, sub.id, 2.0),
        (phase.id, sub2.id, 3.0),
    ]
    assert window.storage.line_items_for_project(project.id)[0].quantity == 5.0


def test_save_drops_rows_without_phase_or_subproject(window, qapp):
    """Allocation rows without both a phase and a subproject are deleted on
    Save: they are not stored and disappear from the reloaded panel."""
    project = make_project(window)
    phase, sub = make_phase_sub(window, project)
    detail = open_project_tab(window, project)
    detail.add_item()
    panel = detail.panel
    panel.description_input.setText("a")
    panel.price_input.setText("10")
    panel._select_code("011")
    fill_complete_row(panel, phase, sub, "2")  # row 0 complete -> row 1 appended
    _set_alloc_choice(panel, 1, panel.PHASE_COL, phase.name, phase.id)  # phase only
    set_alloc_qty(panel, "5", row=1)  # -> row 2 appended
    _set_alloc_choice(panel, 2, panel.SUBPROJECT_COL, sub.name, sub.id)  # subproject only
    set_alloc_qty(panel, "7", row=2)
    panel.save_button.click()
    qapp.processEvents()
    assert panel.error_label.text() == ""
    items = window.storage.line_items_for_project(project.id)
    assert len(items) == 1
    assert items[0].quantity == 2.0  # only the complete row counts
    allocs = window.storage.allocations_for_item(items[0].id)
    assert [(a.phase_id, a.subproject_id, a.quantity) for a in allocs] == [
        (phase.id, sub.id, 2.0)
    ]
    # the reloaded panel shows only the stored row, the empty row, and the totals row
    assert panel.alloc_table.rowCount() == 3
    assert panel.alloc_table.item(0, panel.QUANTITY_COL).text() == "2"
    assert panel.alloc_table.item(2, panel.PHASE_COL).text() == "Grand total"


def test_alloc_table_totals_row_is_readonly_last_row(window, qapp):
    """The grand totals are the table's last row (read-only); new entries are
    made in the second-to-last row."""
    project = make_project(window)
    phase, sub = make_phase_sub(window, project)
    detail = open_project_tab(window, project)
    detail.add_item()
    panel = detail.panel
    fill_complete_row(panel, phase, sub, "2")
    qapp.processEvents()
    panel.price_input.setText("10")
    table = panel.alloc_table
    totals_row = table.rowCount() - 1
    assert table.item(totals_row, panel.PHASE_COL).text() == "Grand total"
    assert grand_total_texts(panel) == ("20 CHF", "20 CHF")
    # the whole totals row is read-only
    for col in range(5):
        assert not (table.item(totals_row, col).flags() & Qt.ItemFlag.ItemIsEditable)
    # the empty data row sits before the totals row and is where new entries go
    assert table.rowCount() == 3
    assert table.item(1, panel.QUANTITY_COL).text() == ""
    assert table.item(1, panel.PHASE_COL).text() == "—"
    # allocations() ignores the totals row
    assert panel.allocations() == [(phase.id, sub.id, "2")]


def test_single_click_opens_combo_editor(window, qapp):
    """A single click on a phase/subproject cell opens its combo editor."""
    from PySide6.QtCore import QEvent, QPointF
    from PySide6.QtGui import QMouseEvent

    project = make_project(window)
    make_phase_sub(window, project)
    detail = open_project_tab(window, project)
    detail.add_item()
    panel = detail.panel
    qapp.processEvents()
    table = panel.alloc_table
    viewport = table.viewport()
    for col in (panel.PHASE_COL, panel.SUBPROJECT_COL):
        cell = table.item(0, col)
        rect = table.visualItemRect(cell)
        pos = rect.center()
        event = QMouseEvent(
            QEvent.Type.MouseButtonRelease,
            QPointF(pos),
            QPointF(viewport.mapToGlobal(pos)),
            Qt.MouseButton.LeftButton,
            Qt.MouseButton.LeftButton,
            Qt.KeyboardModifier.NoModifier,
        )
        QApplication.sendEvent(viewport, event)
        qapp.processEvents()
        editors = viewport.findChildren(QComboBox)
        assert editors, f"single click did not open the combo editor in column {col}"
        table.closeEditor(editors[-1], QAbstractItemDelegate.EndEditHint.NoHint)
        qapp.processEvents()




def test_detail_panel_unit_defaults_to_no_unit_and_lists_configured_units(window):
    """A new item starts without a unit; the picker offers the empty entry and the units."""
    project = make_project(window)
    detail = open_project_tab(window, project)
    trigger_action(window, "Add item")
    panel = detail.panel
    assert panel.unit_label.text() == "Unit of measure"
    assert [panel.unit_combo.itemData(i) for i in range(panel.unit_combo.count())] == [
        None,
        "h",
        "kg",
        "m",
        "m2",
        "m3",
        "pc",
    ]
    assert panel.unit_combo.itemText(1) == "h (Work hours)"
    assert panel.field_values()["unit_code"] == ""


def test_detail_save_persists_unit_and_prefills_on_edit(window):
    """Saving stores the picked unit; reopening the item prefills the picker."""
    project = make_project(window)
    phase, sub = make_phase_sub(window, project)
    detail = open_project_tab(window, project)
    trigger_action(window, "Add item")
    panel = detail.panel
    panel.description_input.setText("a")
    fill_complete_row(panel, phase, sub, "8")
    panel.price_input.setText("120")
    panel._select_code("011")
    panel.unit_combo.setCurrentIndex(panel.unit_combo.findData("h"))
    panel.save_button.click()
    item = window.storage.line_items_for_project(project.id)[0]
    assert item.unit_code == "h"
    assert panel.field_values()["unit_code"] == "h"  # edit mode prefilled

    # change the unit and save
    panel.unit_combo.setCurrentIndex(panel.unit_combo.findData("pc"))
    panel.save_button.click()
    assert window.storage.line_items_for_project(project.id)[0].unit_code == "pc"

    # the empty entry clears the unit
    panel.unit_combo.setCurrentIndex(0)
    panel.save_button.click()
    assert window.storage.line_items_for_project(project.id)[0].unit_code is None


def test_detail_selecting_item_prefills_unit(window):
    """Selecting a line-item row opens the panel with its stored unit preselected."""
    project = make_project(window)
    window.storage.add_line_item(project.id, "Parcel", 2, 10.0, "011", unit_code="pc")
    detail = open_project_tab(window, project)
    select_item_row(detail, 0)
    panel = detail.panel
    assert not panel.creating
    assert panel.field_values()["unit_code"] == "pc"


def test_detail_save_without_unit_stores_direct_cost(window):
    """With the checkbox unchecked, the quantity column takes the cost directly;
    Save stores use_unit false, the total is the amount, and the tree shows "-"."""
    project = make_project(window)
    phase, sub = make_phase_sub(window, project)
    detail = open_project_tab(window, project)
    trigger_action(window, "Add item")
    panel = detail.panel
    panel.description_input.setText("travel")
    fill_complete_row(panel, phase, sub, "200")  # direct cost in local currency
    panel._select_code("011")
    panel.use_unit_checkbox.setChecked(False)
    assert panel.price_input.text() == ""  # empty locked price field is fine
    panel.save_button.click()
    assert panel.error_label.text() == ""
    item = window.storage.line_items_for_project(project.id)[0]
    assert item.use_unit is False
    assert item.quantity == 200.0
    assert item.total_default == 200.0
    assert project_total_text(detail) == "200 CHF"

    row = item_rows(detail)[0]
    assert row.text(2) == "-"  # Qty column
    assert row.text(3) == "-"  # Unit price column
    assert row.text(4) == "200 CHF"  # "Local total" column

    # edit mode: checkbox unchecked, fields locked, cost column headed "Total"
    # (item currency = project currency: the entered cost is the item's total)
    assert not panel.use_unit_checkbox.isChecked()
    assert not panel.unit_combo.isEnabled() and not panel.price_input.isEnabled()
    assert panel.alloc_table.horizontalHeaderItem(panel.QUANTITY_COL).text() == "Total"
    assert panel.field_values()["use_unit"] is False


