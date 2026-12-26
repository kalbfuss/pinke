"""Headless tests for the Kivy UI: build the app without opening a window."""
from pinke.app import PinkeApp


def make_app(tmp_path):
    app = PinkeApp(db_path=str(tmp_path / "app.db"))
    root = app.build()
    return app, root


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
