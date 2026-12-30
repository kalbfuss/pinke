"""Tests for the project detail panel in the overview screen."""
import pytest
from PySide6.QtCore import QMimeData, QPointF, QSettings, Qt
from PySide6.QtGui import QDragMoveEvent, QDropEvent
from PySide6.QtWidgets import (
    QAbstractItemView,
    QMessageBox,
    QTreeWidget,
)
import pinke.app as app_module
from pinke.app import MainWindow
from pinke.cbs import INDENT
from pinke.i18n import format_timestamp
from ui_helpers import (
    OVERVIEW_HEADERS,
    TOTAL_COLUMN,
    confirm_dialog,
    trigger_action,
    tree_items,
    tree_row,
    tree_headers,
    select_tree_row,
    make_project,
    drag_handle,
    open_project_tab,
    fake_dialog_exec,
    make_folder,
    select_entry,
    tree_item,
    visible_names,
    pick_folder,
    overview_header,
    seeded_db_copy,
    restart_window,
    settle,
)


def test_project_panel_shows_locale_formatted_timestamps(window):
    """The detail panel shows read-only Created/Last modified, locale-formatted."""
    project = make_project(window)
    select_tree_row(window.overview.tree, 0)
    panel = window.overview.panel
    assert panel.created_label.text() == "Created"
    assert panel.modified_label.text() == "Last modified"
    assert panel.created_value.text() == format_timestamp(project.created_at)
    assert panel.modified_value.text() == format_timestamp(project.last_modified)

    # create mode (nothing stored yet) shows the placeholder dash
    window.overview.add_project()
    assert panel.creating
    assert panel.created_value.text() == "—"
    assert panel.modified_value.text() == "—"


def test_project_panel_rejects_template_change_with_line_items(window):
    """Saving a different CBS template is rejected once the project has line items."""
    project = make_project(window, "Demo")
    window.storage.add_line_item(project.id, "a", 1, 10.0, "011")
    builtin = [t for t in window.storage.list_templates() if t.is_builtin][0]
    other = window.storage.create_template("Other")

    select_tree_row(window.overview.tree, 0)
    panel = window.overview.panel
    panel.template_combo.setCurrentIndex(panel.template_combo.findData(other.id))
    panel.save_button.click()
    assert "line items" in panel.error_label.text()
    assert window.storage.get_project(project.id).cbs_template_id == builtin.id

    # saving with the unchanged template still works
    panel.template_combo.setCurrentIndex(panel.template_combo.findData(builtin.id))
    panel.save_button.click()
    assert panel.error_label.text() == ""
    assert window.storage.get_project(project.id).cbs_template_id == builtin.id


def test_project_panel_timestamps_reformat_on_language_change(window):
    """Switching the language reformats the open panel's timestamps immediately."""
    from pinke.i18n import GERMAN, set_language

    project = make_project(window)
    select_tree_row(window.overview.tree, 0)
    panel = window.overview.panel
    english_text = panel.created_value.text()
    assert english_text == format_timestamp(project.created_at)

    set_language(GERMAN)
    window.apply_language()
    assert panel.created_label.text() == "Erstellt"
    assert panel.modified_label.text() == "Zuletzt geändert"
    assert panel.created_value.text() == format_timestamp(project.created_at)
    assert panel.created_value.text() != english_text  # German date order
    assert panel.modified_value.text() == format_timestamp(project.last_modified)


def test_detail_panel_shows_all_project_fields(window):
    """The panel edits name, template, sponsor, manager, location, description."""
    project = make_project(window)
    window.storage.update_project(
        project.id,
        "Demo",
        project.cbs_template_id,
        sponsor="ACME",
        project_manager="J. Doe",
        location="Berlin",
        description="Neue Halle",
    )
    window.overview.refresh()
    select_tree_row(window.overview.tree, 0)
    panel = window.overview.panel
    assert panel.sponsor_input.text() == "ACME"
    assert panel.manager_input.text() == "J. Doe"
    assert panel.location_input.text() == "Berlin"
    assert panel.description_edit.toPlainText() == "Neue Halle"


def test_detail_panel_save_updates_project(window):
    """Saving edited fields stores them and refreshes the table."""
    project = make_project(window)
    select_tree_row(window.overview.tree, 0)
    panel = window.overview.panel
    panel.name_input.setText("Demo II")
    panel.sponsor_input.setText("ACME")
    panel.manager_input.setText("J. Doe")
    panel.location_input.setText("Berlin")
    panel.description_edit.setPlainText("Neue Halle")
    panel.save_button.click()
    updated = window.storage.get_project(project.id)
    assert updated.name == "Demo II"
    assert updated.sponsor == "ACME"
    assert updated.project_manager == "J. Doe"
    assert updated.location == "Berlin"
    assert updated.description == "Neue Halle"
    assert tree_row(window.overview.tree, 0)[0] == "Demo II"
    assert not panel.isHidden() and not panel.creating  # stays open in edit mode


def test_detail_panel_rejects_empty_name(window):
    """Saving with an empty name shows an error and changes nothing."""
    project = make_project(window)
    select_tree_row(window.overview.tree, 0)
    panel = window.overview.panel
    panel.name_input.setText("")
    panel.save_button.click()
    assert "empty" in panel.error_label.text()
    assert window.storage.get_project(project.id).name == "Demo"


def test_detail_panel_creates_project_with_all_fields(window):
    """Create mode stores every field and switches to edit mode."""
    window.overview.add_project()
    panel = window.overview.panel
    panel.name_input.setText("Demo")
    panel.sponsor_input.setText("ACME")
    panel.manager_input.setText("J. Doe")
    panel.location_input.setText("Berlin")
    panel.description_edit.setPlainText("Neue Halle")
    panel.save_button.click()
    project = window.storage.list_projects()[0]
    assert (
        project.sponsor,
        project.project_manager,
        project.location,
        project.description,
    ) == ("ACME", "J. Doe", "Berlin", "Neue Halle")
    assert not panel.creating and panel.project_id == project.id
    assert not panel.isHidden()


def test_detail_panel_delete_removes_project(window, monkeypatch):
    """Delete in the panel confirms, deletes, and hides the panel."""
    monkeypatch.setattr(
        app_module.QMessageBox,
        "question",
        staticmethod(lambda *a, **k: app_module.QMessageBox.Yes),
    )
    make_project(window)
    select_tree_row(window.overview.tree, 0)
    panel = window.overview.panel
    panel.delete_button.click()
    assert window.storage.list_projects() == []
    assert panel.isHidden()


def test_additional_fields_available_as_columns(window):
    """The overview tree offers the metadata as columns (CBS and Location exist
    but stay hidden — the visible columns are fixed)."""
    project = make_project(window)
    window.storage.update_project(
        project.id,
        project.name,
        project.cbs_template_id,
        sponsor="ACME",
        project_manager="Ada",
        location="Bern",
    )
    window.overview.refresh()
    tree = window.overview.tree
    assert tree.columnCount() == 6
    assert tree_headers(tree) == OVERVIEW_HEADERS
    row = tree_row(tree, 0)
    assert row[2] == "ACME"
    assert row[3] == "Ada"
    assert row[4] == "Bern"


@pytest.mark.slow
def test_description_height_persists_across_restarts(tmp_path, qtbot, qapp):
    """A user-adjusted description height is saved and restored on restart."""
    settings = QSettings(str(tmp_path / "settings.ini"), QSettings.IniFormat)
    win = MainWindow(str(seeded_db_copy(tmp_path, "app.db")), settings=settings)
    qtbot.addWidget(win)
    make_project(win)
    select_tree_row(win.overview.tree, 0)
    win.show()
    settle(qapp)
    panel = win.overview.panel
    before = panel.description.height()
    drag_handle(qapp, panel.description.handle, 60)  # same effect as a user drag
    saved = int(str(settings.value("projectPanel/descriptionHeight")))
    assert saved > before + 30
    assert panel.description.height() == saved
    win2 = restart_window(win, qtbot)
    select_tree_row(win2.overview.tree, 0)
    win2.show()
    settle(qapp)
    # the push-mode field applies the saved height at construction already
    assert abs(win2.overview.panel.description.height() - saved) <= 4


@pytest.mark.slow
def test_panel_width_persists_across_restarts(tmp_path, qtbot, qapp):
    """A user-adjusted panel width is saved and restored on restart."""
    settings = QSettings(str(tmp_path / "settings.ini"), QSettings.IniFormat)
    win = MainWindow(str(seeded_db_copy(tmp_path, "app.db")), settings=settings)
    qtbot.addWidget(win)
    make_project(win)
    select_tree_row(win.overview.tree, 0)
    win.show()
    settle(qapp)
    screen = win.overview
    total = screen.splitter.width() - screen.splitter.handleWidth()
    screen.splitter.setSizes([total - 420, 420])  # same effect as a user drag
    screen.splitter.splitterMoved.emit(0, 1)
    saved = int(str(settings.value("projectPanel/width")))
    assert abs(saved - screen.panel.width()) <= 2
    win2 = restart_window(win, qtbot)
    select_tree_row(win2.overview.tree, 0)
    win2.show()
    settle(qapp)
    assert abs(win2.overview.panel.width() - saved) <= 8


def test_project_panel_offers_a_currency_picker(window):
    """The project panel lists the configured currencies, defaulting to CHF."""
    trigger_action(window, "Add project")
    panel = window.overview.panel
    codes = [
        panel.currency_combo.itemData(i) for i in range(panel.currency_combo.count())
    ]
    assert codes == ["CHF", "EUR", "USD"]
    assert panel.selected_currency_code() == "CHF"
    assert panel.currency_label.text() == "Currency"


@pytest.mark.slow
def test_project_panel_saves_the_picked_currency(window):
    """Saving the panel stores the picked primary currency."""
    trigger_action(window, "Add project")
    panel = window.overview.panel
    panel.name_input.setText("Demo")
    index = panel.currency_combo.findData("USD")
    panel.currency_combo.setCurrentIndex(index)
    panel.save_button.click()
    project = window.storage.list_projects()[0]
    assert project.currency_code == "USD"


@pytest.mark.slow
def test_project_panel_shows_the_projects_currency(window):
    """Editing a project preselects its stored primary currency."""
    project = make_project(window)
    window.storage.update_project(
        project.id, project.name, project.cbs_template_id, currency_code="EUR"
    )
    select_entry(window, "project", project.id)
    panel = window.overview.panel
    assert panel.selected_currency_code() == "EUR"


def test_overview_total_uses_the_projects_currency(window):
    """The overview Total column renders each project's own currency."""
    usd = make_project(window, "Dollar")
    window.storage.update_project(
        usd.id, usd.name, usd.cbs_template_id, currency_code="USD"
    )
    eur = make_project(window, "Euro")
    window.storage.update_project(
        eur.id, eur.name, eur.cbs_template_id, currency_code="EUR"
    )
    for project in (usd, eur):
        window.storage.add_line_item(project.id, "a", 2, 50.0, "011")
    window.overview.refresh()

    rows = {
        tree_row(window.overview.tree, r)[0]: tree_row(window.overview.tree, r)
        for r in range(len(tree_items(window.overview.tree)))
    }
    assert rows["Dollar"][TOTAL_COLUMN] == "$ 100"
    assert rows["Euro"][TOTAL_COLUMN] == "100 €"


@pytest.mark.slow
def test_project_panel_folder_picker_lists_the_hierarchy(window):
    """The picker lists the top level and all folders, indented by depth."""
    root = make_folder(window, "A")
    child = make_folder(window, "B", parent_id=root.id)
    other = make_folder(window, "C")
    window.overview.add_project()
    combo = window.overview.panel.folder_combo
    assert [combo.itemText(i) for i in range(combo.count())] == [
        "top level",
        "A",
        INDENT + "B",
        "C",
    ]
    assert [combo.itemData(i) for i in range(combo.count())] == [
        None,
        root.id,
        child.id,
        other.id,
    ]


def test_project_panel_folder_picker_preselects_the_context(window):
    """Create mode preselects the target folder, edit mode the current one."""
    folder = make_folder(window, "A")
    project = window.storage.create_project("P", folder_id=folder.id)
    window.overview.refresh()

    select_entry(window, "folder", folder.id)
    window.overview.add_project()
    assert window.overview.panel.selected_folder_id() == folder.id

    select_entry(window, "project", project.id)
    panel = window.overview.panel
    assert not panel.creating
    assert panel.selected_folder_id() == folder.id

    top = window.storage.create_project("T")
    window.overview.refresh()
    select_entry(window, "project", top.id)
    assert window.overview.panel.selected_folder_id() is None
    assert window.overview.panel.folder_combo.currentIndex() == 0


def test_project_panel_create_uses_the_picked_folder(window, qapp):
    """Save creates the project inside the picked folder."""
    make_folder(window, "A")
    target = make_folder(window, "B")
    window.overview.add_project()
    panel = window.overview.panel
    pick_folder(panel, target.id)
    panel.name_input.setText("P")
    panel.save_button.click()
    settle(qapp, rounds=2)
    project = window.storage.list_projects()[0]
    assert project.folder_id == target.id


def test_project_panel_create_at_top_level_when_picked(window, qapp):
    """Picking the top-level entry overrides the folder context."""
    folder = make_folder(window, "A")
    select_entry(window, "folder", folder.id)
    window.overview.add_project()
    panel = window.overview.panel
    assert panel.selected_folder_id() == folder.id  # context preselected
    pick_folder(panel, None)
    panel.name_input.setText("P")
    panel.save_button.click()
    settle(qapp, rounds=2)
    assert window.storage.list_projects()[0].folder_id is None


def test_project_panel_save_moves_the_project_and_is_undoable(window, qapp):
    """Saving a different folder moves the project, appended at the end."""
    source = make_folder(window, "A")
    target = make_folder(window, "B")
    project = window.storage.create_project("P", folder_id=source.id)
    other = window.storage.create_project("Q", folder_id=target.id)
    window.overview.refresh()

    select_entry(window, "project", project.id)
    panel = window.overview.panel
    pick_folder(panel, target.id)
    panel.save_button.click()
    settle(qapp, rounds=2)

    moved = window.storage.get_project(project.id)
    assert moved.folder_id == target.id
    assert moved.position == 1  # appended after "Q"
    assert window.storage.get_project(other.id).position == 0

    window.action_undo.trigger()
    settle(qapp, rounds=2)
    restored = window.storage.get_project(project.id)
    assert restored.folder_id == source.id
    assert restored.position == 0


def test_project_panel_save_without_folder_change_keeps_the_position(window, qapp):
    """Editing only fields must not reorder the project within its folder."""
    folder = make_folder(window, "A")
    first = window.storage.create_project("P", folder_id=folder.id)
    second = window.storage.create_project("R", folder_id=folder.id)
    window.overview.refresh()

    select_entry(window, "project", first.id)
    panel = window.overview.panel
    panel.name_input.setText("P2")
    panel.save_button.click()
    settle(qapp, rounds=2)

    assert window.storage.get_project(first.id).folder_id == folder.id
    assert window.storage.get_project(first.id).position == 0
    assert window.storage.get_project(second.id).position == 1
