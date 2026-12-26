"""Headless tests for the Kivy UI: build the app without opening a window."""
import os
import sqlite3
from unittest.mock import Mock

import pytest
from kivy.uix.button import Button

import pinke.app as app_module
from pinke.app import (
    DB_FILENAME,
    PinkeApp,
    ProjectDetailScreen,
    ProjectListScreen,
)


def make_app(tmp_path):
    app = PinkeApp(db_path=str(tmp_path / "app.db"))
    root = app.build()
    return app, root


def find_button(widget, text):
    """Find a button by its text in a Kivy widget tree."""
    if isinstance(widget, Button) and widget.text == text:
        return widget
    for child in widget.children:
        match = find_button(child, text)
        if match is not None:
            return match
    return None


def test_build_shows_empty_state(tmp_path):
    app, root = make_app(tmp_path)
    screen = root.get_screen("list")
    assert screen.empty_label.parent is not None
    assert root.current == "list"


def test_create_project_flow(tmp_path):
    app, root = make_app(tmp_path)
    screen = root.get_screen("list")

    screen.name_input.text = ""
    screen.add_project()
    assert "empty" in screen.error_label.text
    assert app.storage.list_projects() == []

    screen.name_input.text = "Demo"
    screen.add_project()
    assert screen.error_label.text == ""
    assert [p.name for p in app.storage.list_projects()] == ["Demo"]
    assert screen.empty_label.parent is None


def test_project_detail_line_items_and_total(tmp_path):
    app, root = make_app(tmp_path)
    list_screen = root.get_screen("list")
    detail = root.get_screen("detail")

    list_screen.name_input.text = "Demo"
    list_screen.add_project()
    project = app.storage.list_projects()[0]
    detail.open_project(project)
    assert detail.title_label.text == "Demo"
    assert detail.total_label.text == "Total: 0.00"

    detail.desc_input.text = "a"
    detail.qty_input.text = "2"
    detail.price_input.text = "50"
    detail.add_line_item()
    detail.desc_input.text = "b"
    detail.qty_input.text = "3"
    detail.price_input.text = "10.5"
    detail.add_line_item()
    assert detail.total_label.text == "Total: 131.50"

    detail.desc_input.text = "bad"
    detail.qty_input.text = "0"
    detail.price_input.text = "1"
    detail.add_line_item()
    assert "greater than zero" in detail.error_label.text
    assert len(app.storage.line_items_for_project(project.id)) == 2

    detail.qty_input.text = "abc"
    detail.add_line_item()
    assert "number" in detail.error_label.text

    item = app.storage.line_items_for_project(project.id)[0]
    detail.delete_line_item(item)
    assert detail.total_label.text == "Total: 31.50"


def test_delete_project_flow(tmp_path):
    app, root = make_app(tmp_path)
    list_screen = root.get_screen("list")
    list_screen.name_input.text = "Demo"
    list_screen.add_project()
    project = app.storage.list_projects()[0]
    app.storage.add_line_item(project.id, "a", 2, 50.0)

    list_screen.delete_project(project)
    assert app.storage.list_projects() == []
    assert list_screen.empty_label.parent is not None


def test_navigation_between_screens(tmp_path):
    app, root = make_app(tmp_path)
    list_screen = root.get_screen("list")
    detail = root.get_screen("detail")
    list_screen.name_input.text = "Demo"
    list_screen.add_project()
    project = app.storage.list_projects()[0]
    list_screen.open_project(project)
    assert root.current == "detail"
    assert detail.project.id == project.id
    detail.go_back()
    assert root.current == "list"


def test_screens_handle_missing_manager_and_project(storage):
    """Screens no-op when no manager or selected project is available."""
    list_screen = ProjectListScreen(storage)
    project = storage.create_project("Demo")
    list_screen.open_project(project)

    detail = ProjectDetailScreen(storage)
    detail.refresh()
    detail.add_line_item()
    detail.go_back()

    assert detail.project is None
    assert storage.line_items_for_project(project.id) == []


def test_delete_confirmation_dialog_cancel_and_confirm(tmp_path, monkeypatch):
    """Cancel preserves a project; confirmation deletes it and closes the popup."""
    popup = Mock()

    def popup_factory(**kwargs):
        """Return a popup double exposing its real content widget."""
        popup.content = kwargs["content"]
        return popup

    monkeypatch.setattr(app_module, "Popup", Mock(side_effect=popup_factory))
    app, root = make_app(tmp_path)
    list_screen = root.get_screen("list")
    list_screen.name_input.text = "Demo"
    list_screen.add_project()
    project = app.storage.list_projects()[0]

    list_screen.ask_delete(project)
    popup.open.assert_called_once_with()
    cancel = find_button(popup.content, "Cancel")
    assert cancel is not None
    cancel.dispatch("on_release")
    popup.dismiss.assert_called_once_with()
    assert app.storage.get_project(project.id) is not None

    popup.reset_mock()
    list_screen.ask_delete(project)
    confirm = find_button(popup.content, "Yes")
    assert confirm is not None
    confirm.dispatch("on_release")
    popup.dismiss.assert_called_once_with()
    assert app.storage.get_project(project.id) is None
    app.on_stop()


def test_default_database_path_and_stop_without_build():
    """The default path uses Kivy's data directory and stop tolerates no storage."""
    app = PinkeApp()
    assert app.db_path == os.path.join(app.user_data_dir, DB_FILENAME)
    assert app.storage is None
    app.on_stop()


def test_on_stop_closes_storage(tmp_path):
    """Stopping a built app closes its storage connection."""
    app, _ = make_app(tmp_path)
    storage = app.storage
    app.on_stop()
    with pytest.raises(sqlite3.ProgrammingError):
        storage.list_projects()
