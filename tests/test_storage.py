import pytest

from pinke.storage import Storage
from pinke.validation import ValidationError


def test_create_and_list_projects(storage):
    p = storage.create_project("Demo")
    assert p.id is not None
    assert p.name == "Demo"
    assert [x.name for x in storage.list_projects()] == ["Demo"]


def test_create_project_rejects_empty_name(storage):
    with pytest.raises(ValidationError):
        storage.create_project("   ")
    assert storage.list_projects() == []


def test_get_project(storage):
    p = storage.create_project("Demo")
    assert storage.get_project(p.id).name == "Demo"
    assert storage.get_project(9999) is None


def test_delete_project_removes_line_items(storage):
    p = storage.create_project("Demo")
    storage.add_line_item(p.id, "work", 2, 50.0)
    storage.delete_project(p.id)
    assert storage.list_projects() == []
    assert storage.line_items_for_project(p.id) == []


def test_add_line_item_and_total(storage):
    p = storage.create_project("Demo")
    storage.add_line_item(p.id, "a", 2, 50.00)
    storage.add_line_item(p.id, "b", 3, 10.50)
    assert storage.project_total(p.id) == 131.50
    items = storage.line_items_for_project(p.id)
    assert [i.description for i in items] == ["a", "b"]


def test_add_line_item_validation(storage):
    p = storage.create_project("Demo")
    with pytest.raises(ValidationError):
        storage.add_line_item(p.id, "", 1, 1.0)
    with pytest.raises(ValidationError):
        storage.add_line_item(p.id, "x", 0, 1.0)
    with pytest.raises(ValidationError):
        storage.add_line_item(p.id, "x", -1, 1.0)
    with pytest.raises(ValidationError):
        storage.add_line_item(p.id, "x", 1, -1.0)
    with pytest.raises(ValidationError):
        storage.add_line_item(9999, "x", 1, 1.0)
    assert storage.line_items_for_project(p.id) == []


def test_update_line_item(storage):
    p = storage.create_project("Demo")
    item = storage.add_line_item(p.id, "a", 2, 50.0)
    updated = storage.update_line_item(item.id, "b", 3, 10.5)
    assert updated.description == "b"
    assert updated.quantity == 3
    assert storage.project_total(p.id) == 31.5
    assert storage.update_line_item(9999, "x", 1, 1.0) is None
    with pytest.raises(ValidationError):
        storage.update_line_item(item.id, "b", 0, 10.5)


def test_delete_line_item(storage):
    p = storage.create_project("Demo")
    item = storage.add_line_item(p.id, "a", 2, 50.0)
    storage.delete_line_item(item.id)
    assert storage.line_items_for_project(p.id) == []
    assert storage.project_total(p.id) == 0.0


def test_persistence_across_reopen(tmp_path):
    db = tmp_path / "data.db"
    s1 = Storage(db)
    p = s1.create_project("Demo")
    s1.add_line_item(p.id, "a", 2, 50.0)
    s1.close()

    s2 = Storage(db)
    try:
        projects = s2.list_projects()
        assert [x.name for x in projects] == ["Demo"]
        assert s2.project_total(projects[0].id) == 100.0
    finally:
        s2.close()
