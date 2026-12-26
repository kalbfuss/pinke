"""Headless tests for the Kivy UI: build the app without opening a window."""
import os
from sqlalchemy.exc import ResourceClosedError
from unittest.mock import Mock

import pytest
from kivy.core.window import Window
from kivy.uix.button import Button

import pinke.app as app_module
from pinke.app import (
    DB_FILENAME,
    PinkeApp,
    ProjectDetailScreen,
    ProjectListScreen,
)
from pinke.theme import BACKGROUND, INDENT_WIDTH, SELECTED_COLOR, Table


def make_app(tmp_path):
    app = PinkeApp(db_path=str(tmp_path / "app.db"))
    root = app.build()
    return app, root


def find_button(widget, text):
    """Find a button by its text in a Kivy widget tree."""
    if isinstance(widget, Button) and widget.text == text:
        return widget
    for child in widget.children:
        match = find_button(child, text)
        if match is not None:
            return match
    return None


def count_buttons(widget, text):
    """Count buttons with the given text in a Kivy widget tree."""
    count = 1 if isinstance(widget, Button) and widget.text == text else 0
    for child in widget.children:
        count += count_buttons(child, text)
    return count


def table_rows(table):
    """Rows of a theme.Table in visual order (first row is the header)."""
    ncols = len(table.weights)
    cells = list(reversed(table.children))
    return [cells[i : i + ncols] for i in range(0, len(cells), ncols)]


def test_build_shows_empty_state(tmp_path):
    app, root = make_app(tmp_path)
    screen = root.get_screen("list")
    assert screen.empty_label.parent is not None
    assert root.current == "list"


def test_window_background_uses_theme(tmp_path):
    make_app(tmp_path)
    assert list(Window.clearcolor) == list(BACKGROUND)


def test_app_bar_with_menus_on_all_screens(tmp_path):
    app, root = make_app(tmp_path)
    for name in ("list", "detail", "cbs", "cbs_entries"):
        screen = root.get_screen(name)
        assert screen.app_bar is not None
        for menu in ("File", "CBS", "Help"):
            assert find_button(screen.app_bar, menu) is not None
        assert set(screen.app_bar.dropdowns) == {"File", "CBS", "Help"}
    list_screen = root.get_screen("list")
    assert find_button(list_screen.app_bar.dropdowns["File"], "New project") is not None
    assert find_button(list_screen.app_bar.dropdowns["File"], "Quit") is not None
    assert find_button(list_screen.app_bar.dropdowns["CBS"], "CBS templates") is not None
    assert find_button(list_screen.app_bar.dropdowns["Help"], "About") is not None


def test_menu_action_navigates(tmp_path):
    app, root = make_app(tmp_path)
    list_screen = root.get_screen("list")
    find_button(list_screen.app_bar.dropdowns["CBS"], "CBS templates").dispatch("on_release")
    assert root.current == "cbs"
    cbs = root.get_screen("cbs")
    find_button(cbs.app_bar.dropdowns["File"], "New project").dispatch("on_release")
    assert root.current == "list"


def test_toolbar_buttons_once_per_screen(tmp_path):
    app, root = make_app(tmp_path)
    expected = {
        "list": ["Add project", "CBS templates"],
        "detail": ["Back", "Add item"],
        "cbs": ["New", "Rename", "Open", "Delete"],
        "cbs_entries": ["Back", "Add", "Save", "Up", "Down", "In", "Out", "Delete"],
    }
    for name, labels in expected.items():
        screen = root.get_screen(name)
        for label in labels:
            assert count_buttons(screen.toolbar, label) == 1, (name, label)


def test_create_project_flow(tmp_path):
    app, root = make_app(tmp_path)
    screen = root.get_screen("list")

    screen.name_input.text = ""
    screen.add_project()
    assert "empty" in screen.error_label.text
    assert app.storage.list_projects() == []

    screen.name_input.text = "Demo"
    screen.add_project()
    assert screen.error_label.text == ""
    assert [p.name for p in app.storage.list_projects()] == ["Demo"]
    assert screen.empty_label.parent is None


def test_project_detail_line_items_and_total(tmp_path):
    app, root = make_app(tmp_path)
    list_screen = root.get_screen("list")
    detail = root.get_screen("detail")

    list_screen.name_input.text = "Demo"
    list_screen.add_project()
    project = app.storage.list_projects()[0]
    detail.open_project(project)
    assert detail.title_label.text == "Demo"
    assert detail.total_label.text == "Total: 0.00"

    detail.desc_input.text = "a"
    detail.qty_input.text = "2"
    detail.price_input.text = "50"
    detail.add_line_item()
    detail.desc_input.text = "b"
    detail.qty_input.text = "3"
    detail.price_input.text = "10.5"
    detail.add_line_item()
    assert detail.total_label.text == "Total: 131.50"

    detail.desc_input.text = "bad"
    detail.qty_input.text = "0"
    detail.price_input.text = "1"
    detail.add_line_item()
    assert "greater than zero" in detail.error_label.text
    assert len(app.storage.line_items_for_project(project.id)) == 2

    detail.qty_input.text = "abc"
    detail.add_line_item()
    assert "number" in detail.error_label.text

    item = app.storage.line_items_for_project(project.id)[0]
    detail.delete_line_item(item)
    assert detail.total_label.text == "Total: 31.50"


def test_detail_line_items_rendered_as_table(tmp_path):
    """Line items appear as rows of a table with a header row and columns."""
    app, root = make_app(tmp_path)
    list_screen = root.get_screen("list")
    list_screen.name_input.text = "Demo"
    list_screen.add_project()
    detail = root.get_screen("detail")
    detail.open_project(app.storage.list_projects()[0])

    detail.desc_input.text = "a"
    detail.qty_input.text = "2"
    detail.price_input.text = "50"
    detail.add_line_item()

    table = detail.items_table
    assert isinstance(table, Table)
    assert table.cols == 6
    rows = table_rows(table)
    assert [c.text for c in rows[0]] == ["CBS code", "Description", "Qty", "Unit price", "Total", ""]
    assert len(rows) == 2  # header + one item
    item_row = rows[1]
    assert item_row[1].text == "a"
    assert item_row[2].text == "2"
    assert item_row[3].text == "50.00"
    assert item_row[4].text == "100.00"
    assert isinstance(item_row[5], Button) and item_row[5].text == "Delete"


def test_delete_project_flow(tmp_path):
    app, root = make_app(tmp_path)
    list_screen = root.get_screen("list")
    list_screen.name_input.text = "Demo"
    list_screen.add_project()
    project = app.storage.list_projects()[0]
    app.storage.add_line_item(project.id, "a", 2, 50.0, "2")

    list_screen.delete_project(project)
    assert app.storage.list_projects() == []
    assert list_screen.empty_label.parent is not None


def test_navigation_between_screens(tmp_path):
    app, root = make_app(tmp_path)
    list_screen = root.get_screen("list")
    detail = root.get_screen("detail")
    list_screen.name_input.text = "Demo"
    list_screen.add_project()
    project = app.storage.list_projects()[0]
    list_screen.open_project(project)
    assert root.current == "detail"
    assert detail.project.id == project.id
    detail.go_back()
    assert root.current == "list"


def test_screens_handle_missing_manager_and_project(storage):
    """Screens no-op when no manager or selected project is available."""
    list_screen = ProjectListScreen(storage)
    project = storage.create_project("Demo")
    list_screen.open_project(project)

    detail = ProjectDetailScreen(storage)
    detail.refresh()
    detail.add_line_item()
    detail.go_back()

    assert detail.project is None
    assert storage.line_items_for_project(project.id) == []


def test_delete_confirmation_dialog_cancel_and_confirm(tmp_path, monkeypatch):
    """Cancel preserves a project; confirmation deletes it and closes the popup."""
    popup = Mock()

    def popup_factory(**kwargs):
        """Return a popup double exposing its real content widget."""
        popup.content = kwargs["content"]
        return popup

    monkeypatch.setattr(app_module, "Popup", Mock(side_effect=popup_factory))
    app, root = make_app(tmp_path)
    list_screen = root.get_screen("list")
    list_screen.name_input.text = "Demo"
    list_screen.add_project()
    project = app.storage.list_projects()[0]

    list_screen.ask_delete(project)
    popup.open.assert_called_once_with()
    cancel = find_button(popup.content, "Cancel")
    assert cancel is not None
    cancel.dispatch("on_release")
    popup.dismiss.assert_called_once_with()
    assert app.storage.get_project(project.id) is not None

    popup.reset_mock()
    list_screen.ask_delete(project)
    confirm = find_button(popup.content, "Yes")
    assert confirm is not None
    confirm.dispatch("on_release")
    popup.dismiss.assert_called_once_with()
    assert app.storage.get_project(project.id) is None
    app.on_stop()


def test_default_database_path_and_stop_without_build():
    """The default path uses Kivy's data directory and stop tolerates no storage."""
    app = PinkeApp()
    assert app.db_path == os.path.join(app.user_data_dir, DB_FILENAME)
    assert app.storage is None
    app.on_stop()


def test_on_stop_closes_storage(tmp_path):
    """Stopping a built app closes its storage connection."""
    app, _ = make_app(tmp_path)
    storage = app.storage
    app.on_stop()
    with pytest.raises(ResourceClosedError):
        storage.list_projects()


def test_cbs_manager_flow(tmp_path):
    app, root = make_app(tmp_path)
    list_screen = root.get_screen("list")
    list_screen.open_cbs()
    assert root.current == "cbs"
    cbs = root.get_screen("cbs")
    assert any(t.is_builtin for t in app.storage.list_templates())

    # each action button appears exactly once in the overview toolbar
    for text in ("New", "Rename", "Open", "Delete"):
        assert count_buttons(cbs.toolbar, text) == 1

    # actions without a selection show an error
    cbs.rename_selected()
    assert "select" in cbs.error_label.text

    cbs.name_input.text = "My plan"
    cbs.new_template()
    assert "My plan" in [t.name for t in app.storage.list_templates()]
    assert cbs._selected_id is not None  # the new template is selected

    cbs.name_input.text = ""
    cbs.new_template()
    assert "empty" in cbs.error_label.text


def test_cbs_manager_table_select_rename_delete(tmp_path):
    app, root = make_app(tmp_path)
    cbs = root.get_screen("cbs")
    cbs.refresh()
    builtin = [t for t in app.storage.list_templates() if t.is_builtin][0]

    # the overview is a table with header row and columns Template / Kind
    table = cbs.templates_table
    assert isinstance(table, Table) and table.cols == 2
    rows = table_rows(table)
    assert [c.text for c in rows[0]] == ["Template", "Kind"]
    assert any(r[0].text == builtin.name + " (built-in)" for r in rows[1:])

    # create and select a user template by clicking its name cell
    cbs.name_input.text = "My plan"
    cbs.new_template()
    find_button(cbs.templates_table, "My plan").dispatch("on_release")
    assert cbs._selected_id is not None
    row = next(r for r in table_rows(cbs.templates_table)[1:] if r[0].text == "My plan")
    assert all(list(c.background_color) == list(SELECTED_COLOR) for c in row)
    assert cbs.name_input.text == "My plan"

    # rename the selected template via the overview's name input + Rename
    cbs.name_input.text = "Renamed"
    cbs.rename_selected()
    assert "Renamed" in [t.name for t in app.storage.list_templates()]

    # built-in template cannot be deleted
    find_button(cbs.templates_table, builtin.name + " (built-in)").dispatch("on_release")
    cbs.delete_selected()
    assert "cannot be deleted" in cbs.error_label.text
    assert app.storage.get_template(builtin.id) is not None

    # delete the selected user template
    find_button(cbs.templates_table, "Renamed").dispatch("on_release")
    cbs.delete_selected()
    assert "Renamed" not in [t.name for t in app.storage.list_templates()]
    assert cbs._selected_id is None

    # Open without a selection shows an error
    cbs.open_selected()
    assert "select" in cbs.error_label.text


def test_cbs_entries_screen_add_and_reject_duplicate(tmp_path):
    app, root = make_app(tmp_path)
    builtin = app.storage.list_templates()[0]
    entries_screen = root.get_screen("cbs_entries")
    entries_screen.open_template(builtin)
    assert entries_screen.title_label.text == builtin.name

    entries_screen.code_input.text = "X1"
    entries_screen.desc_input.text = "Excavation"
    entries_screen.add_entry()
    assert "X1" in [e.code for e in app.storage.entries_for_template(builtin.id)]

    entries_screen.code_input.text = "X1"
    entries_screen.add_entry()
    assert "already exists" in entries_screen.error_label.text


def test_cbs_entries_table_structure_and_indent(tmp_path):
    """Entries render as a Code/Description table; depth shows as code-cell indent."""
    app, root = make_app(tmp_path)
    builtin = app.storage.list_templates()[0]
    screen = root.get_screen("cbs_entries")
    screen.open_template(builtin)

    # the parent picker offers "top level" plus every entry of the template
    values = list(screen.parent_spinner.values)
    assert values[0] == "top level"
    assert "2 — Gebäude" in values
    assert screen.selected_parent_id() is None

    # add a child entry under chapter 2 via the picker
    screen.parent_spinner.text = "2 — Gebäude"
    parent_id = screen.selected_parent_id()
    screen.code_input.text = "2X"
    screen.desc_input.text = "Custom child"
    screen.add_entry()
    entries = {e.code: e for e in app.storage.entries_for_template(builtin.id)}
    assert entries["2X"].parent_id == parent_id == entries["2"].id

    table = screen.entries_table
    assert isinstance(table, Table) and table.cols == 2
    rows = table_rows(table)
    assert [c.text for c in rows[0]] == ["Code", "Description"]
    row = next(r for r in rows[1:] if r[0].text == "2X")
    assert row[1].text == "Custom child"
    assert row[0].padding[0] == INDENT_WIDTH  # depth 1 -> indented code cell
    assert row[0].halign == "left" and row[1].halign == "left"


def test_project_detail_code_spinner_shows_tree_order(tmp_path):
    app, root = make_app(tmp_path)
    list_screen = root.get_screen("list")
    list_screen.name_input.text = "Demo"
    list_screen.add_project()
    detail = root.get_screen("detail")
    detail.open_project(app.storage.list_projects()[0])
    values = list(detail.code_spinner.values)
    assert "2 — Gebäude" in values
    assert "    21 — Rohbau 1" in values  # group indented by depth
    assert values.index("2 — Gebäude") < values.index("    21 — Rohbau 1")


def test_cbs_entries_screen_selection_editor(tmp_path):
    """Select an entry row; the toolbar buttons act on the selection."""
    app, root = make_app(tmp_path)
    template = app.storage.create_template("Editor")
    screen = root.get_screen("cbs_entries")
    screen.open_template(template)

    # each action button appears exactly once in the toolbar
    for text in ("Add", "Save", "Up", "Down", "In", "Out", "Delete"):
        assert count_buttons(screen.toolbar, text) == 1

    # insert two entries via the detail form
    screen.code_input.text = "A"
    screen.desc_input.text = "Alpha"
    screen.add_entry()
    screen.code_input.text = "B"
    screen.desc_input.text = "Beta"
    screen.add_entry()
    assert [e.code for e in app.storage.entries_for_template(template.id)] == ["A", "B"]

    # selecting a row (click its code cell) shows its details in the form below the list
    find_button(screen.entries_table, "B").dispatch("on_release")
    assert screen._selected_id is not None
    assert screen.code_input.text == "B"
    assert screen.desc_input.text == "Beta"
    row = next(r for r in table_rows(screen.entries_table)[1:] if r[0].text == "B")
    assert all(list(c.background_color) == list(SELECTED_COLOR) for c in row)

    # Save applies the form to the selected entry
    screen.desc_input.text = "Beta v2"
    find_button(screen.toolbar, "Save").dispatch("on_release")
    entries = {e.code: e for e in app.storage.entries_for_template(template.id)}
    assert entries["B"].description == "Beta v2"

    # Up/Down reorder the selection
    find_button(screen.toolbar, "Up").dispatch("on_release")
    assert [e.code for e in app.storage.entries_for_template(template.id)] == ["B", "A"]
    find_button(screen.toolbar, "Down").dispatch("on_release")
    assert [e.code for e in app.storage.entries_for_template(template.id)] == ["A", "B"]

    # In indents the selection under the previous sibling, Out reverses it
    find_button(screen.toolbar, "In").dispatch("on_release")
    entries = {e.code: e for e in app.storage.entries_for_template(template.id)}
    assert entries["B"].parent_id == entries["A"].id
    find_button(screen.toolbar, "Out").dispatch("on_release")
    entries = {e.code: e for e in app.storage.entries_for_template(template.id)}
    assert entries["B"].parent_id is None
    assert [e.code for e in app.storage.entries_for_template(template.id)] == ["A", "B"]

    # Delete removes the selection and clears the form
    find_button(screen.toolbar, "Delete").dispatch("on_release")
    assert [e.code for e in app.storage.entries_for_template(template.id)] == ["A"]
    assert screen._selected_id is None
    assert screen.code_input.text == ""

    # Save without a selection shows an error
    screen.save_entry()
    assert "select" in screen.error_label.text


def test_project_form_template_and_detail_code(tmp_path):
    app, root = make_app(tmp_path)
    list_screen = root.get_screen("list")
    builtin = app.storage.list_templates()[0]
    assert list_screen.template_spinner.text == builtin.name

    list_screen.name_input.text = "Demo"
    list_screen.add_project()
    project = app.storage.list_projects()[0]
    assert project.cbs_template_id == builtin.id

    detail = root.get_screen("detail")
    detail.open_project(project)
    assert detail.template_label.text == builtin.name
    assert "2" in detail._entry_codes

    detail.code_spinner.text = "2 — Gebäude"
    detail.desc_input.text = "a"
    detail.qty_input.text = "2"
    detail.price_input.text = "50"
    detail.add_line_item()
    item = app.storage.line_items_for_project(project.id)[0]
    assert item.cbs_code == "2"
    assert detail.total_label.text == "Total: 100.00"
