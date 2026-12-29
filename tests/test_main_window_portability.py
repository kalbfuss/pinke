"""Tests for import/export, help menu, and first-start behavior."""
import os
import pytest
from PySide6.QtCore import QSettings, Qt
import pinke.app as app_module
import pinke.portability_controller as controller_module
from pinke.app import (
    DB_FILENAME,
    MainWindow,
    PinkeApp,
)
from pinke.dialogs import PreferencesDialog
from pinke.i18n import (
    CUSTOM_SEPARATORS_SETTING_KEY,
    DECIMAL_SEPARATOR_SETTING_KEY,
    DECIMALS_SETTING_KEY,
    GROUP_SEPARATOR_SETTING_KEY,
    LANGUAGE_SETTING_KEY,
    THOUSANDS_SEPARATOR_SETTING_KEY,
    current_decimals,
    current_thousands_separator,
    decimal_separator_override,
    group_separator_override,
)
from pinke.portability import CONTAINER_MAGIC, read_container, write_container
from pinke.project_detail import ProjectDetailScreen
from pinke.storage import Storage
from pinke.undo import UNDO_STEPS_SETTING_KEY
from ui_helpers import (
    FakeQLocale,
    project_total_text,
    menu_action,
    action_texts,
    tree_items,
    tree_headers,
    select_tree_row,
    item_rows,
    make_project,
    open_project_tab,
    fake_dialog_exec,
    make_settings,
    make_window,
    language_menu_action,
    click_language_menu_action,
    checked_language_values,
    seeded_db_copy,
    restart_window,
)


def _mock_save_dialog(monkeypatch, path):
    """Mock the native save boundary and capture its arguments."""
    calls = []

    def save(*args, **kwargs):
        """Return one predefined destination."""
        calls.append((args, kwargs))
        return str(path), ""

    monkeypatch.setattr(
        controller_module.QFileDialog, "getSaveFileName", staticmethod(save)
    )
    return calls


def _mock_open_dialog(monkeypatch, path):
    """Mock the native open boundary with one predefined container."""
    monkeypatch.setattr(
        controller_module.QFileDialog,
        "getOpenFileName",
        staticmethod(lambda *args, **kwargs: (str(path), "")),
    )


def _dialog_feedback(monkeypatch):
    """Capture information and warning feedback without modal execution."""
    messages = {"info": [], "warning": []}
    monkeypatch.setattr(
        controller_module.QMessageBox,
        "information",
        staticmethod(lambda *args: messages["info"].append(args)),
    )
    monkeypatch.setattr(
        controller_module.QMessageBox,
        "warning",
        staticmethod(lambda *args: messages["warning"].append(args)),
    )
    return messages


def _source_container(tmp_path, kind):
    """Write a real source container and return its path and neutral package."""
    source = Storage(tmp_path / f"source-{kind}.db")
    try:
        template = source.create_template("Imported template")
        parent = source.add_entry(template.id, "P", "Parent")
        source.add_entry(template.id, "C", "Child", parent_id=parent.id)
        if kind == "template":
            package = source.build_template_export(template.id)
        else:
            project = source.create_project(
                "Imported project", cbs_template_id=template.id
            )
            package = source.build_project_export(project.id, include_template=True)
        path = tmp_path / f"source-{kind}.pinke"
        write_container(path, package)
        return path, package
    finally:
        source.close()


def test_portability_menu_actions_keep_existing_entries(window):
    """All four new commands coexist with the previous menu actions."""
    for menu, label in (
        ("File", "Export project…"),
        ("File", "Import project…"),
        ("CBS", "Export CBS template…"),
        ("CBS", "Import CBS template…"),
        ("File", "New project"),
        ("File", "Preferences…"),
        ("File", "Quit"),
        ("CBS", "CBS templates"),
        ("Help", "About"),
        ("Help", "License…"),
        ("Help", "Project on GitHub"),
    ):
        assert menu_action(window, menu, label) is not None


def test_about_dialog_shows_version_description_and_author(window, monkeypatch):
    """About shows the package version, the description, and the author line."""
    from pinke import __version__

    shown = {}
    monkeypatch.setattr(
        app_module.QMessageBox,
        "about",
        staticmethod(lambda parent, title, text: shown.update(title=title, text=text)),
    )
    window._about()
    assert shown["title"] == "About pinke"
    assert f"pinke {__version__}" in shown["text"]
    assert "Project cost estimation software" in shown["text"]
    assert "Author: Bernd Kalbfuss (Langweiler) <kalbfuss@gmx.net>" in shown["text"]


def test_help_license_shows_gpl_notice(window, monkeypatch):
    """License… in the Help menu shows the GPL-3.0-only notice with the URL."""
    shown = {}
    monkeypatch.setattr(
        app_module.QMessageBox,
        "information",
        staticmethod(lambda *args: shown.update(args=args)),
    )
    window.action_license.trigger()
    _parent, title, text = shown["args"]
    assert title == "License"
    assert "GPL-3.0-only" in text
    assert app_module.LICENSE_URL in text


def test_help_github_opens_project_page(window, monkeypatch):
    """Project on GitHub opens https://github.com/kalbfuss/pinke in the browser."""
    opened = []
    monkeypatch.setattr(
        app_module.QDesktopServices,
        "openUrl",
        staticmethod(lambda url: opened.append(url.toString())),
    )
    window.action_github.trigger()
    assert opened == ["https://github.com/kalbfuss/pinke"]


@pytest.mark.parametrize("choice", ["yes", "no"])
def test_export_project_dialog_suffix_and_template_choice(
    window, tmp_path, monkeypatch, choice
):
    """Project export applies one suffix and honors Yes/No template inclusion."""
    project = make_project(window, "Demo")
    select_tree_row(window.overview.tree, 0)
    selected = tmp_path / ("exported.pinke" if choice == "no" else "exported")
    calls = _mock_save_dialog(monkeypatch, selected)
    answer = (
        controller_module.QMessageBox.Yes
        if choice == "yes"
        else controller_module.QMessageBox.No
    )
    monkeypatch.setattr(
        controller_module.QMessageBox,
        "question",
        staticmethod(lambda *args, **kwargs: answer),
    )
    _dialog_feedback(monkeypatch)

    menu_action(window, "File", "Export project…").trigger()

    destination = tmp_path / "exported.pinke"
    assert destination.exists()
    assert destination.read_bytes().startswith(CONTAINER_MAGIC)
    package = read_container(destination, expected_kind="project")
    assert package.project.uuid == project.uuid
    assert package.manifest.template_included is (choice == "yes")
    assert (package.template is not None) is (choice == "yes")
    assert "*.pinke" in calls[0][0][-1]


def test_export_project_cancel_writes_nothing(window, tmp_path, monkeypatch):
    """Cancelling the template question leaves the accepted destination unused."""
    make_project(window, "Demo")
    select_tree_row(window.overview.tree, 0)
    destination = tmp_path / "cancelled.pinke"
    _mock_save_dialog(monkeypatch, destination)
    monkeypatch.setattr(
        controller_module.QMessageBox,
        "question",
        staticmethod(lambda *args, **kwargs: controller_module.QMessageBox.Cancel),
    )
    feedback = _dialog_feedback(monkeypatch)

    menu_action(window, "File", "Export project…").trigger()

    assert not destination.exists()
    assert feedback["info"] == []


def test_export_without_selection_shows_error_and_no_dialog(window, monkeypatch):
    """Missing project selection produces localized feedback and no save dialog."""
    def unexpected_dialog(*args, **kwargs):
        """Fail the test if a save dialog is opened without a selection."""
        raise AssertionError("save dialog must not open")

    monkeypatch.setattr(
        controller_module.QFileDialog, "getSaveFileName", staticmethod(unexpected_dialog)
    )
    feedback = _dialog_feedback(monkeypatch)

    assert window.portability.export_project() is False
    assert "Select a project first." in feedback["warning"][0][-1]


def test_export_template_creates_identified_hierarchy_container(
    window, tmp_path, monkeypatch
):
    """Template export writes the complete selected hierarchy as a Pinke container."""
    template = window.storage.create_template("Template")
    parent = window.storage.add_entry(template.id, "P", "Parent")
    window.storage.add_entry(template.id, "C", "Child", parent_id=parent.id)
    window.cbs_overview.refresh()
    window.cbs_overview.tree.setCurrentItem(
        window.cbs_overview._items[("template", template.id)]
    )
    destination = tmp_path / "template.pinke"
    _mock_save_dialog(monkeypatch, destination)
    _dialog_feedback(monkeypatch)

    menu_action(window, "CBS", "Export CBS template…").trigger()

    package = read_container(destination, expected_kind="template")
    assert package.template.uuid == template.uuid
    assert {entry.code for entry in package.template.entries} == {"P", "C"}


def test_import_project_menu_creates_recorded_identities(window, tmp_path, monkeypatch):
    """The File import command creates project and template with recorded UUIDs."""
    path, package = _source_container(tmp_path, "project")
    _mock_open_dialog(monkeypatch, path)
    _dialog_feedback(monkeypatch)

    menu_action(window, "File", "Import project…").trigger()

    imported = window.storage.get_project_by_uuid(package.project.uuid)
    assert imported is not None
    assert imported.name == "Imported project"
    assert window.storage.get_template_by_uuid(package.template.uuid) is not None


def test_import_template_update_cancel_preserves_local_data(window, tmp_path, monkeypatch):
    """Cancelling an existing-UUID confirmation leaves the snapshot unchanged."""
    path, package = _source_container(tmp_path, "template")
    _mock_open_dialog(monkeypatch, path)
    _dialog_feedback(monkeypatch)
    assert window.portability.import_template() is True
    local = window.storage.get_template_by_uuid(package.template.uuid)
    window.storage.rename_template(local.id, "Local rename")
    before = window.storage.snapshot()
    monkeypatch.setattr(
        controller_module.QMessageBox,
        "question",
        staticmethod(lambda *args, **kwargs: controller_module.QMessageBox.Cancel),
    )

    assert window.portability.import_template() is False
    assert window.storage.snapshot() == before
    assert window.storage.get_template(local.id).name == "Local rename"


def test_import_template_update_refreshes_open_editor(window, tmp_path, monkeypatch):
    """Confirmed reimport refreshes the bound editor and its tab title."""
    path, package = _source_container(tmp_path, "template")
    _mock_open_dialog(monkeypatch, path)
    _dialog_feedback(monkeypatch)
    assert window.portability.import_template() is True
    local = window.storage.get_template_by_uuid(package.template.uuid)
    window.open_template(local)
    window.storage.rename_template(local.id, "Local rename")
    monkeypatch.setattr(
        controller_module.QMessageBox,
        "question",
        staticmethod(lambda *args, **kwargs: controller_module.QMessageBox.Yes),
    )

    assert window.portability.import_template() is True
    editor = window._template_tabs[local.id]
    assert editor.template.name == "Imported template"
    assert window.tabs.tabText(window.tabs.currentIndex()) == "Imported template"


@pytest.mark.parametrize("invalid", [False, True])
def test_import_rejects_wrong_kind_and_invalid_header_without_writes(
    window, tmp_path, monkeypatch, invalid
):
    """Wrong package kinds and invalid headers fail before any database write."""
    if invalid:
        path = tmp_path / "invalid.pinke"
        path.write_bytes(b"not a Pinke container")
        expected_kind = None
    else:
        path, _package = _source_container(tmp_path, "template")
        expected_kind = "project"
    feedback = _dialog_feedback(monkeypatch)
    before = window.storage.snapshot()

    assert window.portability.import_path(path, expected_kind=expected_kind) is False
    assert window.storage.snapshot() == before
    assert feedback["warning"]


@pytest.mark.slow
def test_first_start_imports_examples_on_empty_database(tmp_path, qtbot):
    """A MainWindow on a brand-new empty database imports the bundled examples.

    The template examples from <workspace>/examples/cbs templates land in a
    template folder "Examples" (the built-in SIA BKP with its fixed UUID), then
    the project examples from examples/projects land in a project folder
    "Examples", each referencing the built-in template. The import is initial
    data and leaves no undo entry.
    """
    win = MainWindow(str(tmp_path / "fresh.db"), settings=make_settings(tmp_path))
    qtbot.addWidget(win)
    try:
        builtin = [t for t in win.storage.list_templates() if t.is_builtin][0]
        assert builtin.name == "SIA BKP"
        template_folders = win.storage.list_folders("template")
        assert [f.name for f in template_folders] == ["Examples"]
        assert builtin.folder_id == template_folders[0].id
        assert len(win.storage.entries_for_template(builtin.id)) == 917

        project_folders = win.storage.list_folders("project")
        assert [f.name for f in project_folders] == ["Examples"]
        projects = win.storage.list_projects()
        assert [p.name for p in projects] == [
            "Bürogebäude mit Kantine",
            "Produktionsgebäude",
            "Produktionszelle in bestehendem Gebäude",
        ]
        assert all(p.folder_id == project_folders[0].id for p in projects)
        assert all(p.cbs_template_id == builtin.id for p in projects)
        assert all(win.storage.project_total(p.id) > 0 for p in projects)

        assert not win.undo_stack.can_undo()
    finally:
        win.close()
