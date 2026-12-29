"""Tests for the main window: menus, toolbar, tabs, language, status bar, undo/redo, window geometry."""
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


def test_cbs_templates_toolbar_icon_and_navigation(window):
    """The overview uses the drawn hierarchy icon and keeps CBS navigation."""
    from pinke.ui_helpers import make_hierarchical_list_icon

    action = next(action for action in window.toolbar.actions() if action.text() == "CBS templates")
    expected = make_hierarchical_list_icon().pixmap(32, 32).toImage()
    assert action.icon().pixmap(32, 32).toImage() == expected
    assert action.toolTip() == "CBS templates"

    action.trigger()

    assert window.tabs.currentWidget() is window.cbs_overview


def test_cbs_editor_add_action_uses_page_with_plus_icon(window):
    """The CBS entry editor's Add action shows the same page-with-plus icon as Add project."""
    from pinke.ui_helpers import make_page_with_plus_icon

    template = window.storage.create_template("T")
    window.open_template(template)
    action = next(a for a in window.toolbar.actions() if a.text() == "Add")
    expected = make_page_with_plus_icon().pixmap(32, 32).toImage()
    assert action.icon().pixmap(32, 32).toImage() == expected
    assert action.toolTip() == "Add"


def test_menu_new_project_opens_detail_panel(window):
    menu_action(window, "File", "New project").trigger()
    panel = window.overview.panel
    assert window.tabs.currentWidget() is window.overview
    assert not panel.isHidden() and panel.creating
    panel.name_input.setText("Demo")
    panel.save_button.click()
    assert [p.name for p in window.storage.list_projects()] == ["Demo"]
    assert len(tree_items(window.overview.tree)) == 1


def test_no_actions_menu_but_toolbar_keeps_tab_actions(window):
    """The menu bar has no Actions menu; the toolbar still lists the tab actions."""
    titles = {a.menu().title() for a in window.menuBar().actions()}
    assert "Actions" not in titles
    bar = action_texts(window)
    assert "Add project" in bar and "Undo" in bar and "Redo" in bar

    # on a CBS editor tab the toolbar shows the editor's actions
    template = window.storage.create_template("T")
    window.open_template(template)
    bar = action_texts(window)
    assert "Duplicate" in bar and "Expand to level…" in bar


def test_edit_menu_usual_entries_and_per_tab_state(window):
    """Edit menu: Undo/Redo always; clipboard entries are the active tab's
    shared actions when it has them, disabled placeholders otherwise."""
    # the overview has all clipboard actions: the Edit entries are the same QActions
    edit = {a.text(): a for a in window.menu_edit.actions() if a.text()}
    assert "Undo" in edit and "Redo" in edit
    for label in ("Cut", "Copy", "Paste", "Duplicate", "Delete"):
        assert label in edit and edit[label].isEnabled()
        assert edit[label] in window.toolbar.actions()  # shared with the toolbar

    # a project detail tab has only Delete: the others are disabled placeholders
    project = make_project(window, "Demo")
    open_project_tab(window, project)
    edit = {a.text(): a for a in window.menu_edit.actions() if a.text()}
    assert edit["Delete"].isEnabled() and edit["Delete"] in window.toolbar.actions()
    for label in ("Cut", "Copy", "Paste", "Duplicate"):
        assert not edit[label].isEnabled()


def test_windows_typical_shortcuts(window):
    """File/Help and the tab actions carry the Windows-typical shortcuts."""
    def keys(action):
        return {s.toString() for s in action.shortcuts()}

    assert "Ctrl+N" in keys(window.action_new_project)
    assert "Ctrl+Q" in keys(window.action_quit)
    assert "Ctrl+," in keys(window.action_preferences)
    assert "F1" in keys(window.action_about)
    assert "Ctrl+Z" in keys(window.action_undo)
    assert "Ctrl+Y" in keys(window.action_redo)

    # overview tab actions
    by_text = {a.text(): a for a in window.toolbar.actions()}
    assert "Ctrl+C" in keys(by_text["Copy"])
    assert "Ctrl+X" in keys(by_text["Cut"])
    assert "Ctrl+V" in keys(by_text["Paste"])
    assert "Ctrl+D" in keys(by_text["Duplicate"])
    assert "Del" in keys(by_text["Delete"])

    # CBS overview tab: template/folder and clipboard actions
    window.open_cbs_overview()
    by_text = {a.text(): a for a in window.toolbar.actions()}
    assert "Ctrl+Shift+N" in keys(by_text["Add template"])
    assert "Del" in keys(by_text["Delete"])
    assert "Ctrl+C" in keys(by_text["Copy"])
    assert "Ctrl+X" in keys(by_text["Cut"])
    assert "Ctrl+V" in keys(by_text["Paste"])
    assert "Ctrl+D" in keys(by_text["Duplicate"])

    # CBS editor tab: arrow-key reorder actions
    template = window.storage.create_template("T")
    window.open_template(template)
    by_text = {a.text(): a for a in window.toolbar.actions()}
    assert "Alt+Up" in keys(by_text["Up"])
    assert "Alt+Down" in keys(by_text["Down"])
    assert "Alt+Right" in keys(by_text["In"])
    assert "Alt+Left" in keys(by_text["Out"])
    assert "Ctrl+D" in keys(by_text["Duplicate"])
    assert "Del" in keys(by_text["Delete"])


def test_menu_entry_is_same_action_as_toolbar(window):
    """A menu entry is the same QAction as the toolbar button, so triggering
    the menu runs the same handler."""
    template = window.storage.create_template("T")
    window.open_template(template)
    screen = window._template_tabs[template.id]
    window.storage.add_entry(template.id, "A", "Alpha")
    screen.refresh()
    item = tree_items(screen.entries_tree)[0]
    screen.entries_tree.setCurrentItem(item)

    edit_copy = next(a for a in window.menu_edit.actions() if a.text() == "Copy")
    toolbar_copy = next(a for a in window.toolbar.actions() if a.text() == "Copy")
    assert edit_copy is toolbar_copy
    edit_copy.trigger()
    entry_id = item.data(0, Qt.ItemDataRole.UserRole)
    assert screen._clipboard == (entry_id, "copy")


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


def test_deleting_template_closes_its_editor_tab(window, monkeypatch):
    monkeypatch.setattr(
        app_module.QMessageBox, "question", staticmethod(lambda *a, **k: app_module.QMessageBox.Yes)
    )
    window.open_cbs_overview()
    cbs = window.cbs_overview
    template = window.storage.create_template("My plan")
    cbs.refresh()
    window.open_template(template)
    assert window.tabs.count() == 3  # overview + CBS overview + editor

    cbs.tree.setCurrentItem(cbs._items[("template", template.id)])
    cbs.delete_selected()
    assert template.id not in window._template_tabs
    assert window.tabs.count() == 2


def test_renamed_template_updates_tab_text(window):
    template = window.storage.create_template("My plan")
    window.open_template(template)
    screen = window._template_tabs[template.id]
    index = window.tabs.indexOf(screen)
    assert window.tabs.tabText(index) == "My plan"

    window.storage.rename_template(template.id, "Renamed")
    screen.refresh()
    assert window.tabs.tabText(index) == "Renamed"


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
    assert menus == {"Datei", "Bearbeiten", "CBS", "Hilfe"}
    assert menu_action(win, "File", "Neues Projekt") is not None
    assert menu_action(win, "File", "Projekt exportieren…") is not None
    assert menu_action(win, "File", "Projekt importieren…") is not None
    assert menu_action(win, "CBS", "CBS-Vorlage exportieren…") is not None
    assert menu_action(win, "CBS", "CBS-Vorlage importieren…") is not None
    assert menu_action(win, "File", "Einstellungen…") is not None
    assert menu_action(win, "File", "Beenden") is not None
    assert menu_action(win, "Help", "Über") is not None
    assert action_texts(win) == [
        "Projekt hinzufügen",
        "Neuer Ordner",
        "Löschen",
        "Kopieren",
        "Ausschneiden",
        "Einfügen",
        "Duplizieren",
        "Alle aufklappen",
        "Alle zuklappen",
        "Bis Ebene aufklappen…",
        "CBS-Vorlagen",
        "Kostenübersicht",
        "",
        "Rückgängig",
        "Wiederholen",
    ]
    assert win.tabs.tabText(0) == "Projekte"

    project = make_project(win, "Demo")
    select_tree_row(win.overview.tree, 0)
    assert win.overview.panel.created_label.text() == "Erstellt"
    assert win.overview.panel.modified_label.text() == "Zuletzt geändert"
    detail = open_project_tab(win, project)
    assert tree_headers(detail.items_tree) == [
        "CBS-Code",
        "Beschreibung",
        "Menge",
        "Einzelpreis",
        "Summe in lokaler Währung",
        "Währung",
        "Gesamtsumme",
    ]
    assert project_total_text(detail) == "SFr. 0"  # German decimal comma
    assert action_texts(win) == [
        "Position hinzufügen",
        "Löschen",
        "Alle aufklappen",
        "Alle zuklappen",
        "Bis Ebene aufklappen…",
        "Wechselkurse",
        "Kostenübersicht",
        "",
        "Rückgängig",
        "Wiederholen",
    ]

    win.open_cbs_overview()
    assert tree_headers(win.cbs_overview.tree) == ["Vorlage", "Beschreibung"]
    assert action_texts(win) == [
        "Vorlage hinzufügen",
        "Neuer Ordner",
        "Löschen",
        "Kopieren",
        "Ausschneiden",
        "Einfügen",
        "Duplizieren",
        "Alle aufklappen",
        "Alle zuklappen",
        "Bis Ebene aufklappen…",
        "",
        "Rückgängig",
        "Wiederholen",
    ]
    template = win.storage.list_templates()[0]
    win.cbs_overview.tree.setCurrentItem(win.cbs_overview._items[("template", template.id)])
    assert win.cbs_overview.panel.created_label.text() == "Erstellt"
    assert win.cbs_overview.panel.modified_label.text() == "Zuletzt geändert"
    win.open_template(template)
    screen = win._template_tabs[template.id]
    assert tree_headers(screen.entries_tree) == ["Code", "Beschreibung"]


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
        "Löschen",
        "Kopieren",
        "Ausschneiden",
        "Einfügen",
        "Duplizieren",
        "Alle aufklappen",
        "Alle zuklappen",
        "Bis Ebene aufklappen…",
        "CBS-Vorlagen",
        "Kostenübersicht",
        "",
        "Rückgängig",
        "Wiederholen",
    ]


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


def test_page_with_plus_icon_is_a_big_page_with_badge(qapp):
    """The Add project / Add item icon is a large page with a plus badge: the
    sheet fills the icon canvas minus the margin (not a small sheet), and the
    badge with its plus strokes sits on the bottom-right corner."""
    from pinke.ui_helpers import make_page_with_plus_icon

    size = 32
    image = make_page_with_plus_icon(size).pixmap(size, size).toImage()
    margin = size // 8

    def opaque(x, y):
        return image.pixelColor(x, y).alpha() > 0

    def dark(x, y):
        c = image.pixelColor(x, y)
        return c.alpha() > 0 and (c.red() + c.green() + c.blue()) < 3 * 128

    # the page is big: painted at the top-left and top-right inside the
    # margin box, outside the badge area
    assert opaque(margin + 1, margin + 1)
    assert opaque(size - margin - 2, margin + 1)
    # the badge overlaps the page's bottom-right corner (inside the ellipse)
    badge = size // 2
    left = size - badge - margin // 2
    assert opaque(left + badge - 3, left + badge - 3)
    # the plus strokes cross the badge center
    center = left + badge // 2
    assert dark(center, center)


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
    assert project_total_text(detail) == "SFr. 0"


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


def test_preferences_number_format_defaults(window):
    """The General tab defaults to 0 decimals, separator on, no custom separators."""
    dialog = PreferencesDialog(window.settings, window.storage, window)
    assert dialog.decimals_spin.minimum() == 0
    assert dialog.decimals_spin.maximum() == 6
    assert dialog.decimals_spin.value() == 0
    assert dialog.separator_check.isChecked()
    assert dialog.selected_decimals() == 0
    assert dialog.selected_thousands_separator() is True
    assert not dialog.custom_separators_check.isChecked()
    assert not dialog.decimal_separator_edit.isEnabled()
    assert not dialog.group_separator_edit.isEnabled()
    # the fields are prefilled with the locale's separator characters
    assert dialog.decimal_separator_edit.text() == "."
    assert dialog.group_separator_edit.text() == ","
    assert dialog.selected_custom_separators() is False
    assert dialog.selected_decimal_separator() == ""
    assert dialog.selected_group_separator() == ""


def test_preferences_custom_separators_apply_immediately(window, monkeypatch):
    """Custom separator characters persist and re-render amounts at once."""
    project = make_project(window, "Demo")
    window.storage.add_line_item(project.id, "x", 1, 1234567.891, "011")
    detail = open_project_tab(window, project)
    assert project_total_text(detail) == "SFr. 1,234,568"

    def fill(dialog):
        dialog.decimals_spin.setValue(2)
        dialog.custom_separators_check.setChecked(True)
        dialog.decimal_separator_edit.setText(".")
        dialog.group_separator_edit.setText(",")

    fake_dialog_exec(monkeypatch, PreferencesDialog, fill)
    menu_action(window, "File", "Preferences…").trigger()

    assert str(window.settings.value(CUSTOM_SEPARATORS_SETTING_KEY)).lower() == "true"
    assert window.settings.value(DECIMAL_SEPARATOR_SETTING_KEY) == "."
    assert window.settings.value(GROUP_SEPARATOR_SETTING_KEY) == ","
    assert decimal_separator_override() == "."
    assert group_separator_override() == ","
    assert project_total_text(detail) == "SFr. 1,234,567.89"


def test_preferences_identical_separators_stay_open_with_error(window, monkeypatch):
    """Same character in both separator fields: error shown, nothing persisted."""
    dialogs = []

    def fill(dialog):
        dialogs.append(dialog)
        dialog.custom_separators_check.setChecked(True)
        dialog.decimal_separator_edit.setText(".")
        dialog.group_separator_edit.setText(".")

    fake_dialog_exec(monkeypatch, PreferencesDialog, fill)
    menu_action(window, "File", "Preferences…").trigger()

    dialog = dialogs[0]
    assert dialog.result() == 0  # not accepted
    assert dialog.error_label.text() != ""
    assert window.settings.value(CUSTOM_SEPARATORS_SETTING_KEY) is None
    assert decimal_separator_override() is None
    assert group_separator_override() is None


def test_preferences_unchecking_custom_separators_clears_them(window, monkeypatch):
    """Unchecking 'Custom separators' clears the stored characters."""
    window.settings.setValue(CUSTOM_SEPARATORS_SETTING_KEY, True)
    window.settings.setValue(DECIMAL_SEPARATOR_SETTING_KEY, ".")
    window.settings.setValue(GROUP_SEPARATOR_SETTING_KEY, ",")

    def fill(dialog):
        dialog.custom_separators_check.setChecked(False)

    fake_dialog_exec(monkeypatch, PreferencesDialog, fill)
    menu_action(window, "File", "Preferences…").trigger()

    assert str(window.settings.value(CUSTOM_SEPARATORS_SETTING_KEY)).lower() == "false"
    assert window.settings.value(DECIMAL_SEPARATOR_SETTING_KEY) == ""
    assert window.settings.value(GROUP_SEPARATOR_SETTING_KEY) == ""
    assert decimal_separator_override() is None
    assert group_separator_override() is None


def test_custom_separators_persist_across_restarts(tmp_path, qtbot):
    """Saved separator overrides are applied when a new window opens."""
    settings = QSettings(str(tmp_path / "settings.ini"), QSettings.IniFormat)
    settings.setValue(DECIMALS_SETTING_KEY, 2)
    settings.setValue(CUSTOM_SEPARATORS_SETTING_KEY, True)
    settings.setValue(DECIMAL_SEPARATOR_SETTING_KEY, ".")
    settings.setValue(GROUP_SEPARATOR_SETTING_KEY, " ")
    win = MainWindow(str(seeded_db_copy(tmp_path, "app.db")), settings=settings)
    qtbot.addWidget(win)
    assert current_decimals() == 2
    assert decimal_separator_override() == "."
    assert group_separator_override() == " "


def test_preferences_number_format_applies_immediately(window, monkeypatch):
    """Confirming a format change persists it and re-renders amounts at once."""
    project = make_project(window, "Demo")
    window.storage.add_line_item(project.id, "x", 1, 131.5, "011")
    detail = open_project_tab(window, project)
    assert project_total_text(detail) == "SFr. 132"

    def fill(dialog):
        dialog.decimals_spin.setValue(2)
        dialog.separator_check.setChecked(False)

    fake_dialog_exec(monkeypatch, PreferencesDialog, fill)
    menu_action(window, "File", "Preferences…").trigger()

    assert int(window.settings.value(DECIMALS_SETTING_KEY)) == 2
    assert str(window.settings.value(THOUSANDS_SEPARATOR_SETTING_KEY)).lower() == "false"
    assert current_decimals() == 2
    assert current_thousands_separator() is False
    assert project_total_text(detail) == "SFr. 131.50"


def test_preferences_thousands_separator_renders_group_separator(window, monkeypatch):
    """With the separator on, large amounts show the language's group separator."""
    project = make_project(window, "Demo")
    window.storage.add_line_item(project.id, "x", 1, 1234567.891, "011")
    detail = open_project_tab(window, project)
    assert project_total_text(detail) == "SFr. 1,234,568"

    def fill(dialog):
        dialog.decimals_spin.setValue(2)

    fake_dialog_exec(monkeypatch, PreferencesDialog, fill)
    menu_action(window, "File", "Preferences…").trigger()

    assert current_decimals() == 2
    assert current_thousands_separator() is True
    assert project_total_text(detail) == "SFr. 1,234,567.89"


def test_number_format_persists_across_restarts(tmp_path, qtbot):
    """Saved format preferences are applied when a new window opens."""
    settings = QSettings(str(tmp_path / "settings.ini"), QSettings.IniFormat)
    settings.setValue(DECIMALS_SETTING_KEY, 3)
    settings.setValue(THOUSANDS_SEPARATOR_SETTING_KEY, False)
    win = MainWindow(str(seeded_db_copy(tmp_path, "app.db")), settings=settings)
    qtbot.addWidget(win)
    assert current_decimals() == 3
    assert current_thousands_separator() is False


def test_main_window_selection_resolvers_prefer_active_detail_tabs(window):
    """Main-window resolvers prefer detail objects, then overview selections."""
    assert window.selected_project_id() is None
    assert window.selected_template_id() is None
    first = make_project(window, "A project")
    second = make_project(window, "B project")
    select_tree_row(window.overview.tree, 0)
    assert window.selected_project_id() == first.id

    open_project_tab(window, second)
    assert window.selected_project_id() == second.id

    first_template = window.storage.create_template("A template")
    second_template = window.storage.create_template("B template")
    window.cbs_overview.refresh()
    window.cbs_overview.tree.setCurrentItem(
        window.cbs_overview._items[("template", first_template.id)]
    )
    assert window.selected_template_id() == first_template.id
    window.open_template(second_template)
    assert window.selected_template_id() == second_template.id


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




def test_message_box_text_wraps_and_stays_visible(window):
    """Message-box texts wrap onto multiple lines instead of overflowing."""
    from PySide6.QtWidgets import QApplication, QLabel, QMessageBox

    long_text = "CBS template cannot be changed while the project has line items. " * 6
    box = QMessageBox(window)
    box.setText(long_text)
    box.show()
    QApplication.instance().processEvents()
    label = box.findChild(QLabel, "qt_msgbox_label")
    assert label is not None
    assert label.wordWrap()
    # the dialog stays within the screen and the text needs more than one line
    screen_width = window.screen().availableGeometry().width()
    assert box.width() <= screen_width
    assert label.heightForWidth(label.width()) > label.fontMetrics().height()
    box.close()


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
