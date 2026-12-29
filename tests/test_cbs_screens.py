"""Tests for the CBS template manager and CBS entries screens."""
from PySide6.QtCore import Qt

from pinke.i18n import format_timestamp
from pinke.ui_helpers import TOP_LEVEL_LABEL
from ui_helpers import (
    action_texts,
    tree_headers,
    tree_items,
    trigger_action,
)

def _cbs_select(cbs, kind, row_id):
    """Select a CBS overview tree node by its (kind, id)."""
    cbs.tree.setCurrentItem(cbs._items[(kind, row_id)])


def test_cbs_manager_flow(window):
    """The CBS overview is a tree (Template/Description) with the detail panel right."""
    window.open_cbs_overview()
    assert window.tabs.currentWidget() is window.cbs_overview
    cbs = window.cbs_overview
    assert any(t.is_builtin for t in window.storage.list_templates())

    assert tree_headers(cbs.tree) == ["Template", "Description"]
    names = [item.text(0) for item in tree_items(cbs.tree)]
    assert window.storage.list_templates()[0].name in names

    # each toolbar action appears exactly once in the overview toolbar
    for text in (
        "Add template", "New folder", "Delete", "Copy", "Cut", "Paste",
        "Duplicate", "Expand all", "Collapse all", "Expand to level…",
    ):
        assert action_texts(window).count(text) == 1

    # actions without a selection show an error
    cbs.delete_selected()
    assert "select" in cbs.error_label.text()

    # Add template opens the detail panel in create mode; Save creates it
    cbs.add_template()
    panel = cbs.panel
    assert not panel.isHidden() and panel.creating
    assert cbs.folder_panel.isHidden()  # only one panel at a time
    panel.name_input.setText("My plan")
    panel.description_edit.setPlainText("A short description")
    panel.save_button.click()
    template = [t for t in window.storage.list_templates() if t.name == "My plan"][0]
    assert template.description == "A short description"
    assert cbs._selected == ("template", template.id)  # the new template is selected
    assert not panel.creating and panel.template_id == template.id  # edit mode now

    # saving an empty name is rejected inside the panel
    cbs.add_template()
    panel.name_input.setText("")
    panel.save_button.click()
    assert "empty" in panel.error_label.text()
    assert all(t.name for t in window.storage.list_templates())


def test_cbs_manager_tree_select_edit_delete(window, monkeypatch):
    """Clicking a template node opens its panel; Save edits; Delete confirms."""
    from PySide6.QtWidgets import QMessageBox

    window.open_cbs_overview()
    cbs = window.cbs_overview
    builtin = [t for t in window.storage.list_templates() if t.is_builtin][0]

    cbs.add_template()
    cbs.panel.name_input.setText("My plan")
    cbs.panel.save_button.click()
    template = [t for t in window.storage.list_templates() if t.name == "My plan"][0]

    # selecting the node shows the panel with the template's data
    _cbs_select(cbs, "template", template.id)
    assert cbs.panel.template_id == template.id
    assert cbs.panel.name_input.text() == "My plan"
    assert not cbs.panel.isHidden() and cbs.folder_panel.isHidden()

    # edit name and description via the panel
    cbs.panel.name_input.setText("Renamed")
    cbs.panel.description_edit.setPlainText("desc")
    cbs.panel.save_button.click()
    updated = window.storage.get_template(template.id)
    assert updated.name == "Renamed" and updated.description == "desc"

    # the built-in template cannot be deleted
    _confirm_entry_deletion(monkeypatch, QMessageBox.Yes)
    _cbs_select(cbs, "template", builtin.id)
    cbs.delete_selected()
    assert "cannot be deleted" in cbs.error_label.text()
    assert window.storage.get_template(builtin.id) is not None

    # deleting the user template asks for confirmation first
    shown = []
    _confirm_entry_deletion(monkeypatch, QMessageBox.Cancel, recorder=shown)
    _cbs_select(cbs, "template", template.id)
    cbs.delete_selected()
    assert window.storage.get_template(template.id) is not None  # cancel keeps it
    assert shown and "Renamed" in shown[0][1]

    _confirm_entry_deletion(monkeypatch, QMessageBox.Yes)
    _cbs_select(cbs, "template", template.id)
    cbs.delete_selected()
    assert window.storage.get_template(template.id) is None
    assert cbs._selected is None


def test_cbs_overview_double_click_opens_editor_tab(window):
    window.open_cbs_overview()
    cbs = window.cbs_overview
    builtin = [t for t in window.storage.list_templates() if t.is_builtin][0]
    item = cbs._items[("template", builtin.id)]

    cbs.tree.itemDoubleClicked.emit(item, 0)
    assert window.tabs.currentWidget() is window._template_tabs[builtin.id]

    # double-clicking again focuses the existing editor tab
    window.show_overview()
    cbs.tree.itemDoubleClicked.emit(item, 0)
    assert window.tabs.count() == 3  # overview + CBS overview + one editor tab
    assert window.tabs.currentWidget() is window._template_tabs[builtin.id]

    # double-clicking a folder does not open an editor tab
    window.storage.create_folder("F", kind="template")
    cbs.refresh()
    before = window.tabs.count()
    folder_f = [f for f in window.storage.list_folders("template") if f.name == "F"][0]
    cbs.tree.itemDoubleClicked.emit(cbs._items[("folder", folder_f.id)], 0)
    assert window.tabs.count() == before


def test_cbs_delete_template_referenced_by_project_is_rejected(window, monkeypatch):
    """Deleting a template that a project uses shows an error; nothing is deleted."""
    from PySide6.QtWidgets import QMessageBox

    window.open_cbs_overview()
    cbs = window.cbs_overview
    template = window.storage.create_template("Used")
    project = window.storage.create_project("Demo", cbs_template_id=template.id)
    cbs.refresh()

    _confirm_entry_deletion(monkeypatch, QMessageBox.Yes)
    _cbs_select(cbs, "template", template.id)
    cbs.delete_selected()
    assert "used by projects" in cbs.error_label.text()
    assert window.storage.get_template(template.id) is not None
    assert window.storage.get_project(project.id).cbs_template_id == template.id

    # an unreferenced template deletes fine
    free = window.storage.create_template("Free")
    cbs.refresh()
    _cbs_select(cbs, "template", free.id)
    cbs.delete_selected()
    assert window.storage.get_template(free.id) is None


def test_cbs_template_panel_shows_locale_formatted_timestamps(window):
    """The template detail panel shows read-only Created/Last modified."""
    window.open_cbs_overview()
    cbs = window.cbs_overview
    template = window.storage.create_template("T")
    cbs.refresh()
    _cbs_select(cbs, "template", template.id)
    assert cbs.panel.created_label.text() == "Created"
    assert cbs.panel.modified_label.text() == "Last modified"
    assert cbs.panel.created_value.text() == format_timestamp(template.created_at)
    assert cbs.panel.modified_value.text() == format_timestamp(template.last_modified)

    # create mode (nothing stored yet) shows the placeholder dash
    cbs.add_template()
    assert cbs.panel.creating
    assert cbs.panel.created_value.text() == "—"
    assert cbs.panel.modified_value.text() == "—"


def test_cbs_template_panel_timestamps_reformat_on_language_change(window):
    """Switching the language reformats the open template panel's timestamps."""
    from pinke.i18n import GERMAN, set_language

    window.open_cbs_overview()
    cbs = window.cbs_overview
    template = window.storage.create_template("T")
    cbs.refresh()
    _cbs_select(cbs, "template", template.id)
    english_text = cbs.panel.created_value.text()
    assert english_text == format_timestamp(template.created_at)

    set_language(GERMAN)
    window.apply_language()
    assert cbs.panel.created_label.text() == "Erstellt"
    assert cbs.panel.created_value.text() == format_timestamp(template.created_at)
    assert cbs.panel.created_value.text() != english_text
    assert cbs.panel.modified_value.text() == format_timestamp(template.last_modified)


def test_cbs_template_folders_organize_the_tree(window, qapp):
    """Template folders nest templates in the tree, separate from project folders."""
    window.show()
    for _ in range(3):
        qapp.processEvents()
    window.open_cbs_overview()
    cbs = window.cbs_overview

    # New folder opens the folder panel in create mode
    cbs.add_folder()
    panel = cbs.folder_panel
    assert not panel.isHidden() and panel.creating
    assert cbs.panel.isHidden()
    panel.name_input.setText("Group")
    panel.description_edit.setPlainText("desc")
    panel.save_button.click()
    folder = [f for f in window.storage.list_folders("template") if f.name == "Group"][0]
    assert (folder.name, folder.description, folder.kind) == ("Group", "desc", "template")

    # a nested folder and a template inside it
    _cbs_select(cbs, "folder", folder.id)
    cbs.add_folder()
    assert cbs.folder_panel.parent_id == folder.id  # target is the selected folder
    cbs.folder_panel.name_input.setText("Sub")
    cbs.folder_panel.save_button.click()
    sub = [f for f in window.storage.list_folders("template") if f.name == "Sub"][0]
    assert sub.parent_id == folder.id

    _cbs_select(cbs, "folder", sub.id)
    cbs.add_template()
    cbs.panel.name_input.setText("T1")
    cbs.panel.save_button.click()
    t1 = [t for t in window.storage.list_templates() if t.name == "T1"][0]
    assert t1.folder_id == sub.id

    builtin_name = [t for t in window.storage.list_templates() if t.is_builtin][0].name
    items = tree_items(cbs.tree)
    # the seeded "Examples" folder nests the built-in template
    assert [i.text(0) for i in items] == ["Examples", builtin_name, "Group", "Sub", "T1"]
    assert items[1].parent() is items[0]  # built-in inside Examples
    assert items[2].parent() is None
    assert items[3].parent() is items[2] and items[4].parent() is items[3]

    # clicking a folder node shows the folder panel, not the template panel
    _cbs_select(cbs, "folder", folder.id)
    assert not cbs.folder_panel.isHidden() and cbs.panel.isHidden()
    assert cbs.folder_panel.name_input.text() == "Group"
    cbs.folder_panel.name_input.setText("Group 2")
    cbs.folder_panel.save_button.click()
    assert window.storage.get_folder(folder.id).name == "Group 2"

    # project folders stay a separate hierarchy
    window.storage.create_folder("Proj folder", kind="project")
    cbs.refresh()
    assert [f.name for f in window.storage.list_folders("project")] == ["Proj folder"]
    assert all(i.text(0) != "Proj folder" for i in tree_items(cbs.tree))


def test_cbs_template_clipboard_copy_cut_paste_duplicate(window, qapp):
    """Copy/Paste deep-copies a template with its entries; Cut moves; Duplicate copies."""
    window.show()
    for _ in range(2):
        qapp.processEvents()
    window.open_cbs_overview()
    cbs = window.cbs_overview
    source = window.storage.create_folder("Source", kind="template")
    target = window.storage.create_folder("Target", kind="template")
    template = window.storage.create_template("T", folder_id=source.id)
    window.storage.add_entry(template.id, "A", "Alpha")
    cbs.refresh()

    # copy + paste into the target folder deep-copies template and entries
    _cbs_select(cbs, "template", template.id)
    cbs.copy_selected()
    _cbs_select(cbs, "folder", target.id)
    cbs.paste_clipboard()
    clone = [t for t in window.storage.list_templates() if t.name == "T (copy)"][0]
    assert clone.folder_id == target.id
    assert [e.code for e in window.storage.entries_for_template(clone.id)] == ["A"]
    # a copy stays on the clipboard for further pastes
    assert cbs._clipboard == ("template", template.id, "copy")

    # cut + paste moves the copy back into the source folder and clears the clipboard
    _cbs_select(cbs, "template", clone.id)
    cbs.cut_selected()
    _cbs_select(cbs, "folder", source.id)
    cbs.paste_clipboard()
    assert window.storage.get_template(clone.id).folder_id == source.id
    assert cbs._clipboard is None

    # duplicate copies the template into its own folder with a unique name
    _cbs_select(cbs, "template", template.id)
    cbs.duplicate_selected()
    dup = [t for t in window.storage.list_templates() if t.name == "T (copy 2)"][0]
    assert dup.folder_id == source.id
    assert [e.code for e in window.storage.entries_for_template(dup.id)] == ["A"]

    # pasting with an empty clipboard shows an error
    cbs.paste_clipboard()
    assert "clipboard" in cbs.error_label.text()


def test_cbs_delete_folder_moves_templates_to_parent(window, monkeypatch, qapp):
    """Deleting a template folder keeps its templates (moved to the parent)."""
    from PySide6.QtWidgets import QMessageBox

    window.show()
    for _ in range(2):
        qapp.processEvents()
    window.open_cbs_overview()
    cbs = window.cbs_overview
    root = window.storage.create_folder("Root", kind="template")
    child = window.storage.create_folder("Child", parent_id=root.id, kind="template")
    template = window.storage.create_template("T", folder_id=child.id)
    cbs.refresh()

    _confirm_entry_deletion(monkeypatch, QMessageBox.Yes)
    _cbs_select(cbs, "folder", child.id)
    cbs.delete_selected()
    assert window.storage.get_folder(child.id) is None
    assert window.storage.get_template(template.id).folder_id == root.id


def test_cbs_template_drag_and_drop(window, qapp):
    """drop_target/handle_drop reorder templates and move them into folders."""
    from PySide6.QtWidgets import QAbstractItemView

    window.show()
    for _ in range(2):
        qapp.processEvents()
    window.open_cbs_overview()
    cbs = window.cbs_overview
    folder = window.storage.create_folder("F", kind="template")
    t_a = window.storage.create_template("A", folder_id=folder.id)
    t_b = window.storage.create_template("B", folder_id=folder.id)
    cbs.refresh()

    # drop A below B reorders: B, A
    item_b = cbs._items[("template", t_b.id)]
    target = cbs.drop_target(("template", t_a.id), item_b, QAbstractItemView.BelowItem)
    assert target == (folder.id, 1)
    cbs.handle_drop(("template", t_a.id), item_b, QAbstractItemView.BelowItem)
    assert (
        window.storage.get_template(t_a.id).position
        > window.storage.get_template(t_b.id).position
    )

    # drop onto a folder moves the template into it (appended)
    t_c = window.storage.create_template("C")
    cbs.refresh()
    folder_item = cbs._items[("folder", folder.id)]
    assert cbs.drop_target(("template", t_c.id), folder_item, QAbstractItemView.OnItem) == (
        folder.id,
        None,
    )
    cbs.handle_drop(("template", t_c.id), folder_item, QAbstractItemView.OnItem)
    assert window.storage.get_template(t_c.id).folder_id == folder.id

    # a folder cannot be dropped into its own descendant, nor onto a template
    sub = window.storage.create_folder("Sub", parent_id=folder.id, kind="template")
    cbs.refresh()
    sub_item = cbs._items[("folder", sub.id)]
    assert cbs.drop_target(("folder", folder.id), sub_item, QAbstractItemView.OnItem) is None
    assert (
        cbs.drop_target(("folder", folder.id), cbs._items[("template", t_c.id)], QAbstractItemView.OnItem)
        is None
    )


def test_cbs_template_expand_collapse_and_level(window, qapp):
    """Expand all / collapse all / expand to level drive the folder nodes."""
    window.show()
    for _ in range(2):
        qapp.processEvents()
    window.open_cbs_overview()
    cbs = window.cbs_overview
    root = window.storage.create_folder("Root", kind="template")
    child = window.storage.create_folder("Child", parent_id=root.id, kind="template")
    window.storage.create_template("T", folder_id=child.id)
    cbs.refresh()
    assert cbs.max_tree_level() == 3

    cbs.collapse_all()
    root_item = cbs._items[("folder", root.id)]
    assert not root_item.isExpanded()

    cbs.expand_all()
    assert root_item.isExpanded()
    assert cbs._items[("folder", child.id)].isExpanded()

    cbs.expand_to_level(1)
    assert not root_item.isExpanded()

    cbs.expand_to_level(2)
    assert root_item.isExpanded()
    assert not cbs._items[("folder", child.id)].isExpanded()




def _set_entry_type(panel, entry_type):
    """Choose a type by its stable key rather than its localized label."""
    index = next(
        i
        for i in range(panel.type_combo.count())
        if panel.type_combo.itemData(i) == entry_type
    )
    panel.type_combo.setCurrentIndex(index)


def _add_entry_via_panel(
    screen, code, description, parent_label=None, entry_type=None
):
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
    _set_entry_type(screen.panel, entry_type)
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


def test_cbs_entry_type_create_edit_clear_and_reparent(window):
    """The editor saves every type without inheriting one from a parent."""
    template = window.storage.create_template("Typed")
    window.open_template(template)
    screen = window._template_tabs[template.id]

    screen.add_entry()
    assert screen.panel.selected_entry_type() is None

    _add_entry_via_panel(screen, "A", "Alpha", entry_type="direct")
    _add_entry_via_panel(screen, "B", "Beta", parent_label="A — Alpha")
    entries = {e.code: e for e in window.storage.entries_for_template(template.id)}
    assert entries["A"].entry_type == "direct"
    assert entries["B"].parent_id == entries["A"].id
    assert entries["B"].entry_type is None

    _select_code(screen, "B")
    for entry_type in ("direct", "indirect", "reserves", None):
        _set_entry_type(screen.panel, entry_type)
        screen.panel.save_button.click()
        entries = {
            e.code: e for e in window.storage.entries_for_template(template.id)
        }
        assert entries["B"].entry_type == entry_type
        assert screen.panel.selected_entry_type() == entry_type

    _set_entry_type(screen.panel, "indirect")
    screen.panel.parent_combo.setCurrentIndex(0)
    screen.panel.save_button.click()
    entries = {e.code: e for e in window.storage.entries_for_template(template.id)}
    assert entries["B"].parent_id is None
    assert entries["B"].entry_type == "indirect"


def test_cbs_entry_type_retranslation_preserves_key_and_keyboard_save(window, qtbot):
    """Language changes keep the stable key and the combo remains keyboard usable."""
    from pinke.i18n import ENGLISH, GERMAN, set_language

    template = window.storage.create_template("Typed")
    entry = window.storage.add_entry(
        template.id, "A", "Alpha", entry_type="indirect"
    )
    window.show()
    window.activateWindow()
    window.open_template(template)
    screen = window._template_tabs[template.id]
    _select_code(screen, "A")
    panel = screen.panel

    assert panel.selected_entry_type() == "indirect"
    assert panel.type_label.buddy() is panel.type_combo

    set_language(GERMAN)
    window.apply_language()
    assert panel.selected_entry_type() == "indirect"
    assert panel.type_label.text() == "Typ"
    assert panel.type_combo.currentText() == "Indirekt"

    panel.type_combo.setFocus()
    qtbot.waitUntil(panel.type_combo.hasFocus, timeout=1000)
    qtbot.keyClick(panel.type_combo, Qt.Key_Down)
    assert panel.selected_entry_type() == "reserves"
    panel.save_button.click()
    persisted = window.storage.entries_for_template(template.id)[0]
    assert persisted.id == entry.id
    assert persisted.entry_type == "reserves"

    set_language(ENGLISH)
    window.apply_language()
    assert panel.selected_entry_type() == "reserves"
    assert panel.type_combo.currentText() == "Reserves"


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


def test_cbs_templates_tree_sort_and_selection(window):
    """The template tree sorts by header click; selection follows the sort."""
    window.open_cbs_overview()
    cbs = window.cbs_overview
    cbs.add_template()
    cbs.panel.name_input.setText("My plan")
    cbs.panel.save_button.click()
    cbs.add_template()
    cbs.panel.name_input.setText("Another")
    cbs.panel.save_button.click()
    tree = cbs.tree
    header = tree.header()

    header.sectionClicked.emit(0)  # Template name ascending
    # folders always sort first (by name), then templates by the column value
    top_names = [
        tree.topLevelItem(i).text(0) for i in range(tree.topLevelItemCount())
    ]
    assert top_names == ["Examples", "Another", "My plan"]
    assert header.isSortIndicatorShown()

    # selection acts on the sorted row's template
    my_plan = [t for t in window.storage.list_templates() if t.name == "My plan"][0]
    item = next(
        i
        for i in tree_items(tree)
        if i.data(0, Qt.ItemDataRole.UserRole) == ("template", my_plan.id)
    )
    tree.setCurrentItem(item)
    assert cbs._selected == ("template", my_plan.id)
    assert cbs.panel.name_input.text() == "My plan"


def test_public_template_selection_ids_cover_overview_and_editor(window):
    """Both CBS screens expose their selected or open template ID publicly."""
    window.open_cbs_overview()
    cbs = window.cbs_overview
    assert cbs.selected_template_id() is None
    template = window.storage.create_template("My plan")
    cbs.refresh()
    cbs.tree.setCurrentItem(cbs._items[("template", template.id)])
    assert cbs.selected_template_id() == template.id

    window.open_template(template)
    editor = window._template_tabs[template.id]
    assert editor.selected_template_id() == template.id
