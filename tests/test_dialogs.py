"""Headless tests for the dialogs in pinke.dialogs.

Line items are edited in the detail panel (``LineItemEditorPanel`` in
``pinke.app``); their coverage lives in tests/test_app.py.
"""


def test_preferences_dialog_defaults_to_system_language(tmp_path, storage, qapp):
    """The language picker defaults to "System language" and offers en/de."""
    from PySide6.QtCore import QSettings

    from pinke.dialogs import PreferencesDialog
    from pinke.i18n import LANGUAGE_SETTING_KEY

    settings = QSettings(str(tmp_path / "settings.ini"), QSettings.IniFormat)
    dialog = PreferencesDialog(settings, storage)
    assert dialog.windowTitle() == "Preferences"
    assert dialog.selected_language() == "system"
    values = [dialog.language_combo.itemData(i) for i in range(dialog.language_combo.count())]
    assert values == ["system", "en", "de"]
    labels = [dialog.language_combo.itemText(i) for i in range(dialog.language_combo.count())]
    assert labels == ["System language", "English", "Deutsch"]


def test_preferences_dialog_persists_each_choice(tmp_path, storage, qapp):
    """Accepting saves the picked preference to the QSettings key."""
    from PySide6.QtCore import QSettings

    from pinke.dialogs import PreferencesDialog
    from pinke.i18n import LANGUAGE_SETTING_KEY

    settings = QSettings(str(tmp_path / "settings.ini"), QSettings.IniFormat)
    for value in ("de", "en", "system"):
        dialog = PreferencesDialog(settings, storage)
        dialog.language_combo.setCurrentIndex(dialog.language_combo.findData(value))
        dialog.accept()
        assert settings.value(LANGUAGE_SETTING_KEY) == value


def test_preferences_dialog_preselects_saved_choice(tmp_path, storage, qapp):
    """A saved preference is preselected when the dialog opens."""
    from PySide6.QtCore import QSettings

    from pinke.dialogs import PreferencesDialog
    from pinke.i18n import LANGUAGE_SETTING_KEY

    settings = QSettings(str(tmp_path / "settings.ini"), QSettings.IniFormat)
    settings.setValue(LANGUAGE_SETTING_KEY, "de")
    dialog = PreferencesDialog(settings, storage)
    assert dialog.selected_language() == "de"


def test_preferences_dialog_undo_steps_default(tmp_path, storage, qapp):
    """The undo-step spin box defaults to 50 and allows 0..999."""
    from PySide6.QtCore import QSettings

    from pinke.dialogs import PreferencesDialog
    from pinke.undo import DEFAULT_MAX_UNDO_STEPS

    settings = QSettings(str(tmp_path / "settings.ini"), QSettings.IniFormat)
    dialog = PreferencesDialog(settings, storage)
    assert dialog.selected_undo_steps() == DEFAULT_MAX_UNDO_STEPS
    assert dialog.undo_steps_spin.minimum() == 0
    assert dialog.undo_steps_spin.maximum() == 999


def test_preferences_dialog_persists_undo_steps(tmp_path, storage, qapp):
    """Accepting saves the step limit; a reopened dialog preselects it."""
    from PySide6.QtCore import QSettings

    from pinke.dialogs import PreferencesDialog
    from pinke.undo import UNDO_STEPS_SETTING_KEY

    settings = QSettings(str(tmp_path / "settings.ini"), QSettings.IniFormat)
    dialog = PreferencesDialog(settings, storage)
    dialog.undo_steps_spin.setValue(12)
    dialog.accept()
    assert int(settings.value(UNDO_STEPS_SETTING_KEY)) == 12
    assert PreferencesDialog(settings, storage).selected_undo_steps() == 12


def test_currency_dialog_adds_a_currency(storage, qapp):
    """The add dialog validates and creates the currency on accept."""
    from pinke.dialogs import CurrencyDialog

    dialog = CurrencyDialog(storage)
    assert dialog.windowTitle() == "Add currency"
    dialog.code_input.setText("GBP")
    dialog.symbol_input.setText("£")
    dialog.position_combo.setCurrentIndex(0)  # Before the amount
    saved = dialog.save_currency()
    assert saved is not None
    assert saved.code == "GBP"
    assert storage.get_currency("GBP").symbol == "£"
    assert storage.get_currency("GBP").symbol_position == "prefix"


def test_currency_dialog_rejects_invalid_input(storage, qapp):
    """Invalid input keeps the dialog open with an error message."""
    from pinke.dialogs import CurrencyDialog

    dialog = CurrencyDialog(storage)
    dialog.code_input.setText("GB")
    assert dialog.save_currency() is None
    assert dialog.error_label.text() != ""
    assert storage.get_currency("GB") is None

    dialog.code_input.setText("CHF")  # duplicate of the seeded currency
    assert dialog.save_currency() is None
    assert "already exists" in dialog.error_label.text()


def test_currency_dialog_edit_mode_updates_symbol_and_position(storage, qapp):
    """The edit dialog is prefilled, locks the code, and updates the currency."""
    from pinke.dialogs import CurrencyDialog

    eur = storage.get_currency("EUR")
    dialog = CurrencyDialog(storage, currency=eur)
    assert dialog.windowTitle() == "Edit currency"
    assert dialog.code_input.text() == "EUR"
    assert dialog.code_input.isReadOnly()
    assert dialog.symbol_input.text() == "€"
    dialog.symbol_input.setText("EUR")
    dialog.position_combo.setCurrentIndex(0)  # Before the amount
    saved = dialog.save_currency()
    assert saved is not None
    assert storage.get_currency("EUR").symbol == "EUR"
    assert storage.get_currency("EUR").symbol_position == "prefix"


def test_currencies_tab_lists_the_configured_currencies(storage, qapp):
    """The preferences currency tab lists code, symbol, and position."""
    from pinke.dialogs import CurrenciesTab

    tab = CurrenciesTab(storage)
    assert tab.table.rowCount() == 3
    rows = [
        [tab.table.item(r, c).text() for c in range(3)] for r in range(3)
    ]
    assert rows[0] == ["CHF", "SFr.", "Before the amount"]
    assert rows[1] == ["EUR", "€", "After the amount"]
    assert rows[2] == ["USD", "$", "Before the amount"]


def test_currencies_tab_add_and_delete(storage, qapp, monkeypatch):
    """The tab adds currencies via the dialog and deletes after confirmation."""
    from PySide6.QtWidgets import QMessageBox

    from pinke.dialogs import CurrenciesTab, CurrencyDialog

    tab = CurrenciesTab(storage)

    def fake_exec(dialog):
        dialog.code_input.setText("GBP")
        dialog.symbol_input.setText("£")
        dialog.accept()
        return dialog.result()

    monkeypatch.setattr(CurrencyDialog, "exec", fake_exec)
    tab._add()
    assert storage.get_currency("GBP") is not None
    assert tab.table.rowCount() == 4

    tab.table.setCurrentCell(2, 0)  # GBP (codes order: CHF, EUR, GBP, USD)
    monkeypatch.setattr(
        QMessageBox, "question", lambda *a, **k: QMessageBox.Yes
    )
    tab._delete()
    assert storage.get_currency("GBP") is None
    assert tab.table.rowCount() == 3


def test_currencies_tab_delete_in_use_shows_error(storage, qapp, monkeypatch):
    """Deleting a currency used by a project shows the storage error."""
    from PySide6.QtWidgets import QMessageBox

    from pinke.dialogs import CurrenciesTab

    storage.create_project("Demo", currency_code="EUR")
    tab = CurrenciesTab(storage)
    tab.table.setCurrentCell(1, 0)  # EUR
    monkeypatch.setattr(
        QMessageBox, "question", lambda *a, **k: QMessageBox.Yes
    )
    tab._delete()
    assert storage.get_currency("EUR") is not None
    assert "cannot be deleted" in tab.error_label.text()


def test_preferences_dialog_has_general_currencies_and_units_tabs(tmp_path, storage, qapp):
    """The preferences dialog offers General, Currencies, and Units of measure tabs."""
    from PySide6.QtCore import QSettings

    from pinke.dialogs import PreferencesDialog

    settings = QSettings(str(tmp_path / "settings.ini"), QSettings.IniFormat)
    dialog = PreferencesDialog(settings, storage)
    titles = [dialog.tabs.tabText(i) for i in range(dialog.tabs.count())]
    assert titles == ["General", "Currencies", "Units of measure"]
    assert dialog.currencies_tab.table.rowCount() == 3
    assert dialog.units_tab.table.rowCount() == 6


def test_subproject_dialog_creates_subproject_on_accept(storage, qapp):
    """SubprojectDialog saves name + description and appends the position."""
    from pinke.dialogs import SubprojectDialog

    project = storage.create_project("Demo")
    dialog = SubprojectDialog(storage, project.id)
    qapp.processEvents()
    assert dialog.windowTitle() == "Add subproject"
    dialog.name_input.setText("Part A")
    dialog.description_edit.setPlainText("first part")
    dialog.accept()
    assert dialog.result() == 1  # accepted
    subs = storage.list_subprojects(project.id)
    assert [(s.name, s.description, s.position) for s in subs] == [("Part A", "first part", 0)]
    assert dialog.saved_subproject is not None and dialog.saved_subproject.id == subs[0].id
    dialog.deleteLater()


def test_subproject_dialog_rejects_empty_name(storage, qapp):
    """An empty name keeps the dialog open with an error and creates nothing."""
    from pinke.dialogs import SubprojectDialog

    project = storage.create_project("Demo")
    dialog = SubprojectDialog(storage, project.id)
    dialog.name_input.setText("   ")
    dialog.accept()
    assert dialog.result() == 0  # not accepted
    assert "must not be empty" in dialog.error_label.text()
    assert storage.list_subprojects(project.id) == []
    dialog.deleteLater()


def test_phase_dialog_creates_phase_on_accept(storage, qapp):
    """PhaseDialog saves name + description, appends the position, has a minimum size."""
    from pinke.dialogs import PhaseDialog

    project = storage.create_project("Demo")
    dialog = PhaseDialog(storage, project.id)
    qapp.processEvents()
    assert dialog.windowTitle() == "Add phase"
    assert dialog.minimumWidth() >= 480 and dialog.minimumHeight() >= 320
    dialog.name_input.setText("Phase A")
    dialog.description_edit.setPlainText("first phase")
    dialog.accept()
    assert dialog.result() == 1  # accepted
    phases = storage.list_phases(project.id)
    assert [(p.name, p.description, p.position) for p in phases] == [
        ("Phase A", "first phase", 0)
    ]
    assert dialog.saved_phase is not None and dialog.saved_phase.id == phases[0].id
    dialog.deleteLater()


def test_phase_dialog_edit_mode_updates_phase(storage, qapp):
    """PhaseDialog with a phase prefills the fields and updates on accept."""
    from pinke.dialogs import PhaseDialog

    project = storage.create_project("Demo")
    phase = storage.create_phase(project.id, "Phase A", "old text")
    dialog = PhaseDialog(storage, project.id, phase=phase)
    assert dialog.windowTitle() == "Edit phase"
    assert dialog.name_input.text() == "Phase A"
    assert dialog.description_edit.toPlainText() == "old text"
    dialog.name_input.setText("Phase A renamed")
    dialog.accept()
    assert dialog.result() == 1
    phases = storage.list_phases(project.id)
    assert [(p.id, p.name, p.description, p.position) for p in phases] == [
        (phase.id, "Phase A renamed", "old text", 0)
    ]
    dialog.deleteLater()


def test_phase_dialog_rejects_empty_name(storage, qapp):
    """An empty name keeps the dialog open with an error and creates nothing."""
    from pinke.dialogs import PhaseDialog

    project = storage.create_project("Demo")
    dialog = PhaseDialog(storage, project.id)
    dialog.name_input.setText("   ")
    dialog.accept()
    assert dialog.result() == 0  # not accepted
    assert "must not be empty" in dialog.error_label.text()
    assert storage.list_phases(project.id) == []
    dialog.deleteLater()


def test_unit_dialog_adds_a_unit(storage, qapp):
    """The add dialog validates and creates the unit of measure on save."""
    from pinke.dialogs import UnitDialog

    dialog = UnitDialog(storage)
    assert dialog.windowTitle() == "Add unit"
    dialog.code_input.setText("l")
    dialog.label_input.setText("Liters")
    saved = dialog.save_unit()
    assert saved is not None
    assert saved.code == "l"
    assert storage.get_unit("l").label == "Liters"


def test_unit_dialog_rejects_invalid_input(storage, qapp):
    """Invalid input keeps the dialog open with an error message."""
    from pinke.dialogs import UnitDialog

    dialog = UnitDialog(storage)
    dialog.code_input.setText("  ")
    assert dialog.save_unit() is None
    assert dialog.error_label.text() != ""
    assert storage.get_unit("") is None

    dialog.code_input.setText("h")  # duplicate of the seeded unit
    assert dialog.save_unit() is None
    assert "already exists" in dialog.error_label.text()


def test_unit_dialog_edit_mode_updates_label_and_locks_code(storage, qapp):
    """The edit dialog is prefilled, locks the code, and updates the label."""
    from pinke.dialogs import UnitDialog

    h = storage.get_unit("h")
    dialog = UnitDialog(storage, unit=h)
    assert dialog.windowTitle() == "Edit unit"
    assert dialog.code_input.text() == "h"
    assert dialog.code_input.isReadOnly()
    assert dialog.label_input.text() == "Work hours"
    dialog.label_input.setText("Stunden")
    saved = dialog.save_unit()
    assert saved is not None
    assert storage.get_unit("h").label == "Stunden"
    assert storage.get_unit("h").code == "h"


def test_units_tab_lists_the_seeded_units(storage, qapp):
    """The preferences units tab lists code and label of the seeded units."""
    from pinke.dialogs import UnitsTab

    tab = UnitsTab(storage)
    assert tab.table.rowCount() == 6
    rows = [[tab.table.item(r, c).text() for c in range(2)] for r in range(6)]
    assert rows == [
        ["h", "Work hours"],
        ["kg", "Mass"],
        ["m", "Length"],
        ["m2", "Area"],
        ["m3", "Volume"],
        ["pc", "Pieces"],
    ]


def test_units_tab_add_and_delete(storage, qapp, monkeypatch):
    """The tab adds units via the dialog and deletes after confirmation."""
    from PySide6.QtWidgets import QMessageBox

    from pinke.dialogs import UnitDialog, UnitsTab

    tab = UnitsTab(storage)

    def fake_exec(dialog):
        dialog.code_input.setText("l")
        dialog.label_input.setText("Liters")
        dialog.accept()
        return dialog.result()

    monkeypatch.setattr(UnitDialog, "exec", fake_exec)
    tab._add()
    assert storage.get_unit("l") is not None
    assert tab.table.rowCount() == 7

    tab.table.setCurrentCell(2, 0)  # l (codes order: h, kg, l, m, m2, m3, pc)
    monkeypatch.setattr(
        QMessageBox, "question", lambda *a, **k: QMessageBox.Yes
    )
    tab._delete()
    assert storage.get_unit("l") is None
    assert tab.table.rowCount() == 6


def test_units_tab_delete_in_use_shows_error(storage, qapp, monkeypatch):
    """Deleting a unit used by a line item shows the storage error."""
    from PySide6.QtWidgets import QMessageBox

    from pinke.dialogs import UnitsTab

    p = storage.create_project("Demo")
    storage.add_line_item(p.id, "work", 8, 120.0, "011", unit_code="h")
    tab = UnitsTab(storage)
    tab.table.setCurrentCell(0, 0)  # h
    monkeypatch.setattr(
        QMessageBox, "question", lambda *a, **k: QMessageBox.Yes
    )
    tab._delete()
    assert storage.get_unit("h") is not None
    assert "cannot be deleted" in tab.error_label.text()


def test_preferences_dialog_rounding_amount_default_and_persistence(tmp_path, storage, qapp):
    """The rounding amount defaults to 5000, persists, and is preselected."""
    from PySide6.QtCore import QSettings

    from pinke.dialogs import PreferencesDialog
    from pinke.i18n import DEFAULT_ROUNDING, ROUNDING_SETTING_KEY

    settings = QSettings(str(tmp_path / "settings.ini"), QSettings.IniFormat)
    dialog = PreferencesDialog(settings, storage)
    assert dialog.selected_rounding_amount() == DEFAULT_ROUNDING == 5000
    assert dialog.rounding_spin.minimum() == 1

    dialog.rounding_spin.setValue(2500)
    dialog.accept()
    assert int(settings.value(ROUNDING_SETTING_KEY)) == 2500
    assert PreferencesDialog(settings, storage).selected_rounding_amount() == 2500
