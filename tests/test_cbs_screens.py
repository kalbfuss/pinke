"""Tests for the CBS template manager and CBS entries screens."""
from pinke.ui_helpers import TOP_LEVEL_LABEL
from ui_helpers import (
    action_texts,
    table_headers,
    table_row,
    tree_headers,
    tree_items,
    trigger_action,
)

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


def _add_entry_via_panel(screen, code, description, parent_label=None):
    """Create an entry through the detail panel (Add, fill form, Save)."""
    screen.add_entry()
    assert screen.panel.creating
    if parent_label is not None:
        values = [
            screen.panel.parent_combo.itemText(i)
            for i in range(screen.panel.parent_combo.count())
        ]
        screen.panel.parent_combo.setCurrentIndex(values.index(parent_label))
    screen.panel.code_input.setText(code)
    screen.panel.desc_input.setText(description)
    screen.panel.save_button.click()


def _select_code(screen, code):
    """Select the visible tree node whose code cell matches ``code``."""
    item = next(it for it in tree_items(screen.entries_tree) if it.text(0) == code)
    screen.entries_tree.setCurrentItem(item)
    return item


def _confirm_entry_deletion(monkeypatch, answer, recorder=None):
    """Patch the delete confirmation to always answer ``answer``.

    When ``recorder`` is a list, each (title, text) shown is appended.
    """
    from PySide6.QtWidgets import QMessageBox  # noqa: F401  (answer comes from the caller)

    def fake_question(parent, title, text, *args, **kwargs):
        if recorder is not None:
            recorder.append((title, text))
        return answer

    monkeypatch.setattr("PySide6.QtWidgets.QMessageBox.question", staticmethod(fake_question))


def test_cbs_entries_screen_add_and_reject_duplicate(window):
    """Add opens the detail panel in create mode; Save creates the entry; a
    duplicate code is rejected inside the panel."""
    builtin = window.storage.list_templates()[0]
    window.open_template(builtin)
    screen = window._template_tabs[builtin.id]
    assert screen.title_label.text() == builtin.name

    _add_entry_via_panel(screen, "X1", "Excavation")
    assert "X1" in [e.code for e in window.storage.entries_for_template(builtin.id)]
    # after saving, the new entry is selected and shown in the panel (edit mode)
    assert not screen.panel.creating
    assert screen.panel.code_input.text() == "X1"

    screen.add_entry()
    screen.panel.code_input.setText("X1")
    screen.panel.save_button.click()
    assert "already exists" in screen.panel.error_label.text()


def test_cbs_entries_tree_structure_and_parent_picker(window):
    """Entries render as a Code/Description tree with children nested under
    their parent; the panel's parent picker offers top level plus all entries."""
    builtin = window.storage.list_templates()[0]
    window.open_template(builtin)
    screen = window._template_tabs[builtin.id]

    tree = screen.entries_tree
    assert tree_headers(tree) == ["Code", "Description"]

    def chapter2():
        return next(
            tree.topLevelItem(i)
            for i in range(tree.topLevelItemCount())
            if tree.topLevelItem(i).text(0) == "2"
        )

    # chapter "2" is a top-level node with nested children (expandable)
    assert chapter2().childCount() > 0

    # the parent picker offers "top level" plus every entry of the template
    screen.add_entry()
    combo = screen.panel.parent_combo
    values = [combo.itemText(i) for i in range(combo.count())]
    assert values[0] == TOP_LEVEL_LABEL
    assert "2 — Building" in values
    assert screen.panel.selected_parent_id() is None

    # add a child entry under chapter 2 via the picker
    _add_entry_via_panel(screen, "2X", "Custom child", parent_label="2 — Building")
    entries = {e.code: e for e in window.storage.entries_for_template(builtin.id)}
    assert entries["2X"].parent_id == entries["2"].id
    # the new node is nested under chapter 2, the code cell without text indent
    child_codes = [chapter2().child(i).text(0) for i in range(chapter2().childCount())]
    assert "2X" in child_codes


def test_cbs_entries_screen_selection_editor(window, monkeypatch):
    """Clicking a node opens the detail panel; the toolbar acts on the selection."""
    from PySide6.QtWidgets import QMessageBox

    template = window.storage.create_template("Editor")
    window.open_template(template)
    screen = window._template_tabs[template.id]

    # each action appears exactly once in the toolbar; Save lives in the panel
    for text in (
        "Add", "Up", "Down", "In", "Out", "Delete",
        "Copy", "Cut", "Paste", "Duplicate", "Expand all", "Collapse all",
    ):
        assert action_texts(window).count(text) == 1
    assert "Save" not in action_texts(window)

    # insert two entries via the detail panel
    _add_entry_via_panel(screen, "A", "Alpha")
    _add_entry_via_panel(screen, "B", "Beta")
    assert [e.code for e in window.storage.entries_for_template(template.id)] == ["A", "B"]

    # clicking a node selects it and shows its details in the panel
    _select_code(screen, "B")
    assert screen._selected_id is not None
    assert not screen.panel.creating
    assert screen.panel.code_input.text() == "B"
    assert screen.panel.desc_input.text() == "Beta"

    # Save in the panel applies the form to the selected entry
    screen.panel.desc_input.setText("Beta v2")
    screen.panel.save_button.click()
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

    # Delete asks for confirmation, then removes the selection and closes the panel
    _confirm_entry_deletion(monkeypatch, QMessageBox.Yes)
    trigger_action(window, "Delete")
    assert [e.code for e in window.storage.entries_for_template(template.id)] == ["A"]
    assert screen._selected_id is None
    assert screen.panel_container.isHidden()

    # actions without a selection show an error
    trigger_action(window, "Up")
    assert "select" in screen.error_label.text()


def test_cbs_entry_panel_shows_localized_title_and_keeps_seed_on_save(window):
    """English UI on the built-in BKP template: the detail panel shows the
    localized title like the tree cell (not the German seed wording), and
    saving without changing the title keeps the stored seed wording."""
    builtin = [t for t in window.storage.list_templates() if t.is_builtin][0]
    window.open_template(builtin)
    screen = window._template_tabs[builtin.id]
    tree = screen.entries_tree

    def chapter2():
        return next(
            tree.topLevelItem(i)
            for i in range(tree.topLevelItemCount())
            if tree.topLevelItem(i).text(0) == "2"
        )

    # the tree cell shows the localized English title
    assert chapter2().text(1) == "Building"
    seed = {e.code: e for e in window.storage.entries_for_template(builtin.id)}["2"].description
    assert seed == "Gebäude"

    # the detail panel shows the same localized title
    _select_code(screen, "2")
    assert screen.panel.desc_input.text() == "Building"

    # saving without editing the title keeps the stored German seed wording
    screen.panel.save_button.click()
    after = {e.code: e for e in window.storage.entries_for_template(builtin.id)}["2"].description
    assert after == seed

    # actually editing the description stores the new text
    screen.panel.desc_input.setText("Custom title")
    screen.panel.save_button.click()
    after = {e.code: e for e in window.storage.entries_for_template(builtin.id)}["2"].description
    assert after == "Custom title"


def test_cbs_entries_delete_asks_confirmation(window, monkeypatch):
    """Deleting an entry asks for confirmation; Cancel keeps the entry, Yes
    deletes it (children become top-level) and closes the panel."""
    from PySide6.QtWidgets import QMessageBox

    template = window.storage.create_template("Del")
    window.open_template(template)
    screen = window._template_tabs[template.id]
    storage = window.storage
    root = storage.add_entry(template.id, "A", "Alpha")
    storage.add_entry(template.id, "A1", "Child", parent_id=root.id)
    screen.refresh()
    _select_code(screen, "A")
    assert not screen.panel_container.isHidden()

    # Cancel keeps the entry and the panel; the dialog mentions the children
    shown = []
    _confirm_entry_deletion(monkeypatch, QMessageBox.Cancel, recorder=shown)
    screen.delete_selected()
    assert [e.code for e in storage.entries_for_template(template.id)] == ["A", "A1"]
    assert screen._selected_id == root.id
    assert not screen.panel_container.isHidden()
    assert shown and "top-level" in shown[0][1] and "A — Alpha" in shown[0][1]

    # Yes deletes the entry; its child is promoted to top level
    _confirm_entry_deletion(monkeypatch, QMessageBox.Yes)
    screen.delete_selected()
    entries = {e.code: e for e in storage.entries_for_template(template.id)}
    assert "A" not in entries
    assert entries["A1"].parent_id is None
    assert screen._selected_id is None
    assert screen.panel_container.isHidden()


def test_cbs_entries_tree_expand_collapse_and_level(window):
    """Nodes with children expand/collapse; expand-to-level shows exactly the
    nodes up to the chosen level."""
    builtin = window.storage.list_templates()[0]
    window.open_template(builtin)
    screen = window._template_tabs[builtin.id]
    tree = screen.entries_tree
    assert screen.max_tree_level() > 2  # the built-in template has deep levels

    def chapter2():
        return next(
            tree.topLevelItem(i)
            for i in range(tree.topLevelItemCount())
            if tree.topLevelItem(i).text(0) == "2"
        )

    group = chapter2().child(0)
    assert group.childCount() > 0
    group_code = group.text(0)

    screen.collapse_all()
    assert not chapter2().isExpanded()
    assert group_code not in [it.text(0) for it in tree_items(tree)]  # hidden

    screen.expand_all()
    assert chapter2().isExpanded()
    assert group_code in [it.text(0) for it in tree_items(tree)]

    # expand to level 2: chapter expanded, its children (level 2) collapsed
    screen.expand_to_level(2)
    assert chapter2().isExpanded()
    assert not chapter2().child(0).isExpanded()


def test_cbs_entries_collapse_all_reads_entries_once(window, monkeypatch):
    """Collapse all collapses every node with children and reads the template's
    entries exactly once — one query per entry would freeze the UI on large
    templates (the built-in BKP has hundreds of entries)."""
    builtin = window.storage.list_templates()[0]
    window.open_template(builtin)
    screen = window._template_tabs[builtin.id]
    tree = screen.entries_tree
    screen.expand_all()
    assert any(
        tree.topLevelItem(i).isExpanded() for i in range(tree.topLevelItemCount())
    )

    calls = []
    original = window.storage.entries_for_template

    def spy(template_id):
        calls.append(template_id)
        return original(template_id)

    monkeypatch.setattr(window.storage, "entries_for_template", spy)
    screen.collapse_all()
    assert calls == [builtin.id]  # exactly one entries query

    # every top-level node is collapsed and only the top level stays visible
    assert not any(
        tree.topLevelItem(i).isExpanded() for i in range(tree.topLevelItemCount())
    )
    assert len(tree_items(tree)) == tree.topLevelItemCount()
    # the collapsed state survives a refresh
    screen.refresh()
    assert not any(
        tree.topLevelItem(i).isExpanded() for i in range(tree.topLevelItemCount())
    )


def test_cbs_entries_clipboard_copy_cut_paste_duplicate(window):
    """Duplicate deep-copies the selection into its own parent with fresh codes;
    copy/paste inserts a copy under the selected entry; cut/paste moves the
    subtree and empties the clipboard; moving under a descendant is rejected."""
    template = window.storage.create_template("Clip")
    window.open_template(template)
    screen = window._template_tabs[template.id]
    storage = window.storage
    storage.add_entry(template.id, "A", "Alpha")
    a = next(e for e in storage.entries_for_template(template.id) if e.code == "A")
    storage.add_entry(template.id, "B", "Beta", parent_id=a.id)
    screen.refresh()

    def entries():
        return {e.code: e for e in storage.entries_for_template(template.id)}

    # duplicate A: the subtree is copied into the same parent with unique codes
    _select_code(screen, "A")
    trigger_action(window, "Duplicate")
    data = entries()
    assert "A (copy)" in data and "B (copy)" in data
    assert data["A (copy)"].parent_id is None
    assert data["B (copy)"].parent_id == data["A (copy)"].id

    # copy A, paste under the duplicate: another deep copy with unique codes
    _select_code(screen, "A")
    trigger_action(window, "Copy")
    _select_code(screen, "A (copy)")
    trigger_action(window, "Paste")
    data = entries()
    assert "A (copy 2)" in data and "B (copy 2)" in data
    assert data["A (copy 2)"].parent_id == data["A (copy)"].id
    assert data["B (copy 2)"].parent_id == data["A (copy 2)"].id

    # cut B, paste under "A (copy 2)": the entry moves, the clipboard empties
    _select_code(screen, "B")
    trigger_action(window, "Cut")
    _select_code(screen, "A (copy 2)")
    trigger_action(window, "Paste")
    assert entries()["B"].parent_id == entries()["A (copy 2)"].id
    trigger_action(window, "Paste")  # clipboard is now empty
    assert "clipboard is empty" in screen.error_label.text()

    # moving an entry under its own descendant is rejected
    _select_code(screen, "A (copy)")
    trigger_action(window, "Cut")
    _select_code(screen, "A (copy 2)")  # descendant of "A (copy)"
    trigger_action(window, "Paste")
    assert "cycle" in screen.error_label.text()
    assert entries()["A (copy)"].parent_id is None  # unchanged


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


def test_public_template_selection_ids_cover_overview_and_editor(window):
    """Both CBS screens expose their selected or open template ID publicly."""
    window.open_cbs_overview()
    cbs = window.cbs_overview
    assert cbs.selected_template_id() is None
    cbs.name_input.setText("My plan")
    cbs.new_template()
    template = next(row for row in window.storage.list_templates() if row.name == "My plan")
    assert cbs.selected_template_id() == template.id

    window.open_template(template)
    editor = window._template_tabs[template.id]
    assert editor.selected_template_id() == template.id


