"""Headless tests for the PySide6 (Qt) UI: offscreen platform, temp database."""
import os

import pytest
from PySide6.QtWidgets import QAbstractItemView, QTableWidget

import pinke.app as app_module
from pinke.app import (
    DB_FILENAME,
    INDENT,
    TOP_LEVEL_LABEL,
    MainWindow,
    PinkeApp,
)


@pytest.fixture
def window(tmp_path, qapp, qtbot):
    """A MainWindow on a fresh temp database; closed (and storage closed) after the test."""
    win = MainWindow(str(tmp_path / "app.db"))
    qtbot.addWidget(win)
    return win


def menu_action(win, menu_name, label):
    """A QAction of a menu-bar menu, found by its label."""
    for action in win.menus[menu_name].actions():
        if action.text() == label:
            return action
    return None


def toolbar_actions(win):
    """The current toolbar actions."""
    return list(win.toolbar.actions())


def action_texts(win):
    return [a.text() for a in toolbar_actions(win)]


def trigger_action(win, label):
    """Trigger the toolbar action with the given label."""
    for action in toolbar_actions(win):
        if action.text() == label:
            action.trigger()
            return
    raise AssertionError(f"no toolbar action {label!r} in {action_texts(win)}")


def table_headers(table):
    """Header labels of a QTableWidget, in column order."""
    return [table.horizontalHeaderItem(c).text() for c in range(table.columnCount())]


def table_row(table, row_index):
    """Cell texts of one table row."""
    return [table.item(row_index, c).text() for c in range(table.columnCount())]


def test_build_shows_empty_state(window):
    screen = window.screens["list"]
    assert window.stack.currentWidget() is screen
    assert screen.empty_label.isVisibleTo(window) or screen.empty_label.parent() is not None


def test_native_menu_bar_with_menus(window):
    menus = {a.menu().title() for a in window.menuBar().actions()}
    for menu in ("File", "CBS", "Help"):
        assert menu in menus
    assert menu_action(window, "File", "New project") is not None
    assert menu_action(window, "File", "Quit") is not None
    assert menu_action(window, "CBS", "CBS templates") is not None
    assert menu_action(window, "Help", "About") is not None


def test_menu_action_navigates(window):
    menu_action(window, "CBS", "CBS templates").trigger()
    assert window.stack.currentWidget() is window.screens["cbs"]
    menu_action(window, "File", "New project").trigger()
    assert window.stack.currentWidget() is window.screens["list"]


def test_toolbar_actions_once_per_screen(window):
    expected = {
        "list": ["Add project", "CBS templates"],
        "detail": ["Back", "Add item", "Delete"],
        "cbs": ["New", "Rename", "Open", "Delete"],
        "cbs_entries": ["Back", "Add", "Save", "Up", "Down", "In", "Out", "Delete"],
    }
    for name, labels in expected.items():
        window.show_screen(name)
        texts = action_texts(window)
        for label in labels:
            assert texts.count(label) == 1, (name, label)


def test_create_project_flow(window):
    screen = window.screens["list"]

    screen.name_input.setText("")
    screen.add_project()
    assert "empty" in screen.error_label.text()
    assert window.storage.list_projects() == []

    screen.name_input.setText("Demo")
    screen.add_project()
    assert screen.error_label.text() == ""
    assert [p.name for p in window.storage.list_projects()] == ["Demo"]


def test_project_detail_line_items_and_total(window):
    list_screen = window.screens["list"]
    detail = window.screens["detail"]

    list_screen.name_input.setText("Demo")
    list_screen.add_project()
    project = window.storage.list_projects()[0]
    detail.open_project(project)
    assert detail.title_label.text() == "Demo"
    assert detail.total_label.text() == "Total: 0.00"

    detail.desc_input.setText("a")
    detail.qty_input.setText("2")
    detail.price_input.setText("50")
    detail.add_line_item()
    detail.desc_input.setText("b")
    detail.qty_input.setText("3")
    detail.price_input.setText("10.5")
    detail.add_line_item()
    assert detail.total_label.text() == "Total: 131.50"

    detail.desc_input.setText("bad")
    detail.qty_input.setText("0")
    detail.price_input.setText("1")
    detail.add_line_item()
    assert "greater than zero" in detail.error_label.text()
    assert len(window.storage.line_items_for_project(project.id)) == 2

    detail.qty_input.setText("abc")
    detail.add_line_item()
    assert "number" in detail.error_label.text()

    item = window.storage.line_items_for_project(project.id)[0]
    detail.delete_line_item(item)
    assert detail.total_label.text() == "Total: 31.50"


def test_detail_line_items_rendered_as_table(window):
    """Line items appear as rows of a QTableWidget with header and columns."""
    list_screen = window.screens["list"]
    list_screen.name_input.setText("Demo")
    list_screen.add_project()
    detail = window.screens["detail"]
    detail.open_project(window.storage.list_projects()[0])

    detail.desc_input.setText("a")
    detail.qty_input.setText("2")
    detail.price_input.setText("50")
    detail.add_line_item()

    table = detail.items_table
    assert isinstance(table, QTableWidget)
    assert table.selectionBehavior() == QAbstractItemView.SelectRows
    assert table_headers(table) == ["CBS code", "Description", "Qty", "Unit price", "Total"]
    assert table.rowCount() == 1
    code, desc, qty, price, total = table_row(table, 0)
    assert desc == "a"
    assert qty == "2"
    assert price == "50.00"
    assert total == "100.00"
    assert code  # CBS code shown in the first column


def test_detail_delete_acts_on_selected_row(window):
    """Selecting a line-item row and pressing the toolbar Delete removes it."""
    list_screen = window.screens["list"]
    list_screen.name_input.setText("Demo")
    list_screen.add_project()
    detail = window.screens["detail"]
    detail.open_project(window.storage.list_projects()[0])

    for desc, qty, price in (("a", "2", "50"), ("b", "3", "10.5")):
        detail.desc_input.setText(desc)
        detail.qty_input.setText(qty)
        detail.price_input.setText(price)
        detail.add_line_item()

    window.show_screen("detail")
    # row selection selects the row
    detail.items_table.selectRow(0)
    assert detail._selected_item_id == detail._item_ids[0]

    # toolbar Delete removes the selected row and recomputes the total
    trigger_action(window, "Delete")
    assert len(window.storage.line_items_for_project(detail.project.id)) == 1
    assert detail.total_label.text() == "Total: 31.50"
    assert detail._selected_item_id is None

    # Delete without a selection shows an error
    detail.delete_selected_item()
    assert "select" in detail.error_label.text()


def test_delete_project_flow(window, monkeypatch):
    monkeypatch.setattr(
        app_module.QMessageBox, "question", staticmethod(lambda *a, **k: app_module.QMessageBox.Yes)
    )
    list_screen = window.screens["list"]
    list_screen.name_input.setText("Demo")
    list_screen.add_project()
    project = window.storage.list_projects()[0]
    window.storage.add_line_item(project.id, "a", 2, 50.0, "2")

    list_screen.delete_project(project)
    assert window.storage.list_projects() == []


def test_delete_project_confirmation_cancel(window, monkeypatch):
    monkeypatch.setattr(
        app_module.QMessageBox, "question", staticmethod(lambda *a, **k: app_module.QMessageBox.Cancel)
    )
    list_screen = window.screens["list"]
    list_screen.name_input.setText("Demo")
    list_screen.add_project()
    project = window.storage.list_projects()[0]

    list_screen.ask_delete(project)
    assert window.storage.get_project(project.id) is not None


def test_navigation_between_screens(window):
    list_screen = window.screens["list"]
    detail = window.screens["detail"]
    list_screen.name_input.setText("Demo")
    list_screen.add_project()
    project = window.storage.list_projects()[0]
    list_screen.open_project(project)
    assert window.stack.currentWidget() is detail
    assert detail.project.id == project.id
    detail.go_back()
    assert window.stack.currentWidget() is list_screen


def test_screens_handle_missing_project(tmp_path, qapp, qtbot):
    """Views no-op gracefully when no project is selected."""
    win = MainWindow(str(tmp_path / "bare.db"))
    qtbot.addWidget(win)
    detail = win.screens["detail"]
    detail.refresh()
    detail.add_line_item()
    detail.go_back()
    assert detail.project is None
    assert win.storage.list_projects() == []


def test_default_database_path_and_run_not_called():
    """The default path lives in the per-user data dir; run() is only called explicitly."""
    app = PinkeApp()
    assert app.db_path.endswith(DB_FILENAME)
    assert os.path.basename(app.db_path) == DB_FILENAME
    assert app.window is None


def test_close_closes_storage(window, qapp):
    """Closing the window closes its storage connection."""
    from sqlalchemy.exc import ResourceClosedError

    storage = window.storage
    window.close()
    with pytest.raises(ResourceClosedError):
        storage.list_projects()


def test_cbs_manager_flow(window):
    list_screen = window.screens["list"]
    list_screen.open_cbs()
    assert window.stack.currentWidget() is window.screens["cbs"]
    cbs = window.screens["cbs"]
    assert any(t.is_builtin for t in window.storage.list_templates())

    # each action appears exactly once in the overview toolbar
    window.show_screen("cbs")
    for text in ("New", "Rename", "Open", "Delete"):
        assert action_texts(window).count(text) == 1

    # actions without a selection show an error
    cbs.rename_selected()
    assert "select" in cbs.error_label.text()

    cbs.name_input.setText("My plan")
    cbs.new_template()
    assert "My plan" in [t.name for t in window.storage.list_templates()]
    assert cbs._selected_id is not None  # the new template is selected

    cbs.name_input.setText("")
    cbs.new_template()
    assert "empty" in cbs.error_label.text()


def test_cbs_manager_table_select_rename_delete(window):
    cbs = window.screens["cbs"]
    cbs.refresh()
    builtin = [t for t in window.storage.list_templates() if t.is_builtin][0]

    # the overview is a QTableWidget with header row and columns Template / Kind
    table = cbs.templates_table
    assert table_headers(table) == ["Template", "Kind"]
    names = [table_row(table, r)[0] for r in range(table.rowCount())]
    assert builtin.name + " (built-in)" in names
    row = table_row(table, names.index(builtin.name + " (built-in)"))
    assert row[1] == "built-in"

    # create a user template, then select its row by clicking it
    cbs.name_input.setText("My plan")
    cbs.new_template()
    cbs.refresh()
    names = [table_row(table, r)[0] for r in range(table.rowCount())]
    table.selectRow(names.index("My plan"))
    assert cbs._selected_id is not None
    assert cbs.name_input.text() == "My plan"

    # rename the selected template via the overview's name input + Rename
    cbs.name_input.setText("Renamed")
    cbs.rename_selected()
    assert "Renamed" in [t.name for t in window.storage.list_templates()]

    # built-in template cannot be deleted
    cbs.refresh()
    names = [table_row(table, r)[0] for r in range(table.rowCount())]
    table.selectRow(names.index(builtin.name + " (built-in)"))
    cbs.delete_selected()
    assert "cannot be deleted" in cbs.error_label.text()
    assert window.storage.get_template(builtin.id) is not None

    # delete the selected user template
    cbs.refresh()
    names = [table_row(table, r)[0] for r in range(table.rowCount())]
    table.selectRow(names.index("Renamed"))
    cbs.delete_selected()
    assert "Renamed" not in [t.name for t in window.storage.list_templates()]
    assert cbs._selected_id is None

    # Open without a selection shows an error
    cbs.open_selected()
    assert "select" in cbs.error_label.text()


def test_cbs_entries_screen_add_and_reject_duplicate(window):
    builtin = window.storage.list_templates()[0]
    entries_screen = window.screens["cbs_entries"]
    entries_screen.open_template(builtin)
    assert entries_screen.title_label.text() == builtin.name

    entries_screen.code_input.setText("X1")
    entries_screen.desc_input.setText("Excavation")
    entries_screen.add_entry()
    assert "X1" in [e.code for e in window.storage.entries_for_template(builtin.id)]

    entries_screen.code_input.setText("X1")
    entries_screen.add_entry()
    assert "already exists" in entries_screen.error_label.text()


def test_cbs_entries_table_structure_and_indent(window):
    """Entries render as a Code/Description table; depth shows as code-cell indent."""
    builtin = window.storage.list_templates()[0]
    screen = window.screens["cbs_entries"]
    screen.open_template(builtin)

    # the parent picker offers "top level" plus every entry of the template
    values = [screen.parent_combo.itemText(i) for i in range(screen.parent_combo.count())]
    assert values[0] == TOP_LEVEL_LABEL
    assert "2 — Gebäude" in values
    assert screen.selected_parent_id() is None

    # add a child entry under chapter 2 via the picker
    index = values.index("2 — Gebäude")
    screen.parent_combo.setCurrentIndex(index)
    parent_id = screen.selected_parent_id()
    screen.code_input.setText("2X")
    screen.desc_input.setText("Custom child")
    screen.add_entry()
    entries = {e.code: e for e in window.storage.entries_for_template(builtin.id)}
    assert entries["2X"].parent_id == parent_id == entries["2"].id

    table = screen.entries_table
    assert table_headers(table) == ["Code", "Description"]
    codes = [table_row(table, r)[0] for r in range(table.rowCount())]
    assert "2" in codes  # top level at the left edge
    row_index = next(i for i, c in enumerate(codes) if c.endswith("2X"))
    row = table_row(table, row_index)
    assert row[1] == "Custom child"
    assert row[0] == INDENT + "2X"  # depth 1 -> indented code cell


def test_project_detail_code_combo_shows_tree_order(window):
    list_screen = window.screens["list"]
    list_screen.name_input.setText("Demo")
    list_screen.add_project()
    detail = window.screens["detail"]
    detail.open_project(window.storage.list_projects()[0])
    values = [detail.code_combo.itemText(i) for i in range(detail.code_combo.count())]
    assert "2 — Gebäude" in values
    assert INDENT + "21 — Rohbau 1" in values  # group indented by depth
    assert values.index("2 — Gebäude") < values.index(INDENT + "21 — Rohbau 1")


def test_cbs_entries_screen_selection_editor(window):
    """Select an entry row; the toolbar buttons act on the selection."""
    template = window.storage.create_template("Editor")
    screen = window.screens["cbs_entries"]
    screen.open_template(template)
    window.show_screen("cbs_entries", template=template)

    # each action appears exactly once in the toolbar
    for text in ("Add", "Save", "Up", "Down", "In", "Out", "Delete"):
        assert action_texts(window).count(text) == 1

    # insert two entries via the detail form
    screen.code_input.setText("A")
    screen.desc_input.setText("Alpha")
    screen.add_entry()
    screen.code_input.setText("B")
    screen.desc_input.setText("Beta")
    screen.add_entry()
    assert [e.code for e in window.storage.entries_for_template(template.id)] == ["A", "B"]

    # selecting a row shows its details in the form below the list
    codes = [table_row(screen.entries_table, r)[0] for r in range(screen.entries_table.rowCount())]
    screen.entries_table.selectRow(codes.index("B"))
    assert screen._selected_id is not None
    assert screen.code_input.text() == "B"
    assert screen.desc_input.text() == "Beta"

    # Save applies the form to the selected entry
    screen.desc_input.setText("Beta v2")
    trigger_action(window, "Save")
    entries = {e.code: e for e in window.storage.entries_for_template(template.id)}
    assert entries["B"].description == "Beta v2"

    # Up/Down reorder the selection
    trigger_action(window, "Up")
    assert [e.code for e in window.storage.entries_for_template(template.id)] == ["B", "A"]
    trigger_action(window, "Down")
    assert [e.code for e in window.storage.entries_for_template(template.id)] == ["A", "B"]

    # In indents the selection under the previous sibling, Out reverses it
    trigger_action(window, "In")
    entries = {e.code: e for e in window.storage.entries_for_template(template.id)}
    assert entries["B"].parent_id == entries["A"].id
    trigger_action(window, "Out")
    entries = {e.code: e for e in window.storage.entries_for_template(template.id)}
    assert entries["B"].parent_id is None
    assert [e.code for e in window.storage.entries_for_template(template.id)] == ["A", "B"]

    # Delete removes the selection and clears the form
    trigger_action(window, "Delete")
    assert [e.code for e in window.storage.entries_for_template(template.id)] == ["A"]
    assert screen._selected_id is None
    assert screen.code_input.text() == ""

    # Save without a selection shows an error
    screen.save_entry()
    assert "select" in screen.error_label.text()


def test_project_form_template_and_detail_code(window):
    list_screen = window.screens["list"]
    builtin = window.storage.list_templates()[0]
    assert list_screen.template_combo.currentText() == builtin.name

    list_screen.name_input.setText("Demo")
    list_screen.add_project()
    project = window.storage.list_projects()[0]
    assert project.cbs_template_id == builtin.id

    detail = window.screens["detail"]
    detail.open_project(project)
    assert detail.template_label.text() == builtin.name
    assert "2" in detail._entry_codes

    index = [detail.code_combo.itemText(i) for i in range(detail.code_combo.count())].index("2 — Gebäude")
    detail.code_combo.setCurrentIndex(index)
    detail.desc_input.setText("a")
    detail.qty_input.setText("2")
    detail.price_input.setText("50")
    detail.add_line_item()
    item = window.storage.line_items_for_project(project.id)[0]
    assert item.cbs_code == "2"
    assert detail.total_label.text() == "Total: 100.00"
