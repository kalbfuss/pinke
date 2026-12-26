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
    assert "2 — Gebäude" in values
    assert INDENT + "21 — Rohbau 1" in values
    assert values.index("2 — Gebäude") < values.index(INDENT + "21 — Rohbau 1")


def test_line_item_dialog_adds_valid_item(storage, project, qapp):
    dialog = LineItemDialog(storage, project)
    dialog.desc_input.setText("a")
    dialog.qty_input.setText("2")
    dialog.price_input.setText("50")
    index = [dialog.code_combo.itemText(i) for i in range(dialog.code_combo.count())].index(
        "2 — Gebäude"
    )
    dialog.code_combo.setCurrentIndex(index)
    item = dialog.add_line_item()
    assert item is not None
    assert item.cbs_code == "2"
    assert dialog.error_label.text() == ""
    assert len(storage.line_items_for_project(project.id)) == 1


def test_line_item_dialog_rejects_invalid_values(storage, project, qapp):
    dialog = LineItemDialog(storage, project)
    dialog.desc_input.setText("bad")
    dialog.qty_input.setText("0")
    dialog.price_input.setText("1")
    assert dialog.add_line_item() is None
    assert "greater than zero" in dialog.error_label.text()

    dialog.qty_input.setText("abc")
    assert dialog.add_line_item() is None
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
