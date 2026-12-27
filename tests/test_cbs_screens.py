"""Tests for the CBS template manager and CBS entries screens."""
from pinke.cbs import INDENT
from pinke.ui_helpers import TOP_LEVEL_LABEL
from ui_helpers import action_texts, trigger_action, table_headers, table_row

def test_cbs_manager_flow(window):
    window.open_cbs_overview()
    assert window.tabs.currentWidget() is window.cbs_overview
    cbs = window.cbs_overview
    assert any(t.is_builtin for t in window.storage.list_templates())

    # each action appears exactly once in the overview toolbar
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
    window.open_cbs_overview()
    cbs = window.cbs_overview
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


def test_cbs_overview_double_click_opens_editor_tab(window):
    window.open_cbs_overview()
    cbs = window.cbs_overview
    builtin = [t for t in window.storage.list_templates() if t.is_builtin][0]
    names = [table_row(cbs.templates_table, r)[0] for r in range(cbs.templates_table.rowCount())]
    row = names.index(builtin.name + " (built-in)")

    cbs.templates_table.cellDoubleClicked.emit(row, 0)
    assert window.tabs.currentWidget() is window._template_tabs[builtin.id]

    # double-clicking again focuses the existing editor tab
    window.show_overview()
    cbs.templates_table.cellDoubleClicked.emit(row, 0)
    assert window.tabs.count() == 3  # overview + CBS overview + one editor tab
    assert window.tabs.currentWidget() is window._template_tabs[builtin.id]


def test_cbs_entries_screen_add_and_reject_duplicate(window):
    builtin = window.storage.list_templates()[0]
    window.open_template(builtin)
    screen = window._template_tabs[builtin.id]
    assert screen.title_label.text() == builtin.name

    screen.code_input.setText("X1")
    screen.desc_input.setText("Excavation")
    screen.add_entry()
    assert "X1" in [e.code for e in window.storage.entries_for_template(builtin.id)]

    screen.code_input.setText("X1")
    screen.add_entry()
    assert "already exists" in screen.error_label.text()


def test_cbs_entries_table_structure_and_indent(window):
    """Entries render as a Code/Description table; depth shows as code-cell indent."""
    builtin = window.storage.list_templates()[0]
    window.open_template(builtin)
    screen = window._template_tabs[builtin.id]

    # the parent picker offers "top level" plus every entry of the template
    values = [screen.parent_combo.itemText(i) for i in range(screen.parent_combo.count())]
    assert values[0] == TOP_LEVEL_LABEL
    assert "2 — Building" in values
    assert screen.selected_parent_id() is None

    # add a child entry under chapter 2 via the picker
    index = values.index("2 — Building")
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


def test_cbs_entries_screen_selection_editor(window):
    """Select an entry row; the toolbar buttons act on the selection."""
    template = window.storage.create_template("Editor")
    window.open_template(template)
    screen = window._template_tabs[template.id]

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


def test_cbs_templates_sort_and_selection(window):
    """The template table sorts by header click; selection follows the sort."""
    window.open_cbs_overview()
    cbs = window.cbs_overview
    cbs.name_input.setText("My plan")
    cbs.new_template()
    table = cbs.templates_table
    header = table.horizontalHeader()

    header.sectionClicked.emit(1)  # Kind ascending: built-in before user
    kinds = [table_row(table, r)[1] for r in range(table.rowCount())]
    assert kinds == sorted(kinds)
    assert header.isSortIndicatorShown()

    names = [table_row(table, r)[0] for r in range(table.rowCount())]
    table.selectRow(names.index("My plan"))
    assert cbs.name_input.text() == "My plan"
    assert cbs._selected_id is not None


def test_cbs_entry_table_is_not_sortable(window):
    """The entry table keeps tree order; its header is not clickable."""
    builtin = window.storage.list_templates()[0]
    window.open_template(builtin)
    screen = window._template_tabs[builtin.id]
    table = screen.entries_table
    header = table.horizontalHeader()
    assert not header.sectionsClickable()

    before = [table_row(table, r)[0] for r in range(table.rowCount())]
    header.sectionClicked.emit(0)
    after = [table_row(table, r)[0] for r in range(table.rowCount())]
    assert after == before
    assert not header.isSortIndicatorShown()


