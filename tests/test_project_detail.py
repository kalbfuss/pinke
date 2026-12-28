"""Tests for the project detail screen: line items, CBS hierarchy, item panel, item columns."""
import pytest
from PySide6.QtCore import QPoint, QSettings, Qt
from PySide6.QtGui import QPalette
from PySide6.QtTest import QTest
from PySide6.QtWidgets import (
    QAbstractItemDelegate,
    QAbstractItemView,
    QApplication,
    QComboBox,
    QMessageBox,
    QToolButton,
    QTreeWidget,
)
from pinke.app import MainWindow
from pinke.dialogs import ColumnsDialog
from pinke.i18n import GERMAN, set_language
from ui_helpers import (
    trigger_action,
    toolbar_action,
    open_toolbar_menu,
    trigger_menu_entry,
    tree_items,
    tree_headers,
    tree_row,
    item_rows,
    select_item_row,
    make_project,
    open_project_tab,
    fake_dialog_exec,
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


def test_detail_has_no_input_row(window):
    project = make_project(window)
    detail = open_project_tab(window, project)
    for attribute in ("desc_input", "code_combo", "qty_input", "price_input"):
        assert not hasattr(detail, attribute)
    # the inputs live in the panel; the quantity is entered in the allocation table
    assert hasattr(detail.panel, "alloc_table")
    assert not hasattr(detail.panel, "qty_input")


def test_detail_add_item_via_panel(window):
    """Add item opens the panel in create mode; Save adds the line item."""
    project = make_project(window)
    phase, sub = make_phase_sub(window, project)
    detail = open_project_tab(window, project)
    assert detail.title_label.text() == "Demo"
    assert detail.total_label.text() == "Total: 0.00 CHF"

    trigger_action(window, "Add item")
    panel = detail.panel
    assert not panel.isHidden() and panel.creating
    panel.description_input.setText("a")
    fill_complete_row(panel, phase, sub, "2")
    panel.price_input.setText("50")
    panel._select_code("011")
    panel.save_button.click()
    assert detail.total_label.text() == "Total: 100.00 CHF"
    assert len(item_rows(detail)) == 1
    assert item_rows(detail)[0].text(1) == "a"  # text in the Description column
    assert not panel.creating  # switches to edit mode after saving

    trigger_action(window, "Add item")
    panel.description_input.setText("b")
    fill_complete_row(panel, phase, sub, "3")
    panel.price_input.setText("10.5")
    panel._select_code("011")
    panel.save_button.click()
    assert detail.total_label.text() == "Total: 131.50 CHF"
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
    assert detail.total_label.text() == "Total: 0.00 CHF"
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
    assert grand_total_texts(panel) == ("0.00 CHF", "0.00 CHF")  # no quantity yet
    panel.price_input.setText("50")
    # still no quantity: the row totals stay empty
    assert panel.alloc_table.item(0, panel.TOTAL_LOCAL_COL).text() == ""
    assert grand_total_texts(panel)[0] == "0.00 CHF"
    set_alloc_qty(panel, "2")  # fills the row, inserts a new empty row before the totals
    assert panel.alloc_table.rowCount() == 3
    assert panel.alloc_table.item(0, panel.TOTAL_LOCAL_COL).text() == "100.00 CHF"
    assert panel.alloc_table.item(0, panel.TOTAL_DEFAULT_COL).text() == "100.00 CHF"
    assert grand_total_texts(panel) == ("100.00 CHF", "100.00 CHF")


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
        "Total in local currency",
        "Currency",
        "Grand total",
    ]
    # hierarchy 0 -> 01 -> 011 (entry) -> item row, all expanded
    rows = tree_items(tree)
    assert [row.text(0) for row in rows] == ["0", "01", "011", "011.01"]
    entry_row = rows[2]
    assert entry_row.text(1) == "Land acquisition"  # the CBS entry's title
    # entry rows aggregate exclusively in the "Grand total" column (column 6)
    assert entry_row.text(4) == "-"  # no local-currency total on entry rows
    assert entry_row.text(5) == ""
    assert entry_row.text(6) == "100.00 CHF"  # aggregated subtree total
    item_row = rows[3]
    assert item_row.text(0) == "011.01"  # a single item is numbered 01
    assert item_row.text(1) == "a"  # the item's text in the Description column
    assert item_row.text(2) == "2"
    assert item_row.text(3) == "50.00 CHF"
    assert item_row.text(4) == "100.00 CHF"  # total in the item's currency
    assert item_row.text(5) == "CHF"  # the item's currency
    assert item_row.text(6) == "100.00 CHF"  # converted total ("Grand total" column)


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
    assert detail.total_label.text() == "Total: 31.50 CHF"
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
    assert detail.total_label.text() == "Total: 100.00 CHF"


def test_table_column_alignment(window):
    """Text columns are left-aligned, numeric columns and headers right-aligned."""
    project = make_project(window)
    window.storage.add_line_item(project.id, "a", 2, 50.0, "011")
    detail = open_project_tab(window, project)
    window.overview.refresh()

    def align_of(alignment):
        return "right" if alignment & Qt.AlignRight else "left"

    overview = window.overview.tree
    for column, expected in enumerate(
        ["left", "left", "left", "left", "left", "right"]
    ):
        assert align_of(overview.headerItem().textAlignment(column)) == expected
        assert align_of(overview.topLevelItem(0).textAlignment(column)) == expected

    tree = detail.items_tree
    for column, expected in enumerate(
        ["left", "left", "right", "right", "right", "left", "right"]
    ):
        assert align_of(tree.headerItem().textAlignment(column)) == expected
        assert align_of(tree_items(tree)[-1].textAlignment(column)) == expected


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
    assert detail.total_label.text() == "Total: 99.00 CHF"
    assert item_rows(detail)[0].text(1) == "edited"


def test_item_panel_close_hides_and_click_reopens(window):
    """Close hides the panel; clicking the row again reopens it."""
    project = make_project(window)
    detail = open_project_tab(window, project)
    window.storage.add_line_item(project.id, "a", 2, 50.0, "011")
    detail.refresh()

    select_item_row(detail, 0)
    panel = detail.panel
    assert not panel.isHidden()
    panel.close_button.click()
    assert panel.isHidden()
    detail.items_tree.itemClicked.emit(item_rows(detail)[0], 0)
    assert not panel.isHidden()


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
    assert detail.total_label.text() == "Total: 0.00 CHF"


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
    assert by_code["01"].text(6) == "110.00 CHF"  # 100.00 + 10.00
    assert by_code["0"].text(6) == "110.00 CHF"
    assert by_code["011"].text(6) == "100.00 CHF"
    assert by_code["012"].text(6) == "10.00 CHF"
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
    assert by_code["01"].text(6) == "111.00 CHF"  # aggregation updated
    assert by_code["012"].text(6) == "11.00 CHF"
    # the two items on 012 are numbered
    item_rows_012 = [
        row
        for row in rows
        if row.data(0, Qt.ItemDataRole.UserRole)[0] == "item"
        and row.text(0).startswith("012")
    ]
    assert [row.text(0) for row in item_rows_012] == ["012.01", "012.02"]


def test_detail_tree_expand_collapse_toolbar(window):
    """The toolbar expands and collapses all entry nodes; state survives refresh."""
    project = make_project(window)
    detail = open_project_tab(window, project)
    window.storage.add_line_item(project.id, "a", 2, 50.0, "011")
    detail.refresh()
    tree = detail.items_tree
    assert len(tree_items(tree)) == 4  # 0, 01, 011, item row

    trigger_action(window, "Collapse all")
    assert not tree.topLevelItem(0).isExpanded()
    assert len(tree_items(tree)) == 1  # only the top-level entry is visible

    detail.refresh()  # the collapsed state survives a rebuild
    assert len(tree_items(detail.items_tree)) == 1

    trigger_action(window, "Expand all")
    assert tree.topLevelItem(0).isExpanded()
    assert len(tree_items(tree)) == 4


def test_detail_tree_expand_to_level(window):
    """Expand to level shows exactly the rows up to the chosen level."""
    project = make_project(window)
    detail = open_project_tab(window, project)
    window.storage.add_line_item(project.id, "a", 2, 50.0, "011")
    detail.refresh()
    tree = detail.items_tree
    assert detail.max_tree_level() == 4  # 0, 01, 011, item row

    detail.expand_to_level(1)
    assert len(tree_items(tree)) == 1  # only the top-level entry
    detail.expand_to_level(2)
    assert [tree_row(tree, r)[0] for r in range(2)] == ["0", "01"]
    detail.refresh()  # the expansion state survives a rebuild
    assert len(tree_items(tree)) == 2
    detail.expand_to_level(3)
    assert [tree_row(tree, r)[0] for r in range(3)] == ["0", "01", "011"]
    detail.expand_to_level(4)
    assert len(tree_items(tree)) == 4  # including the line-item row
    detail.expand_to_level(99)  # beyond the depth expands everything
    assert len(tree_items(tree)) == 4


def test_detail_expand_to_level_action_opens_level_menu(window):
    """Expand to level opens a menu below the tool listing the tree's levels."""
    project = make_project(window)
    detail = open_project_tab(window, project)
    window.storage.add_line_item(project.id, "a", 2, 50.0, "011")
    detail.refresh()
    tree = detail.items_tree
    assert detail.max_tree_level() == 4  # 0, 01, 011, item row
    assert len(tree_items(tree)) == 4

    # the tool's button opens its menu directly (instant popup, no dialog)
    button = window.toolbar.widgetForAction(toolbar_action(window, "Expand to level…"))
    assert isinstance(button, QToolButton)
    assert button.popupMode() == QToolButton.ToolButtonPopupMode.InstantPopup

    # the menu lists exactly the levels present in the tree
    menu = open_toolbar_menu(window, "Expand to level…")
    assert [entry.text() for entry in menu.actions()] == [
        "Level 1",
        "Level 2",
        "Level 3",
        "Level 4",
    ]

    trigger_menu_entry(window, "Expand to level…", "Level 2")
    assert [tree_row(tree, r)[0] for r in range(2)] == ["0", "01"]

    trigger_menu_entry(window, "Expand to level…", "Level 1")
    assert len(tree_items(tree)) == 1  # only the top-level entry

    trigger_menu_entry(window, "Expand to level…", "Level 4")
    assert len(tree_items(tree)) == 4  # the deepest level expands all


def test_detail_tree_marks_legacy_higher_level_codes(window):
    """Stored items with a higher-level code are shown marked as legacy."""
    from pinke.storage import LineItemRow

    project = make_project(window)
    detail = open_project_tab(window, project)
    item = window.storage.add_line_item(project.id, "a", 2, 50.0, "011")
    # simulate legacy data by reassigning directly in the database
    row = window.storage._session.get(LineItemRow, item.id)
    row.cbs_code = "01"  # an entry with children
    window.storage._session.commit()
    detail.refresh()

    item_row = item_rows(detail)[0]
    assert item_row.parent().text(0) == "01"  # shown at the higher-level entry
    assert not item_row.icon(0).isNull()  # warning icon
    assert item_row.toolTip(0) == "CBS code is not a lowest-level entry"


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


def test_detail_panel_code_picker_popup_height_fits_content_and_window(window, qapp):
    """The dropdown's height follows its entries but stays inside the app window."""
    project = make_project(window)
    detail = open_project_tab(window, project)
    window.resize(1000, 800)  # roomy window so small contents are not capped
    window.show()
    qapp.processEvents()
    detail.add_item()
    combo = detail.panel.code_combo
    combo.showPopup()
    qapp.processEvents()
    container = combo.view().parentWidget()
    search = combo.popup_search()
    win_top = window.mapToGlobal(window.rect().topLeft()).y()
    win_bottom = win_top + window.height()
    row_h = combo.view().sizeHintForRow(0)

    def popup_rect_within_window():
        popup_top = container.mapToGlobal(container.rect().topLeft()).y()
        assert win_top <= popup_top
        assert popup_top + container.height() <= win_bottom + 1
        assert container.height() <= window.height()

    # content-sized: search field + all listed rows, popup inside the window
    roots = combo.count()
    assert container.height() >= search.height() + roots * row_h
    popup_rect_within_window()

    # fewer rows -> shorter popup
    search.setText("011")
    qapp.processEvents()
    assert combo.count() == 1
    height_one = container.height()
    assert height_one >= search.height() + row_h
    search.setText("")  # back to the first level
    qapp.processEvents()
    height_roots = container.height()
    assert height_one < height_roots

    # many rows -> capped at the window bounds
    search.setText("0")  # matches many codes
    qapp.processEvents()
    assert combo.count() > roots
    popup_rect_within_window()
    combo.hidePopup()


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


def test_detail_panel_code_picker_retranslates_on_language_switch(window):
    """The combo's entry labels follow a language switch while the panel is open."""
    project = make_project(window)
    detail = open_project_tab(window, project)
    window.storage.add_line_item(project.id, "a", 2, 50.0, "011")
    detail.refresh()
    select_item_row(detail, 0)
    panel = detail.panel
    panel.code_combo.set_search_text("011")  # code search works in every language
    texts = [panel.code_combo.itemText(i) for i in range(panel.code_combo.count())]
    assert any("Land acquisition" in text for text in texts)

    set_language(GERMAN)
    try:
        detail.retranslate()
        texts = [
            panel.code_combo.itemText(i) for i in range(panel.code_combo.count())
        ]
        assert any("Grundstückserwerb" in text for text in texts)
        assert panel.selected_code() == "011"  # the selection is kept
    finally:
        set_language("en")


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

    assert detail.total_label.text() == "Total: $100.00"
    item_row = item_rows(detail)[0]
    assert item_row.text(3) == "$50.00"
    assert item_row.text(4) == "$100.00"


def test_detail_screen_amounts_follow_a_currency_change(window):
    """Changing the primary currency re-renders the detail tab's amounts."""
    project = make_project(window)
    window.storage.add_line_item(project.id, "a", 1, 10.0, "011")
    detail = open_project_tab(window, project)
    assert detail.total_label.text() == "Total: 10.00 CHF"

    window.storage.update_project(
        project.id, project.name, project.cbs_template_id, currency_code="EUR"
    )
    detail.project = window.storage.get_project(project.id)
    detail.refresh()
    assert detail.total_label.text() == "Total: 10.00 €"


def test_items_default_columns_hide_numeric_except_total(window):
    """By default Qty, Unit price, and Total in local currency are hidden; CBS code is first."""
    project = make_project(window)
    detail = open_project_tab(window, project)
    header = items_header(detail)
    hidden = [c for c in range(header.count()) if header.isSectionHidden(c)]
    assert hidden == [2, 3, 4]  # Qty, Unit price, Total in local currency
    assert not header.isSectionHidden(6)  # "Grand total" (project currency) visible
    assert header.visualIndex(0) == 0  # CBS code first


@pytest.mark.slow
def test_items_columns_dialog_applies_and_persists(tmp_path, qtbot, qapp, monkeypatch):
    """Accepting the dialog hides a column, stores it, and survives a restart."""
    settings = QSettings(str(tmp_path / "settings.ini"), QSettings.IniFormat)
    win = MainWindow(str(seeded_db_copy(tmp_path, "app.db")), settings=settings)
    qtbot.addWidget(win)
    project = make_project(win)
    detail = open_project_tab(win, project)

    def fill(dialog):
        items = {
            dialog.list.item(row).text(): dialog.list.item(row)
            for row in range(dialog.list.count())
        }
        code_item = items["CBS code"]
        assert code_item.checkState() == Qt.Checked
        code_item.setCheckState(Qt.Unchecked)
        assert code_item.checkState() == Qt.Checked  # the locked column stays checked
        items["Currency"].setCheckState(Qt.Unchecked)

    fake_dialog_exec(monkeypatch, ColumnsDialog, fill)
    detail.column_config.button.click()

    header = items_header(detail)
    assert header.isSectionHidden(5)  # Currency hidden
    assert not header.isSectionHidden(1)  # Description shown
    assert settings.value("columns/project-itemsVisible") == (
        "code,description"
    )
    win2 = restart_window(win, qtbot)
    detail2 = open_project_tab(win2, win2.storage.list_projects()[0])
    header2 = items_header(detail2)
    assert header2.isSectionHidden(5)
    assert not header2.isSectionHidden(1)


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
    header.moveSection(header.visualIndex(4), 1)  # Total in local currency to visual position 1
    qapp.processEvents()
    assert header.visualIndex(0) == 0  # CBS code still first
    assert win.settings.value("columns/project-itemsOrder") == (
        "code,total,description,qty,price,currency"
    )
    win2 = restart_window(win, qtbot)
    detail2 = open_project_tab(win2, win2.storage.list_projects()[0])
    header2 = items_header(detail2)
    assert header2.visualIndex(4) == 1  # Total in local currency still second
    assert header2.visualIndex(0) == 0  # CBS code still first


def test_items_locked_column_cannot_be_moved_from_first(window, qapp):
    """CBS code stays first when dragged away or another column moves forward."""
    project = make_project(window)
    detail = open_project_tab(window, project)
    header = items_header(detail)
    header.moveSection(header.visualIndex(0), 3)  # CBS code dragged away
    qapp.processEvents()
    assert header.visualIndex(0) == 0  # pulled back to the front

    header.moveSection(header.visualIndex(2), 0)  # Qty dragged to the front
    qapp.processEvents()
    assert header.visualIndex(0) == 0  # CBS code still first
    assert header.visualIndex(2) == 1  # Qty directly after it


def test_item_panel_labels_follow_the_active_language(window):
    """The line-item panel's labels are translated to German."""
    set_language(GERMAN)
    try:
        project = make_project(window)
        detail = open_project_tab(window, project)
        detail.add_item()
        panel = detail.panel
        assert panel.code_label.text() == "CBS-Code"
        assert panel.description_label.text() == "Beschreibung"  # "Description" in German
        assert panel.alloc_table.horizontalHeaderItem(panel.QUANTITY_COL).text() == "Menge"
        assert panel.price_label.text() == "Einzelpreis"
        assert panel.save_button.text() == "Speichern"
        assert panel.delete_button.text() == "Löschen"
        assert panel.notes_label.text() == "Notizen"  # "Notes" in German
    finally:
        set_language("en")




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
    assert panel.alloc_table.item(0, panel.TOTAL_LOCAL_COL).text() == "20.00 CHF"
    assert panel.alloc_table.item(0, panel.TOTAL_DEFAULT_COL).text() == "20.00 CHF"
    assert grand_total_texts(panel) == ("20.00 CHF", "20.00 CHF")

    # the computed cells are read-only and color-distinguished from editable ones
    local_cell = panel.alloc_table.item(0, panel.TOTAL_LOCAL_COL)
    qty_cell = panel.alloc_table.item(0, panel.QUANTITY_COL)
    assert not (local_cell.flags() & Qt.ItemFlag.ItemIsEditable)
    assert local_cell.background() != qty_cell.background()

    # the table height grows with the row count (fixed height = content height)
    assert panel.alloc_table.maximumHeight() > height_one_row
    assert panel.alloc_table.minimumHeight() == panel.alloc_table.maximumHeight()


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
        "Total in local currency",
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
    assert item_row.text(6) == "20.00 CHF"  # (Planning, Part A): 2 x 10
    assert item_row.text(7) == "20.00 CHF"  # phase Total: only the Planning allocation
    assert item_row.text(8) == "50.00 CHF"  # Grand total: all allocations (2+3) x 10
    entry_row = rows[2]  # the "011" entry row aggregates its subtree
    assert entry_row.text(6) == "20.00 CHF"
    assert entry_row.text(7) == "20.00 CHF"
    assert entry_row.text(8) == "50.00 CHF"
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
    assert item_row.text(6) == "10.00 CHF"  # (P1, A): 1 x 10
    assert item_row.text(7) == "-"  # (P1, B): nothing
    assert item_row.text(8) == "10.00 CHF"  # P1 Total
    assert item_row.text(9) == "-"  # (P2, A): nothing
    assert item_row.text(10) == "20.00 CHF"  # (P2, B): 2 x 10
    assert item_row.text(11) == "50.00 CHF"  # P2 Total: (P2,B) 20 + (P2,None) 30
    assert item_row.text(12) == "60.00 CHF"  # Grand total: all allocations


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
    assert item_row.text(7) == "10.00 CHF"  # phase Total includes the no-subproject row
    assert item_row.text(8) == "30.00 CHF"  # Grand total includes both rows


def test_tree_zero_and_missing_costs_shown_as_dash(window):
    """Missing or zero costs in the items tree are shown as "-": a
    (phase, subproject) column without allocation, a zero phase "Total",
    a zero "Grand total", and a zero "Total in local currency"."""
    project = make_project(window)
    phase = window.storage.create_phase(project.id, "Planning")
    sub = window.storage.create_subproject(project.id, "Part A")
    detail = open_project_tab(window, project)
    item = window.storage.add_line_item(project.id, "a", 2, 0.0, "011")  # zero total
    window.storage.set_allocations(item.id, [(phase.id, None, 2.0)])
    detail.refresh()
    item_row = item_rows(detail)[0]
    assert item_row.text(4) == "-"  # zero "Total in local currency"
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
    assert item_row.text(8) == "100.00 CHF"  # the whole quantity counts as unassigned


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
    assert item_row.text(6) == "20.00 CHF"
    assert item_row.text(7) == "20.00 CHF"


def test_tree_without_phases_or_subprojects_has_no_group_columns(window):
    """No phase/subproject group columns appear without phases/subprojects,
    but the "Grand total" column is always the last column."""
    project = make_project(window)
    detail = open_project_tab(window, project)
    window.storage.add_line_item(project.id, "a", 2, 50.0, "011")
    detail.refresh()
    assert tree_headers(detail.items_tree) == [
        "CBS code",
        "Description",
        "Qty",
        "Unit price",
        "Total in local currency",
        "Currency",
        "Grand total",
    ]
    assert detail.group_band.isHidden()  # no phases -> no band
    item_row = item_rows(detail)[0]
    assert item_row.text(6) == "100.00 CHF"  # Grand total carries the row total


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


def test_group_band_matches_header_background(window, qapp):
    """The phase band is painted like the tree's header row (the same lighter
    gray as the column captions), not in the darker button gray."""
    project = make_project(window)
    window.storage.create_phase(project.id, "Planning")
    window.storage.create_subproject(project.id, "Part A")
    detail = open_project_tab(window, project)
    window.storage.add_line_item(project.id, "a", 2, 10.0, "011")
    detail.refresh()
    band = detail.group_band
    header = detail.items_tree.header()
    assert not band.isHidden()
    qapp.processEvents()
    _label, x, width = band.group_rects()[0]
    col = 6  # the phase's first group column

    def modal_row_color(img, x0, x1, y):
        counts = {}
        for xx in range(x0, x1):
            name = img.pixelColor(xx, y).name()
            counts[name] = counts.get(name, 0) + 1
        return max(counts, key=counts.get)

    band_img = band.grab().toImage()
    header_img = header.grab().toImage()
    band_px = modal_row_color(band_img, x + 2, x + width - 2, band.height() // 2)
    hx = header.sectionViewportPosition(col)
    header_px = modal_row_color(
        header_img, hx + 2, hx + header.sectionSize(col) - 2, header.height() // 2
    )
    assert band_px == header_px  # same gray as the header captions
    button_color = band.palette().color(QPalette.ColorRole.Button).name()
    if button_color != header_px:
        assert band_px != button_color  # not the darker button gray


def test_phase_group_collapse_and_expand_via_band_click(window, qapp):
    """Clicking a phase's band span collapses the group to its "Total" column
    only — the subproject columns are removed from the layout (not hidden),
    so no gap appears; clicking again expands the group. The collapsed state
    survives a refresh."""
    project = make_project(window)
    phase = window.storage.create_phase(project.id, "Planning")
    sub = window.storage.create_subproject(project.id, "Part A")
    detail = open_project_tab(window, project)
    item = window.storage.add_line_item(project.id, "a", 2, 10.0, "011")
    window.storage.set_allocations(item.id, [(phase.id, sub.id, 2.0)])
    detail.refresh()
    tree = detail.items_tree
    header = tree.header()
    band = detail.group_band
    assert tree_headers(tree)[6:] == ["Part A", "Total", "Grand total"]

    def click_band_span():
        _label, x, width = band.group_rects()[0]
        QTest.mouseClick(
            band,
            Qt.MouseButton.LeftButton,
            Qt.KeyboardModifier.NoModifier,
            QPoint(x + width // 2, band.height() // 2),
        )
        qapp.processEvents()

    # collapse: the subproject column is gone, only the phase "Total" remains
    click_band_span()
    assert tree_headers(tree)[6:] == ["Total", "Grand total"]
    assert tree.columnCount() == 8  # 6 static + Total + Grand total
    total_col = 6
    assert not header.isSectionHidden(total_col)
    # no gap: the band span covers exactly the "Total" column and aligns with it
    _label, x, width = band.group_rects()[0]
    assert width == header.sectionSize(total_col)
    assert x == tree.frameWidth() + header.sectionViewportPosition(total_col)
    # the collapsed state survives a refresh
    detail.refresh()
    assert tree_headers(tree)[6:] == ["Total", "Grand total"]

    # expand again: all group columns are back, band span aligned again
    click_band_span()
    assert tree_headers(tree)[6:] == ["Part A", "Total", "Grand total"]
    _label, x, width = band.group_rects()[0]
    assert width == sum(header.sectionSize(c) for c in (6, 7))
    assert x == tree.frameWidth() + header.sectionViewportPosition(6)


def test_phase_toggle_button_sits_at_right_phase_boundary(window, qapp):
    """The [-]/[+] toggle button is aligned to the right edge of the phase
    span (the phase boundary), not next to the label text."""
    project = make_project(window)
    window.storage.create_phase(project.id, "Planning")
    window.storage.create_phase(project.id, "Execution")
    window.storage.create_subproject(project.id, "Part A")
    detail = open_project_tab(window, project)
    window.storage.add_line_item(project.id, "a", 2, 10.0, "011")
    detail.refresh()
    band = detail.group_band
    assert not band.isHidden()
    qapp.processEvents()
    rects = band.group_rects()
    assert [label for label, _x, _w in rects] == ["Planning", "Execution"]
    for index, (_label, x, width) in enumerate(rects):
        button = band.toggle_button_rect(index)
        assert button is not None
        # right-aligned at the span's right edge (4 px margin), not after the label
        assert button.x() + button.width() == x + width - 4
        assert button.x() > x + width // 2


def test_total_columns_are_bold_phase_totals_also_italic(window):
    """Phase "Total" and "Grand total" columns are bold (headers and cells);
    the phase "Total" columns are additionally italic."""
    project = make_project(window)
    phase = window.storage.create_phase(project.id, "Planning")
    sub = window.storage.create_subproject(project.id, "Part A")
    detail = open_project_tab(window, project)
    item = window.storage.add_line_item(project.id, "a", 2, 10.0, "011")
    window.storage.set_allocations(item.id, [(phase.id, sub.id, 2.0)])
    detail.refresh()
    tree = detail.items_tree
    header_item = tree.headerItem()
    total_col, grand_col = 7, 8
    phase_header_font = header_item.font(total_col)
    assert phase_header_font.bold() and phase_header_font.italic()
    grand_header_font = header_item.font(grand_col)
    assert grand_header_font.bold() and not grand_header_font.italic()
    item_row = item_rows(detail)[0]
    assert item_row.font(total_col).bold() and item_row.font(total_col).italic()
    assert item_row.font(grand_col).bold() and not item_row.font(grand_col).italic()
    # a plain group column is neither bold nor italic
    assert not header_item.font(6).bold() and not item_row.font(6).italic()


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


def test_alloc_table_column_alignment(window):
    """Phase/subproject headers and cells are left-aligned; the numeric columns
    (Quantity, totals) are right-aligned in header and cells."""
    project = make_project(window)
    make_phase_sub(window, project)
    detail = open_project_tab(window, project)
    detail.add_item()
    panel = detail.panel
    header = panel.alloc_table
    left = Qt.AlignmentFlag.AlignLeft
    right = Qt.AlignmentFlag.AlignRight
    for col in (panel.PHASE_COL, panel.SUBPROJECT_COL):
        assert header.horizontalHeaderItem(col).textAlignment() & left
        assert header.item(0, col).textAlignment() & left
    for col in (panel.QUANTITY_COL, panel.TOTAL_LOCAL_COL, panel.TOTAL_DEFAULT_COL):
        assert header.horizontalHeaderItem(col).textAlignment() & right
        assert header.item(0, col).textAlignment() & right
    # the totals row: label left, totals right
    totals_row = header.rowCount() - 1
    assert header.item(totals_row, panel.PHASE_COL).textAlignment() & left
    assert header.item(totals_row, panel.TOTAL_LOCAL_COL).textAlignment() & right
    assert header.item(totals_row, panel.TOTAL_DEFAULT_COL).textAlignment() & right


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
    assert grand_total_texts(panel) == ("20.00 CHF", "20.00 CHF")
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


def test_alloc_table_sits_below_the_notes_field(window):
    """The cost table is placed below the Notes text field in the panel layout."""
    project = make_project(window)
    detail = open_project_tab(window, project)
    detail.add_item()
    panel = detail.panel
    layout = panel.layout()
    assert layout.indexOf(panel.notes) < layout.indexOf(panel.alloc_table)


def test_alloc_table_below_notes_with_normal_gap(window):
    """The cost table sits below the Notes field with the panel's normal gap.

    The panel layout uses spacing 0 with explicit spacers where a gap is
    wanted; between the notes field and the table there is one spacer of the
    style-default height, as under the short description in the project
    detail view. The notes field is a push-mode field (drag grip at its bottom
    edge, no buffer pane).
    """
    project = make_project(window)
    detail = open_project_tab(window, project)
    detail.add_item()
    panel = detail.panel
    layout = panel.layout()
    assert layout.spacing() == 0
    spacer_index = layout.indexOf(panel.notes) + 1
    assert layout.indexOf(panel.alloc_table) == spacer_index + 1
    spacer = layout.itemAt(spacer_index).spacerItem()
    assert spacer is not None and spacer.sizeHint().height() > 0
    assert panel.notes.splitter is None  # push mode: no buffer pane
    assert panel.notes.handle is not None  # drag grip at the field's bottom edge
