"""Tests for language switching, preferences, and number formatting."""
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
    FakeQLocale.locale_name = "de_CH"
    monkeypatch.setattr(app_module, "QLocale", FakeQLocale)
    win = make_window(tmp_path, qtbot, preference="system")
    assert win.overview.title_label.text() == "Projekte"

    FakeQLocale.locale_name = "fr_FR"  # no French catalog: English fallback
    win2 = make_window(tmp_path, qtbot, preference="system")
    assert win2.overview.title_label.text() == "Projects"
    FakeQLocale.locale_name = "en_US"  # reset for other tests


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
    FakeQLocale.locale_name = "de_CH"
    monkeypatch.setattr(app_module, "QLocale", FakeQLocale)
    language_menu_action(window, "system").trigger()
    assert window.settings.value(LANGUAGE_SETTING_KEY) == "system"
    assert window.language_button.text() == "DE"
    assert window.overview.title_label.text() == "Projekte"
    FakeQLocale.locale_name = "en_US"  # reset for other tests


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
