"""Tests for the project detail screen: line items, CBS hierarchy, item panel, item columns."""
import pytest
from PySide6.QtCore import QSettings, Qt
from PySide6.QtWidgets import QAbstractItemView, QMessageBox, QToolButton, QTreeWidget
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
)

def test_detail_has_no_input_row(window):
    project = make_project(window)
    detail = open_project_tab(window, project)
    for attribute in ("desc_input", "code_combo", "qty_input", "price_input"):
        assert not hasattr(detail, attribute)


def test_detail_add_item_via_panel(window):
    """Add item opens the panel in create mode; Save adds the line item."""
    project = make_project(window)
    detail = open_project_tab(window, project)
    assert detail.title_label.text() == "Demo"
    assert detail.total_label.text() == "Total: 0.00 CHF"

    trigger_action(window, "Add item")
    panel = detail.panel
    assert not panel.isHidden() and panel.creating
    panel.description_input.setText("a")
    panel.qty_input.setText("2")
    panel.price_input.setText("50")
    panel._select_code("011")
    panel.save_button.click()
    assert detail.total_label.text() == "Total: 100.00 CHF"
    assert len(item_rows(detail)) == 1
    assert item_rows(detail)[0].text(1) == "a"  # text in the Description column
    assert not panel.creating  # switches to edit mode after saving

    trigger_action(window, "Add item")
    panel.description_input.setText("b")
    panel.qty_input.setText("3")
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
    panel.qty_input.setText("0")
    panel.price_input.setText("1")
    panel.save_button.click()
    assert window.storage.line_items_for_project(project.id) == []
    assert len(item_rows(detail)) == 0
    assert detail.total_label.text() == "Total: 0.00 CHF"
    assert "greater than zero" in panel.error_label.text()
    assert not panel.isHidden()  # the panel stays open on invalid input


def test_detail_panel_qty_defaults_to_one(window):
    """A new line item starts with Qty '1'; the total labels follow the price."""
    project = make_project(window)
    detail = open_project_tab(window, project)
    detail.add_item()
    panel = detail.panel
    assert panel.qty_input.text() == "1"
    assert panel.total_local_value.text() == ""  # no price yet
    assert panel.total_default_value.text() == ""
    panel.price_input.setText("50")
    assert panel.total_local_value.text() == "50.00 CHF"  # 1 x 50
    assert panel.total_default_value.text() == "50.00 CHF"


def test_detail_panel_notes_roundtrip(window):
    """Notes entered in the panel are stored and shown again in edit mode."""
    project = make_project(window)
    detail = open_project_tab(window, project)
    detail.add_item()
    panel = detail.panel
    assert panel.notes_edit.toPlainText() == ""  # empty for a new item
    panel.description_input.setText("a")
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
    total = panel.notes.splitter.height() - panel.notes.splitter.handleWidth()
    panel.notes.splitter.setSizes([260, total - 260])  # same effect as a user drag
    panel.notes.splitter.splitterMoved.emit(0, 1)
    saved = int(str(settings.value("itemPanel/notesHeight")))
    assert abs(saved - panel.notes.splitter.widget(0).height()) <= 2
    win2 = restart_window(win, qtbot)
    detail2 = open_project_tab(win2, win2.storage.list_projects()[0])
    detail2.add_item()
    win2.show()
    for _ in range(3):
        qapp.processEvents()
    pane = detail2.panel.notes.splitter.widget(0)
    assert abs(pane.height() - saved) <= 4


def test_detail_add_subproject_via_panel(window):
    """Add subproject opens the create panel; Save stores and lists it numbered."""
    project = make_project(window)
    detail = open_project_tab(window, project)
    assert tree_headers(detail.subprojects_tree) == ["No.", "Name", "Description"]
    assert detail.subprojects_label.text() == "Subprojects"
    assert tree_items(detail.subprojects_tree) == []

    trigger_action(window, "Add subproject")
    panel = detail.subproject_panel
    assert not panel.isHidden() and not detail.panel_container.isHidden()
    assert detail.panel.isHidden()  # the line-item panel stays hidden
    panel.name_input.setText("Part A")
    panel.description_edit.setPlainText("first part")
    panel.save_button.click()
    subs = window.storage.list_subprojects(project.id)
    assert [(s.name, s.description) for s in subs] == [("Part A", "first part")]
    assert detail.panel_container.isHidden()  # panel closed after save
    rows = tree_items(detail.subprojects_tree)
    assert len(rows) == 1
    assert rows[0].text(0) == "01"
    assert rows[0].text(1) == "Part A"
    assert rows[0].text(2) == "first part"
    assert rows[0].data(0, Qt.ItemDataRole.UserRole) == ("subproject", subs[0].id)

    # a second subproject gets the next number
    detail.add_subproject()
    detail.subproject_panel.name_input.setText("Part B")
    detail.subproject_panel.save_button.click()
    rows = tree_items(detail.subprojects_tree)
    assert [r.text(0) for r in rows] == ["01", "02"]
    assert [r.text(1) for r in rows] == ["Part A", "Part B"]


def test_detail_add_subproject_empty_name_shows_error(window):
    """Saving the subproject panel with an empty name creates nothing."""
    project = make_project(window)
    detail = open_project_tab(window, project)
    detail.add_subproject()
    panel = detail.subproject_panel
    panel.name_input.setText("   ")
    panel.save_button.click()
    assert window.storage.list_subprojects(project.id) == []
    assert "must not be empty" in panel.error_label.text()
    assert not panel.isHidden()  # the panel stays open on invalid input
    assert tree_items(detail.subprojects_tree) == []


def test_detail_lists_existing_subprojects_on_open(window):
    """Opening a project lists its subprojects numbered in the detail view."""
    project = make_project(window)
    window.storage.create_subproject(project.id, "Part A", "d1")
    window.storage.create_subproject(project.id, "Part B")
    detail = open_project_tab(window, project)
    rows = tree_items(detail.subprojects_tree)
    assert [(r.text(0), r.text(1), r.text(2)) for r in rows] == [
        ("01", "Part A", "d1"),
        ("02", "Part B", ""),
    ]


def test_subproject_ui_labels_follow_the_active_language(window):
    """The subprojects tree and the create panel are translated to German."""
    set_language(GERMAN)
    try:
        project = make_project(window)
        detail = open_project_tab(window, project)
        assert detail.subprojects_label.text() == "Unterprojekte"
        assert tree_headers(detail.subprojects_tree) == ["Nr.", "Name", "Beschreibung"]
        toolbar_action(window, "Unterprojekt hinzufügen")  # raises when missing
        detail.add_subproject()
        panel = detail.subproject_panel
        assert panel.name_label.text() == "Name"
        assert panel.description_label.text() == "Beschreibung"
        assert panel.save_button.text() == "Speichern"
    finally:
        set_language("en")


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
        "Total",
    ]
    # hierarchy 0 -> 01 -> 011 (entry) -> item row, all expanded
    rows = tree_items(tree)
    assert [row.text(0) for row in rows] == ["0", "01", "011", "011.01"]
    entry_row = rows[2]
    assert entry_row.text(1) == "Land acquisition"  # the CBS entry's title
    # entry rows aggregate exclusively in the default currency (column 6)
    assert entry_row.text(4) == ""
    assert entry_row.text(5) == ""
    assert entry_row.text(6) == "100.00 CHF"  # aggregated subtree total
    item_row = rows[3]
    assert item_row.text(0) == "011.01"  # a single item is numbered 01
    assert item_row.text(1) == "a"  # the item's text in the Description column
    assert item_row.text(2) == "2"
    assert item_row.text(3) == "50.00 CHF"
    assert item_row.text(4) == "100.00 CHF"  # total in the item's currency
    assert item_row.text(5) == "CHF"  # the item's currency
    assert item_row.text(6) == "100.00 CHF"  # converted total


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
    detail = open_project_tab(window, project)
    window.storage.add_line_item(project.id, "a", 2, 50.0, "011")
    detail.refresh()

    select_item_row(detail, 0)
    panel = detail.panel
    assert not panel.isHidden() and not panel.creating
    assert panel.item_id is not None
    assert panel.description_input.text() == "a"  # prefilled with the item's values
    assert panel.qty_input.text() == "2"
    assert panel.selected_code() == "011"

    panel.description_input.setText("edited")
    panel.qty_input.setText("1")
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

    detail.add_item()
    panel = detail.panel
    panel.qty_input.setText("2")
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
    # (entry rows aggregate in the default-currency column 6 only)
    assert by_code["01"].text(6) == "110.00 CHF"  # 100.00 + 10.00
    assert by_code["0"].text(6) == "110.00 CHF"
    assert by_code["011"].text(6) == "100.00 CHF"
    assert by_code["012"].text(6) == "10.00 CHF"
    # entry rows carry no Qty/Unit price/item-currency Total
    assert by_code["01"].text(2) == ""
    assert by_code["01"].text(3) == ""
    assert by_code["01"].text(4) == ""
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
    detail = open_project_tab(window, project)
    item = window.storage.add_line_item(project.id, "a", 2, 50.0, "011")
    row = window.storage._session.get(LineItemRow, item.id)
    row.cbs_code = "01"
    window.storage._session.commit()
    detail.refresh()

    select_item_row(detail, 0)
    panel = detail.panel
    assert panel.selected_code() == "01"  # the legacy code stays selected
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
    detail = open_project_tab(window, project)
    detail.add_item()
    panel = detail.panel
    assert panel.selected_code() == ""
    assert panel.code_combo.lineEdit().text() == ""
    panel.description_input.setText("a")
    panel.qty_input.setText("2")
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
    assert not header.isSectionHidden(6)  # Total (project currency) visible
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
        "code,description,total_default"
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
        "code,total,description,qty,price,currency,total_default"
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
        assert panel.qty_label.text() == "Menge"
        assert panel.price_label.text() == "Einzelpreis"
        assert panel.save_button.text() == "Speichern"
        assert panel.delete_button.text() == "Löschen"
        assert panel.notes_label.text() == "Notizen"  # "Notes" in German
    finally:
        set_language("en")


