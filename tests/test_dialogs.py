"""Headless tests for the creation dialogs in pinke.dialogs."""
import pytest
from PySide6.QtWidgets import QDialog

from pinke.cbs import INDENT
from pinke.dialogs import LineItemDialog, ProjectDialog


@pytest.fixture
def project(storage):
    """A project on the built-in template."""
    return storage.create_project("Demo")


def test_project_dialog_defaults_to_builtin_template(storage, qapp):
    dialog = ProjectDialog(storage)
    builtin = [t for t in storage.list_templates() if t.is_builtin][0]
    assert dialog.template_combo.currentText() == builtin.name
    assert dialog.selected_template_id() == builtin.id


def test_project_dialog_creates_project(storage, qapp):
    dialog = ProjectDialog(storage)
    dialog.name_input.setText("Demo")
    project = dialog.create_project()
    assert project is not None
    assert project.name == "Demo"
    assert dialog.error_label.text() == ""
    assert [p.name for p in storage.list_projects()] == ["Demo"]


def test_project_dialog_rejects_empty_name(storage, qapp):
    dialog = ProjectDialog(storage)
    dialog.name_input.setText("")
    assert dialog.create_project() is None
    assert "empty" in dialog.error_label.text()
    assert storage.list_projects() == []


def test_project_dialog_accept_only_on_success(storage, qapp):
    dialog = ProjectDialog(storage)
    dialog.name_input.setText("")
    dialog.accept()
    assert dialog.result() != QDialog.Accepted
    assert dialog.created_project is None

    dialog.name_input.setText("Demo")
    dialog.accept()
    assert dialog.result() == QDialog.Accepted
    assert dialog.created_project is not None
    assert dialog.created_project.name == "Demo"


def test_project_dialog_picks_another_template(storage, qapp):
    other = storage.create_template("My plan")
    dialog = ProjectDialog(storage)
    index = dialog.template_combo.findText("My plan")
    dialog.template_combo.setCurrentIndex(index)
    dialog.name_input.setText("Demo")
    project = dialog.create_project()
    assert project.cbs_template_id == other.id


def test_line_item_dialog_code_combo_shows_tree_order(storage, project, qapp):
    dialog = LineItemDialog(storage, project)
    values = [dialog.code_combo.itemText(i) for i in range(dialog.code_combo.count())]
    assert "2 — Building" in values
    assert INDENT + "21 — Shell 1" in values
    assert values.index("2 — Building") < values.index(INDENT + "21 — Shell 1")


def test_line_item_dialog_adds_valid_item(storage, project, qapp):
    dialog = LineItemDialog(storage, project)
    dialog.desc_input.setText("a")
    dialog.qty_input.setText("2")
    dialog.price_input.setText("50")
    index = [dialog.code_combo.itemText(i) for i in range(dialog.code_combo.count())].index(
        "2 — Building"
    )
    dialog.code_combo.setCurrentIndex(index)
    item = dialog.save()
    assert item is not None
    assert item.cbs_code == "2"
    assert dialog.error_label.text() == ""
    assert len(storage.line_items_for_project(project.id)) == 1


def test_line_item_dialog_rejects_invalid_values(storage, project, qapp):
    dialog = LineItemDialog(storage, project)
    dialog.desc_input.setText("bad")
    dialog.qty_input.setText("0")
    dialog.price_input.setText("1")
    assert dialog.save() is None
    assert "greater than zero" in dialog.error_label.text()

    dialog.qty_input.setText("abc")
    assert dialog.save() is None
    assert "number" in dialog.error_label.text()
    assert storage.line_items_for_project(project.id) == []


def test_line_item_dialog_accept_only_on_success(storage, project, qapp):
    dialog = LineItemDialog(storage, project)
    dialog.desc_input.setText("a")
    dialog.qty_input.setText("0")
    dialog.price_input.setText("1")
    dialog.accept()
    assert dialog.result() != QDialog.Accepted
    assert dialog.created_item is None

    dialog.qty_input.setText("2")
    dialog.accept()
    assert dialog.result() == QDialog.Accepted
    assert dialog.created_item is not None


def test_line_item_dialog_edit_mode_prefills_fields(storage, project, qapp):
    item = storage.add_line_item(project.id, "a", 2, 50.0, "2")
    dialog = LineItemDialog(storage, project, item=item)
    assert dialog.windowTitle() == "Edit item"
    assert dialog.desc_input.text() == "a"
    assert dialog.qty_input.text() == "2"
    assert dialog.price_input.text() == "50.00"
    assert dialog.selected_code() == "2"


def test_line_item_dialog_edit_updates_item(storage, project, qapp):
    item = storage.add_line_item(project.id, "a", 2, 50.0, "2")
    dialog = LineItemDialog(storage, project, item=item)
    dialog.desc_input.setText("b")
    dialog.qty_input.setText("3")
    dialog.price_input.setText("10.5")
    updated = dialog.save()
    assert updated is not None
    assert updated.id == item.id
    items = storage.line_items_for_project(project.id)
    assert len(items) == 1
    assert items[0].description == "b"
    assert items[0].quantity == 3
    assert items[0].unit_price == 10.5


def test_line_item_dialog_edit_rejects_invalid(storage, project, qapp):
    item = storage.add_line_item(project.id, "a", 2, 50.0, "2")
    dialog = LineItemDialog(storage, project, item=item)
    dialog.qty_input.setText("0")
    assert dialog.save() is None
    assert "greater than zero" in dialog.error_label.text()
    unchanged = storage.line_items_for_project(project.id)[0]
    assert unchanged.description == "a"
    assert unchanged.quantity == 2


def test_dialog_texts_follow_the_active_language(storage, qapp):
    """Dialog titles, labels, and placeholders are translated to German."""
    from pinke.i18n import GERMAN, set_language

    set_language(GERMAN)
    try:
        dialog = ProjectDialog(storage)
        assert dialog.windowTitle() == "Projekt hinzufügen"
        assert dialog.name_input.placeholderText() == "Projektname"

        project = storage.create_project("Demo")
        item_dialog = LineItemDialog(storage, project)
        assert item_dialog.windowTitle() == "Position hinzufügen"
        assert item_dialog.desc_input.placeholderText() == "Beschreibung"
        assert item_dialog.qty_input.placeholderText() == "Menge"
        assert item_dialog.price_input.placeholderText() == "Preis"
    finally:
        set_language("en")


def test_preferences_dialog_defaults_to_system_language(tmp_path, qapp):
    """The language picker defaults to "System language" and offers en/de."""
    from PySide6.QtCore import QSettings

    from pinke.dialogs import PreferencesDialog
    from pinke.i18n import LANGUAGE_SETTING_KEY

    settings = QSettings(str(tmp_path / "settings.ini"), QSettings.IniFormat)
    dialog = PreferencesDialog(settings)
    assert dialog.windowTitle() == "Preferences"
    assert dialog.selected_language() == "system"
    values = [dialog.language_combo.itemData(i) for i in range(dialog.language_combo.count())]
    assert values == ["system", "en", "de"]
    labels = [dialog.language_combo.itemText(i) for i in range(dialog.language_combo.count())]
    assert labels == ["System language", "English", "Deutsch"]


def test_preferences_dialog_persists_each_choice(tmp_path, qapp):
    """Accepting saves the picked preference to the QSettings key."""
    from PySide6.QtCore import QSettings

    from pinke.dialogs import PreferencesDialog
    from pinke.i18n import LANGUAGE_SETTING_KEY

    settings = QSettings(str(tmp_path / "settings.ini"), QSettings.IniFormat)
    for value in ("de", "en", "system"):
        dialog = PreferencesDialog(settings)
        dialog.language_combo.setCurrentIndex(dialog.language_combo.findData(value))
        dialog.accept()
        assert settings.value(LANGUAGE_SETTING_KEY) == value


def test_preferences_dialog_preselects_saved_choice(tmp_path, qapp):
    """A saved preference is preselected when the dialog opens."""
    from PySide6.QtCore import QSettings

    from pinke.dialogs import PreferencesDialog
    from pinke.i18n import LANGUAGE_SETTING_KEY

    settings = QSettings(str(tmp_path / "settings.ini"), QSettings.IniFormat)
    settings.setValue(LANGUAGE_SETTING_KEY, "de")
    dialog = PreferencesDialog(settings)
    assert dialog.selected_language() == "de"


def test_preferences_dialog_german_labels(tmp_path, qapp):
    """The Preferences dialog itself speaks German when German is active."""
    from PySide6.QtCore import QSettings

    from pinke.dialogs import PreferencesDialog
    from pinke.i18n import GERMAN, set_language

    set_language(GERMAN)
    try:
        settings = QSettings(str(tmp_path / "settings.ini"), QSettings.IniFormat)
        dialog = PreferencesDialog(settings)
        assert dialog.windowTitle() == "Einstellungen"
        labels = [dialog.language_combo.itemText(i) for i in range(dialog.language_combo.count())]
        assert labels[0] == "Systemsprache"
    finally:
        set_language("en")


def test_preferences_dialog_undo_steps_default(tmp_path, qapp):
    """The undo-step spin box defaults to 50 and allows 0..999."""
    from PySide6.QtCore import QSettings

    from pinke.dialogs import PreferencesDialog
    from pinke.undo import DEFAULT_MAX_UNDO_STEPS

    settings = QSettings(str(tmp_path / "settings.ini"), QSettings.IniFormat)
    dialog = PreferencesDialog(settings)
    assert dialog.selected_undo_steps() == DEFAULT_MAX_UNDO_STEPS
    assert dialog.undo_steps_spin.minimum() == 0
    assert dialog.undo_steps_spin.maximum() == 999


def test_preferences_dialog_persists_undo_steps(tmp_path, qapp):
    """Accepting saves the step limit; a reopened dialog preselects it."""
    from PySide6.QtCore import QSettings

    from pinke.dialogs import PreferencesDialog
    from pinke.undo import UNDO_STEPS_SETTING_KEY

    settings = QSettings(str(tmp_path / "settings.ini"), QSettings.IniFormat)
    dialog = PreferencesDialog(settings)
    dialog.undo_steps_spin.setValue(12)
    dialog.accept()
    assert int(settings.value(UNDO_STEPS_SETTING_KEY)) == 12
    assert PreferencesDialog(settings).selected_undo_steps() == 12


def test_preferences_dialog_german_undo_label(tmp_path, qapp):
    """The undo-step row label is translated when German is active."""
    from PySide6.QtCore import QSettings
    from PySide6.QtWidgets import QLabel

    from pinke.dialogs import PreferencesDialog
    from pinke.i18n import GERMAN, set_language

    set_language(GERMAN)
    try:
        settings = QSettings(str(tmp_path / "settings.ini"), QSettings.IniFormat)
        dialog = PreferencesDialog(settings)
        texts = [label.text() for label in dialog.findChildren(QLabel)]
        assert "Maximale Undo-Schritte" in texts
    finally:
        set_language("en")
