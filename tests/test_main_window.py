"""Tests for the main window: menus, toolbar, tabs, language, status bar, undo/redo, window geometry."""
import os
import pytest
from PySide6.QtCore import QSettings
from PySide6.QtWidgets import QHeaderView, QTabBar, QTreeWidget
import pinke.app as app_module
from pinke.app import (
    DB_FILENAME,
    DEFAULT_WINDOW_HEIGHT,
    DEFAULT_WINDOW_WIDTH,
    MainWindow,
    PinkeApp,
)
from pinke.dialogs import PreferencesDialog
from pinke.i18n import LANGUAGE_SETTING_KEY
from pinke.project_detail import ProjectDetailScreen
from pinke.ui_columns import COLUMNS_BUTTON_STRIP
from pinke.undo import UNDO_STEPS_SETTING_KEY
from ui_helpers import (
    menu_action,
    toolbar_actions,
    action_texts,
    table_headers,
    table_row,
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

def test_build_shows_permanent_overview_tab(window):
    assert window.tabs.currentWidget() is window.overview
    assert window.tabs.count() == 1
    # the overview tab has no close button
    assert window.tabs.tabBar().tabButton(0, QTabBar.RightSide) is None
    assert not window.overview.empty_label.isHidden()


def test_native_menu_bar_with_menus(window):
    menus = {a.menu().title() for a in window.menuBar().actions()}
    for menu in ("File", "CBS", "Help"):
        assert menu in menus
    assert menu_action(window, "File", "New project") is not None
    assert menu_action(window, "File", "Quit") is not None
    assert menu_action(window, "CBS", "CBS templates") is not None
    assert menu_action(window, "Help", "About") is not None


def test_menu_quit_closes_window_and_saves_size(window, qapp):
    window.show()
    window.resize(640, 480)
    qapp.processEvents()
    menu_action(window, "File", "Quit").trigger()
    qapp.processEvents()
    assert not window.isVisible()
    assert int(window.settings.value("window/width")) == 640
    assert int(window.settings.value("window/height")) == 480


def test_menu_cbs_templates_opens_tab(window):
    menu_action(window, "CBS", "CBS templates").trigger()
    assert window.tabs.currentWidget() is window.cbs_overview
    # triggering again focuses the existing tab instead of duplicating it
    menu_action(window, "CBS", "CBS templates").trigger()
    assert window.tabs.count() == 2


def test_menu_new_project_opens_detail_panel(window):
    menu_action(window, "File", "New project").trigger()
    panel = window.overview.panel
    assert window.tabs.currentWidget() is window.overview
    assert not panel.isHidden() and panel.creating
    panel.name_input.setText("Demo")
    panel.save_button.click()
    assert [p.name for p in window.storage.list_projects()] == ["Demo"]
    assert len(tree_items(window.overview.tree)) == 1


def test_toolbar_icon_actions_per_active_tab(window):
    # project overview tab
    texts = action_texts(window)
    for label in (
        "Add project",
        "New folder",
        "Add subproject",
        "Delete",
        "Expand all",
        "Collapse all",
        "Expand to level…",
        "CBS templates",
        "Undo",
        "Redo",
    ):
        assert texts.count(label) == 1
    assert "Expand" not in texts
    assert "Collapse" not in texts
    assert "Back" not in texts
    for action in toolbar_actions(window):
        if action.isSeparator():
            continue
        assert not action.icon().isNull()
        assert action.toolTip() == action.text()

    # project detail tab
    project = make_project(window)
    open_project_tab(window, project)
    texts = action_texts(window)
    for label in (
        "Add item",
        "Delete",
        "Expand all",
        "Collapse all",
        "Expand to level…",
        "Undo",
        "Redo",
    ):
        assert texts.count(label) == 1
    assert "Expand" not in texts
    assert "Collapse" not in texts
    assert "Back" not in texts

    # CBS overview tab
    window.open_cbs_overview()
    texts = action_texts(window)
    for label in ("New", "Rename", "Open", "Delete", "Undo", "Redo"):
        assert texts.count(label) == 1

    # CBS editor tab
    template = window.storage.list_templates()[0]
    window.open_template(template)
    texts = action_texts(window)
    for label in ("Add", "Save", "Up", "Down", "In", "Out", "Delete", "Undo", "Redo"):
        assert texts.count(label) == 1
    assert "Back" not in texts


def test_two_projects_open_in_separate_tabs(window):
    p1 = make_project(window, "One")
    p2 = make_project(window, "Two")
    window.open_project(p1)
    window.open_project(p2)
    assert window.tabs.count() == 3  # overview + two project tabs
    assert window.tabs.currentWidget() is window._project_tabs[p2.id]


def test_reopening_project_focuses_existing_tab(window):
    p1 = make_project(window, "One")
    p2 = make_project(window, "Two")
    window.open_project(p1)
    window.open_project(p2)
    window.open_project(p1)
    assert window.tabs.count() == 3
    assert window.tabs.currentWidget() is window._project_tabs[p1.id]


def test_overview_tab_cannot_be_closed(window):
    project = make_project(window)
    window.open_project(project)
    window.close_tab(window.tabs.indexOf(window.overview))
    assert window.tabs.indexOf(window.overview) >= 0
    assert window.tabs.count() == 2


def test_closing_tab_unregisters_widget(window):
    project = make_project(window)
    detail = open_project_tab(window, project)
    window.close_tab(window.tabs.indexOf(detail))
    assert project.id not in window._project_tabs
    assert window.tabs.indexOf(detail) < 0
    assert window.tabs.count() == 1


def test_deleting_project_closes_its_tab(window, monkeypatch):
    monkeypatch.setattr(
        app_module.QMessageBox, "question", staticmethod(lambda *a, **k: app_module.QMessageBox.Yes)
    )
    project = make_project(window)
    window.storage.add_line_item(project.id, "a", 2, 50.0, "011")
    open_project_tab(window, project)
    window.show_overview()
    select_tree_row(window.overview.tree, 0)
    window.overview.delete_selected()
    assert window.storage.list_projects() == []
    assert project.id not in window._project_tabs
    assert window.tabs.count() == 1


def test_deleting_template_closes_its_editor_tab(window):
    window.open_cbs_overview()
    cbs = window.cbs_overview
    cbs.name_input.setText("My plan")
    cbs.new_template()
    template = [t for t in window.storage.list_templates() if t.name == "My plan"][0]
    window.open_template(template)
    assert window.tabs.count() == 3  # overview + CBS overview + editor

    cbs.refresh()
    names = [table_row(cbs.templates_table, r)[0] for r in range(cbs.templates_table.rowCount())]
    cbs.templates_table.selectRow(names.index("My plan"))
    cbs.delete_selected()
    assert template.id not in window._template_tabs
    assert window.tabs.count() == 2


def test_renamed_template_updates_tab_text(window):
    window.open_cbs_overview()
    cbs = window.cbs_overview
    cbs.name_input.setText("My plan")
    cbs.new_template()
    template = [t for t in window.storage.list_templates() if t.name == "My plan"][0]
    window.open_template(template)
    screen = window._template_tabs[template.id]
    index = window.tabs.indexOf(screen)
    assert window.tabs.tabText(index) == "My plan"

    window.storage.rename_template(template.id, "Renamed")
    screen.refresh()
    assert window.tabs.tabText(index) == "Renamed"


def test_tables_stretch_to_full_width(window, qapp):
    """Every table fills the available width once its tab has been active."""
    project = make_project(window)
    detail = open_project_tab(window, project)
    window.open_cbs_overview()
    window.show()
    for screen, table in (
        (window.overview, window.overview.tree),
        (detail, detail.items_tree),
        (window.cbs_overview, window.cbs_overview.templates_table),
    ):
        window.tabs.setCurrentWidget(screen)
        for _ in range(3):
            qapp.processEvents()
        header = (
            table.header()
            if isinstance(table, QTreeWidget)
            else table.horizontalHeader()
        )
        for column in range(table.columnCount()):
            assert header.sectionResizeMode(column) == QHeaderView.Interactive
        total = sum(header.sectionSize(c) for c in range(table.columnCount()))
        # both trees reserve a strip for their gear button
        strip = COLUMNS_BUTTON_STRIP if isinstance(table, QTreeWidget) else 0
        # the last visible column absorbs the free space; section sizes are
        # whole pixels, so the total may exceed the strip by a few pixels,
        # and content minimums may overflow (horizontal scrollbar) instead
        assert total >= header.width() - strip - 2


def test_screens_handle_missing_project(tmp_path, qapp, qtbot):
    """Views no-op gracefully when no project is selected."""
    settings = QSettings(str(tmp_path / "settings.ini"), QSettings.IniFormat)
    win = MainWindow(str(seeded_db_copy(tmp_path, "bare.db")), settings=settings)
    qtbot.addWidget(win)
    detail = ProjectDetailScreen(win)
    detail.refresh()
    detail.add_item()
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


def test_first_start_uses_larger_default_size(tmp_path, qapp, qtbot):
    win = MainWindow(str(seeded_db_copy(tmp_path, "a.db")), settings=make_settings(tmp_path))
    qtbot.addWidget(win)
    assert win.width() == DEFAULT_WINDOW_WIDTH
    assert win.height() == DEFAULT_WINDOW_HEIGHT


def test_window_size_is_restored(tmp_path, qapp, qtbot):
    settings = make_settings(tmp_path)
    win = MainWindow(str(seeded_db_copy(tmp_path, "a.db")), settings=settings)
    qtbot.addWidget(win)
    available = win.screen().availableGeometry()
    width = max(200, available.width() // 2)
    height = max(200, available.height() // 2)
    win.resize(width, height)
    win2 = restart_window(win, qtbot)
    assert win2.width() == width
    assert win2.height() == height


def test_maximized_state_is_restored(tmp_path, qapp, qtbot):
    settings = make_settings(tmp_path)
    win = MainWindow(str(seeded_db_copy(tmp_path, "a.db")), settings=settings)
    qtbot.addWidget(win)
    win.showMaximized()
    assert win.isMaximized()
    win2 = restart_window(win, qtbot)
    assert win2.isMaximized()


@pytest.mark.slow
def test_german_ui_labels(tmp_path, qapp, qtbot):
    """With German saved, menus, tabs, tables, and toolbar speak German."""
    win = make_window(tmp_path, qtbot, preference="de")

    assert win.overview.title_label.text() == "Projekte"
    assert win.overview.empty_label.text() == "Noch keine Projekte vorhanden"
    assert tree_headers(win.overview.tree) == [
        "Name",
        "CBS",
        "Auftraggeber",
        "Projektleiter",
        "Ort",
        "Gesamt",
    ]
    menus = {a.menu().title() for a in win.menuBar().actions()}
    assert menus == {"Datei", "CBS", "Hilfe"}
    assert menu_action(win, "File", "Neues Projekt") is not None
    assert menu_action(win, "File", "Einstellungen…") is not None
    assert menu_action(win, "File", "Beenden") is not None
    assert menu_action(win, "Help", "Über") is not None
    assert action_texts(win) == [
        "Projekt hinzufügen",
        "Neuer Ordner",
        "Unterprojekt hinzufügen",
        "Löschen",
        "Kopieren",
        "Ausschneiden",
        "Einfügen",
        "Duplizieren",
        "Alle aufklappen",
        "Alle zuklappen",
        "Bis Ebene aufklappen…",
        "CBS-Vorlagen",
        "",
        "Rückgängig",
        "Wiederholen",
    ]
    assert win.tabs.tabText(0) == "Projekte"

    project = make_project(win, "Demo")
    detail = open_project_tab(win, project)
    assert tree_headers(detail.items_tree) == [
        "CBS-Code",
        "Beschreibung",
        "Menge",
        "Einzelpreis",
        "Gesamt in lokaler Währung",
        "Währung",
        "Gesamt",
    ]
    assert detail.total_label.text() == "Gesamt: 0,00 CHF"  # German decimal comma
    assert action_texts(win) == [
        "Position hinzufügen",
        "Löschen",
        "Alle aufklappen",
        "Alle zuklappen",
        "Bis Ebene aufklappen…",
        "Wechselkurse",
        "",
        "Rückgängig",
        "Wiederholen",
    ]

    win.open_cbs_overview()
    assert table_headers(win.cbs_overview.templates_table) == ["Vorlage", "Art"]
    template = win.storage.list_templates()[0]
    win.open_template(template)
    screen = win._template_tabs[template.id]
    assert table_headers(screen.entries_table) == ["Code", "Beschreibung"]


def test_preferences_menu_entry_switches_language_immediately(window, monkeypatch):
    """Preferences… in the File menu applies a new language without restart."""
    assert window.overview.title_label.text() == "Projects"

    def fill(dialog):
        dialog.language_combo.setCurrentIndex(dialog.language_combo.findData("de"))

    fake_dialog_exec(monkeypatch, PreferencesDialog, fill)
    menu_action(window, "File", "Preferences…").trigger()

    assert window.settings.value(LANGUAGE_SETTING_KEY) == "de"
    assert window.overview.title_label.text() == "Projekte"
    assert tree_headers(window.overview.tree) == [
        "Name",
        "CBS",
        "Auftraggeber",
        "Projektleiter",
        "Ort",
        "Gesamt",
    ]
    assert menu_action(window, "File", "Neues Projekt") is not None
    assert action_texts(window) == [
        "Projekt hinzufügen",
        "Neuer Ordner",
        "Unterprojekt hinzufügen",
        "Löschen",
        "Kopieren",
        "Ausschneiden",
        "Einfügen",
        "Duplizieren",
        "Alle aufklappen",
        "Alle zuklappen",
        "Bis Ebene aufklappen…",
        "CBS-Vorlagen",
        "",
        "Rückgängig",
        "Wiederholen",
    ]


def test_language_switch_retranslates_open_tabs(window, monkeypatch):
    """Changing the language retranslates every open tab without a restart."""
    project = make_project(window, "Demo")
    detail = open_project_tab(window, project)
    window.open_cbs_overview()
    template = window.storage.list_templates()[0]
    window.open_template(template)
    screen = window._template_tabs[template.id]
    assert tree_headers(detail.items_tree)[0] == "CBS code"

    def fill(dialog):
        dialog.language_combo.setCurrentIndex(dialog.language_combo.findData("de"))

    fake_dialog_exec(monkeypatch, PreferencesDialog, fill)
    menu_action(window, "File", "Preferences…").trigger()

    assert tree_headers(detail.items_tree)[0] == "CBS-Code"
    assert detail.total_label.text() == "Gesamt: 0,00 CHF"  # German decimal comma
    assert table_headers(window.cbs_overview.templates_table) == ["Vorlage", "Art"]
    assert table_headers(screen.entries_table) == ["Code", "Beschreibung"]
    assert window.tabs.tabText(window.tabs.indexOf(window.cbs_overview)) == "CBS-Vorlagen"
    # user data keeps its original text
    assert detail.title_label.text() == "Demo"


def test_saved_german_preference_yields_german_ui_on_construction(tmp_path, qapp, qtbot):
    """A saved "de" preference wins over the system locale at startup."""
    win = make_window(tmp_path, qtbot, preference="de")
    assert win.overview.title_label.text() == "Projekte"


@pytest.mark.slow
def test_system_preference_follows_system_locale(tmp_path, qapp, qtbot, monkeypatch):
    """The "system" preference resolves via the (stubbed) system locale."""

    class FakeLocale:
        def __init__(self, name):
            self._name = name

        def name(self):
            return self._name

    class FakeQLocale:
        locale_name = "de_CH"

        @staticmethod
        def system():
            return FakeLocale(FakeQLocale.locale_name)

    monkeypatch.setattr(app_module, "QLocale", FakeQLocale)
    win = make_window(tmp_path, qtbot, preference="system")
    assert win.overview.title_label.text() == "Projekte"

    FakeQLocale.locale_name = "fr_FR"  # no French catalog: English fallback
    win2 = make_window(tmp_path, qtbot, preference="system")
    assert win2.overview.title_label.text() == "Projects"


def test_builtin_titles_follow_language_user_data_does_not(window, monkeypatch):
    """Built-in BKP titles display in the active language; user data stays."""
    builtin = [t for t in window.storage.list_templates() if t.is_builtin][0]
    window.open_template(builtin)
    screen = window._template_tabs[builtin.id]

    # English active: the built-in entries show their English titles
    values = [screen.parent_combo.itemText(i) for i in range(screen.parent_combo.count())]
    assert "2 — Building" in values
    rows = {
        table_row(screen.entries_table, r)[0].strip(): table_row(screen.entries_table, r)
        for r in range(screen.entries_table.rowCount())
    }
    assert rows["2"][1] == "Building"

    # switch to German via the Preferences menu entry
    def fill(dialog):
        dialog.language_combo.setCurrentIndex(dialog.language_combo.findData("de"))

    fake_dialog_exec(monkeypatch, PreferencesDialog, fill)
    menu_action(window, "File", "Preferences…").trigger()

    values = [screen.parent_combo.itemText(i) for i in range(screen.parent_combo.count())]
    assert "2 — Gebäude" in values
    rows = {
        table_row(screen.entries_table, r)[0].strip(): table_row(screen.entries_table, r)
        for r in range(screen.entries_table.rowCount())
    }
    assert rows["2"][1] == "Gebäude"

    # a user template keeps its own texts in both languages
    user = window.storage.create_template("Mine")
    window.storage.add_entry(user.id, "A", "Alpha")
    window.open_template(user)
    uscreen = window._template_tabs[user.id]
    values = [uscreen.parent_combo.itemText(i) for i in range(uscreen.parent_combo.count())]
    assert "A — Alpha" in values


def test_status_bar_shows_active_language_code(window):
    """The status bar indicator shows the resolved language as a code."""
    assert window.language_button.text() == "EN"
    assert window.language_button.toolTip() == "Language"
    # the menu offers the same choices as the Preferences dialog
    values = [a.data() for a in window.language_menu.actions()]
    assert values == ["system", "en", "de"]
    labels = [a.text() for a in window.language_menu.actions()]
    assert labels == ["System language", "English", "Deutsch"]
    # the saved preference (default: system) is checked
    assert language_menu_action(window, "system").isChecked()
    assert not language_menu_action(window, "de").isChecked()


def test_status_bar_indicator_with_saved_german_preference(tmp_path, qapp, qtbot):
    """A saved "de" preference shows "DE" on construction."""
    win = make_window(tmp_path, qtbot, preference="de")
    assert win.language_button.text() == "DE"
    assert language_menu_action(win, "de").isChecked()


def test_status_bar_menu_switches_language_and_persists(window):
    """Picking a language in the indicator menu applies and saves it at once."""
    language_menu_action(window, "de").trigger()
    assert window.settings.value(LANGUAGE_SETTING_KEY) == "de"
    assert window.overview.title_label.text() == "Projekte"
    assert window.language_button.text() == "DE"
    assert language_menu_action(window, "de").isChecked()
    assert not language_menu_action(window, "system").isChecked()
    # menu labels follow the new active language
    assert language_menu_action(window, "system").text() == "Systemsprache"
    assert window.language_button.toolTip() == "Sprache"

    # the preference survives a relaunch
    win2 = MainWindow(str(window.storage.path), settings=window.settings)
    assert win2.language_button.text() == "DE"
    assert win2.overview.title_label.text() == "Projekte"
    win2.close()


def test_status_bar_menu_system_choice_resolves_locale(window, monkeypatch):
    """Picking "System language" saves "system" and resolves the stubbed locale."""

    class FakeLocale:
        def name(self):
            return "de_CH"

    class FakeQLocale:
        @staticmethod
        def system():
            return FakeLocale()

    monkeypatch.setattr(app_module, "QLocale", FakeQLocale)
    language_menu_action(window, "system").trigger()
    assert window.settings.value(LANGUAGE_SETTING_KEY) == "system"
    assert window.language_button.text() == "DE"
    assert window.overview.title_label.text() == "Projekte"


def test_status_bar_indicator_follows_preferences_dialog(window, monkeypatch):
    """A language change via the Preferences dialog updates the indicator."""

    def fill(dialog):
        dialog.language_combo.setCurrentIndex(dialog.language_combo.findData("de"))

    fake_dialog_exec(monkeypatch, PreferencesDialog, fill)
    menu_action(window, "File", "Preferences…").trigger()
    assert window.language_button.text() == "DE"
    assert language_menu_action(window, "de").isChecked()


def test_language_menu_marks_exactly_one_choice(window, qtbot):
    """Picking choices via real mouse clicks always marks exactly one."""
    window.show()
    assert checked_language_values(window) == ["system"]

    click_language_menu_action(qtbot, window, "de")
    assert checked_language_values(window) == ["de"]
    assert window.settings.value(LANGUAGE_SETTING_KEY) == "de"

    click_language_menu_action(qtbot, window, "en")
    assert checked_language_values(window) == ["en"]
    assert window.settings.value(LANGUAGE_SETTING_KEY) == "en"

    click_language_menu_action(qtbot, window, "system")
    assert checked_language_values(window) == ["system"]
    assert window.settings.value(LANGUAGE_SETTING_KEY) == "system"


def test_language_menu_clicking_selected_choice_keeps_it(window, qtbot):
    """Clicking the already-selected choice does not unmark it."""
    window.show()
    click_language_menu_action(qtbot, window, "de")
    assert checked_language_values(window) == ["de"]

    click_language_menu_action(qtbot, window, "de")
    assert checked_language_values(window) == ["de"]
    assert window.settings.value(LANGUAGE_SETTING_KEY) == "de"
    assert window.overview.title_label.text() == "Projekte"


def test_undo_redo_actions_disabled_without_steps(window):
    """With an empty history both actions are disabled."""
    assert not window.action_undo.isEnabled()
    assert not window.action_redo.isEnabled()


def test_undo_button_reverts_change_and_redo_reapplies(window):
    """The toolbar buttons undo and redo a data change, refreshing views."""
    make_project(window, "Demo")
    assert window.action_undo.isEnabled()
    assert len(tree_items(window.overview.tree)) == 1

    window.action_undo.trigger()
    assert window.storage.list_projects() == []
    assert len(tree_items(window.overview.tree)) == 0
    assert not window.action_undo.isEnabled()
    assert window.action_redo.isEnabled()

    window.action_redo.trigger()
    assert [p.name for p in window.storage.list_projects()] == ["Demo"]
    assert len(tree_items(window.overview.tree)) == 1
    assert window.action_undo.isEnabled()
    assert not window.action_redo.isEnabled()


def test_undo_redo_shortcuts_are_standard(window):
    """Ctrl+Z undoes; Ctrl+Shift+Z and Ctrl+Y redo."""
    assert window.action_undo.shortcut().toString() == "Ctrl+Z"
    redo = [s.toString() for s in window.action_redo.shortcuts()]
    assert "Ctrl+Shift+Z" in redo
    assert "Ctrl+Y" in redo


def test_undo_refreshes_open_project_tab(window):
    """Undoing an item addition updates the open detail tab and its total."""
    project = make_project(window, "Demo")
    detail = open_project_tab(window, project)
    window.storage.add_line_item(project.id, "a", 2, 50.0, "011")
    detail.refresh()
    assert len(item_rows(detail)) == 1

    window.undo()
    assert len(item_rows(detail)) == 0
    assert detail.total_label.text() == "Total: 0.00 CHF"


def test_redo_closes_tabs_of_newly_deleted_projects(window):
    """After undo/redo, tabs whose project no longer exists are closed."""
    project = make_project(window, "Demo")
    open_project_tab(window, project)
    window.storage.delete_project(project.id)  # recorded; tab still open

    window.undo()  # project restored: the tab stays and refreshes
    assert project.id in window._project_tabs
    assert window.storage.get_project(project.id) is not None

    window.redo()  # project deleted again: the stale tab closes
    assert project.id not in window._project_tabs
    assert window.storage.get_project(project.id) is None


def test_new_change_clears_redo_history(window):
    """A new change after an undo makes redo unavailable."""
    make_project(window, "One")
    window.undo()
    assert window.action_redo.isEnabled()
    make_project(window, "Two")
    assert not window.action_redo.isEnabled()


def test_preferences_limit_trims_undo_history(window, monkeypatch):
    """Lowering the step limit in Preferences discards the oldest steps."""
    make_project(window, "One")
    make_project(window, "Two")
    make_project(window, "Three")

    def fill(dialog):
        dialog.undo_steps_spin.setValue(1)

    fake_dialog_exec(monkeypatch, PreferencesDialog, fill)
    menu_action(window, "File", "Preferences…").trigger()

    assert window.undo_stack.max_steps == 1
    assert int(window.settings.value(UNDO_STEPS_SETTING_KEY)) == 1
    window.undo()  # only the most recent step survives
    assert [p.name for p in window.storage.list_projects()] == ["One", "Two"]
    assert not window.action_undo.isEnabled()


def test_zero_limit_disables_undo_history(window, monkeypatch):
    """A limit of 0 records no steps at all."""

    def fill(dialog):
        dialog.undo_steps_spin.setValue(0)

    fake_dialog_exec(monkeypatch, PreferencesDialog, fill)
    menu_action(window, "File", "Preferences…").trigger()

    make_project(window, "Demo")
    assert not window.action_undo.isEnabled()
    window.undo()  # no-op without steps
    assert [p.name for p in window.storage.list_projects()] == ["Demo"]


def test_undo_step_limit_persists_across_restarts(tmp_path, qtbot):
    """A saved limit is applied when a new window opens."""
    settings = QSettings(str(tmp_path / "settings.ini"), QSettings.IniFormat)
    settings.setValue(UNDO_STEPS_SETTING_KEY, 7)
    win = MainWindow(str(seeded_db_copy(tmp_path, "app.db")), settings=settings)
    qtbot.addWidget(win)
    assert win.undo_stack.max_steps == 7


def test_undo_redo_buttons_use_distinct_symbol_icons(window):
    """The Undo/Redo buttons carry non-null, distinct curved-arrow icons."""
    assert not window.action_undo.icon().isNull()
    assert not window.action_redo.icon().isNull()
    assert window.action_undo.icon().cacheKey() != window.action_redo.icon().cacheKey()


