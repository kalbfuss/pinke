"""Tests for folder storage, positions, moves, and copy operations."""
import pytest

from pinke.storage import Storage
from pinke.validation import ValidationError
from ui_helpers import seeded_db_copy


def test_folder_crud(storage):
    """Folders store name, description, and parent; update works."""
    root = storage.create_folder("Phase 1", "First phase")
    child = storage.create_folder("Sub", parent_id=root.id)
    assert (root.name, root.description, root.parent_id) == (
        "Phase 1",
        "First phase",
        None,
    )
    assert child.parent_id == root.id
    assert [f.name for f in storage.list_folders()] == ["Phase 1", "Sub"]
    updated = storage.update_folder(root.id, "Phase 1b", "Changed")
    assert (updated.name, updated.description) == ("Phase 1b", "Changed")
    assert storage.get_folder(root.id).description == "Changed"
    assert storage.get_folder(9999) is None
    assert storage.update_folder(9999, "X") is None


def test_folder_rejects_empty_name(storage):
    with pytest.raises(ValidationError):
        storage.create_folder("   ")
    assert storage.list_folders() == []


def test_folder_rejects_missing_parent(storage):
    with pytest.raises(ValidationError):
        storage.create_folder("X", parent_id=9999)


def test_project_folder_assignment(storage):
    """Projects are created in a folder and can be moved between folders."""
    folder = storage.create_folder("F")
    project = storage.create_project("P", folder_id=folder.id)
    assert project.folder_id == folder.id
    moved = storage.move_project(project.id, None)
    assert moved.folder_id is None
    assert storage.move_project(9999, None) is None
    with pytest.raises(ValidationError):
        storage.move_project(project.id, 9999)


def test_move_folder_rejects_cycles(storage):
    """A folder cannot move into itself or one of its own descendants."""
    root = storage.create_folder("A")
    child = storage.create_folder("B", parent_id=root.id)
    grandchild = storage.create_folder("C", parent_id=child.id)
    with pytest.raises(ValidationError):
        storage.move_folder(root.id, root.id)
    with pytest.raises(ValidationError):
        storage.move_folder(root.id, grandchild.id)
    moved = storage.move_folder(grandchild.id, None)
    assert moved.parent_id is None
    assert storage.move_folder(9999, None) is None


def test_copy_folder_copies_the_whole_subtree(storage):
    """Copying a folder deep-copies subfolders, projects, and line items."""
    root = storage.create_folder("A")
    child = storage.create_folder("B", parent_id=root.id)
    project = storage.create_project("P", folder_id=child.id)
    storage.add_line_item(project.id, "a", 1, 10.0, "011")
    target = storage.create_folder("Target")
    clone = storage.copy_folder(root.id, target.id)
    assert clone.id != root.id
    assert clone.parent_id == target.id
    cloned_child = [f for f in storage.list_folders() if f.parent_id == clone.id]
    assert [f.name for f in cloned_child] == ["B"]
    cloned_projects = [
        p for p in storage.list_projects() if p.folder_id == cloned_child[0].id
    ]
    assert [p.name for p in cloned_projects] == ["P"]
    assert len(storage.line_items_for_project(cloned_projects[0].id)) == 1
    assert storage.copy_folder(9999, None) is None


def test_delete_folder_moves_projects_to_the_parent(storage):
    """Deleting a folder removes subfolders; projects move to the parent."""
    root = storage.create_folder("A")
    child = storage.create_folder("B", parent_id=root.id)
    in_root = storage.create_project("P1", folder_id=root.id)
    in_child = storage.create_project("P2", folder_id=child.id)
    storage.delete_folder(root.id)
    assert storage.list_folders() == []
    assert storage.get_project(in_root.id).folder_id is None
    assert storage.get_project(in_child.id).folder_id is None
    storage.delete_folder(9999)  # no-op, no error


def test_delete_subfolder_moves_projects_to_the_surviving_parent(storage):
    """Projects of a deleted subfolder move to the surviving parent folder."""
    root = storage.create_folder("A")
    child = storage.create_folder("B", parent_id=root.id)
    project = storage.create_project("P", folder_id=child.id)
    storage.delete_folder(child.id)
    assert [f.name for f in storage.list_folders()] == ["A"]
    assert storage.get_project(project.id).folder_id == root.id


def test_template_folder_kinds_are_separate_hierarchies(storage):
    """Project and template folders share the table but stay separate trees."""
    pf = storage.create_folder("Proj folder")  # kind "project" by default
    tf = storage.create_folder("Tmpl folder", kind="template")
    assert pf.kind == "project" and tf.kind == "template"
    assert [f.name for f in storage.list_folders("project")] == ["Proj folder"]
    # the fixture database already has the "Examples" template folder
    assert [f.name for f in storage.list_folders("template")] == ["Examples", "Tmpl folder"]
    # a folder's parent must belong to the same kind
    with pytest.raises(ValidationError):
        storage.create_folder("X", parent_id=tf.id)  # project folder under a template folder
    with pytest.raises(ValidationError):
        storage.create_folder("Y", parent_id=pf.id, kind="template")
    with pytest.raises(ValidationError):
        storage.create_folder("Z", kind="bogus")
    # projects and templates cannot be placed in the other kind's folder
    with pytest.raises(ValidationError):
        storage.create_project("P", folder_id=tf.id)
    with pytest.raises(ValidationError):
        storage.create_template("T", folder_id=pf.id)


def test_template_description_and_update(storage):
    """Templates carry a description; update_template and rename keep it coherent."""
    t = storage.create_template("T", description="  Some description  ")
    assert t.description == "Some description"  # stripped
    assert t.folder_id is None
    updated = storage.update_template(t.id, "T2", "New desc")
    assert (updated.name, updated.description) == ("T2", "New desc")
    renamed = storage.rename_template(t.id, "T3")  # keeps the description
    assert (renamed.name, renamed.description) == ("T3", "New desc")
    assert storage.update_template(9999, "X") is None
    assert storage.rename_template(9999, "X") is None


def test_template_folder_assignment_and_move(storage):
    """Templates are created in a template folder and can be moved between them."""
    folder = storage.create_folder("F", kind="template")
    other = storage.create_folder("G", kind="template")
    t = storage.create_template("T", folder_id=folder.id)
    assert t.folder_id == folder.id
    assert [x.name for x in storage.list_templates() if x.folder_id == folder.id] == ["T"]
    moved = storage.move_template(t.id, other.id, index=0)
    assert moved.folder_id == other.id and moved.position == 0
    back = storage.move_template(t.id, None)
    assert back.folder_id is None
    assert storage.move_template(9999, None) is None
    with pytest.raises(ValidationError):
        storage.move_template(t.id, 9999)


def test_copy_template_deep_copies_entries_with_unique_name(storage):
    """A template copy includes all entries (parents remapped) and a unique name."""
    folder = storage.create_folder("F", kind="template")
    t = storage.create_template("T", description="d", folder_id=folder.id)
    parent = storage.add_entry(t.id, "A", "Alpha", entry_type="direct")
    storage.add_entry(
        t.id, "A.1", "Child", parent_id=parent.id, entry_type="reserves"
    )

    clone = storage.copy_template(t.id, None)
    assert clone.id != t.id and clone.folder_id is None
    assert clone.name == "T (copy)" and clone.description == "d"
    cloned = {e.code: e for e in storage.entries_for_template(clone.id)}
    assert set(cloned) == {"A", "A.1"}
    assert cloned["A.1"].parent_id == cloned["A"].id  # parents remapped to the copy
    assert cloned["A"].parent_id is None
    assert cloned["A"].entry_type == "direct"
    assert cloned["A.1"].entry_type == "reserves"

    second = storage.copy_template(t.id, folder.id)
    assert second.name == "T (copy 2)" and second.folder_id == folder.id
    assert storage.copy_template(9999, None) is None


def test_delete_folder_moves_templates_to_the_parent(storage):
    """Deleting a template folder keeps its templates (moved to the parent)."""
    root = storage.create_folder("A", kind="template")
    child = storage.create_folder("B", parent_id=root.id, kind="template")
    t = storage.create_template("T", folder_id=child.id)
    storage.delete_folder(child.id)
    assert sorted(f.name for f in storage.list_folders("template")) == ["A", "Examples"]
    assert storage.get_template(t.id).folder_id == root.id
    storage.delete_folder(root.id)  # top-level deletion moves templates to None
    assert [f.name for f in storage.list_folders("template")] == ["Examples"]
    assert storage.get_template(t.id).folder_id is None


def test_copy_template_folder_copies_templates_with_entries(storage):
    """Copying a template folder deep-copies subfolders and their templates."""
    root = storage.create_folder("A", kind="template")
    child = storage.create_folder("B", parent_id=root.id, kind="template")
    t = storage.create_template("T", folder_id=child.id)
    storage.add_entry(t.id, "A", "Alpha")
    target = storage.create_folder("Target", kind="template")

    clone = storage.copy_folder(root.id, target.id)
    cloned_child = [f for f in storage.list_folders("template") if f.parent_id == clone.id]
    assert [f.name for f in cloned_child] == ["B"]
    cloned_t = [x for x in storage.list_templates() if x.folder_id == cloned_child[0].id]
    assert len(cloned_t) == 1 and cloned_t[0].name == "T (copy)"
    assert [e.code for e in storage.entries_for_template(cloned_t[0].id)] == ["A"]
    # the original subtree is unchanged
    assert storage.get_template(t.id).folder_id == child.id


def test_builtin_template_has_description_and_examples_folder(storage):
    builtin = [t for t in storage.list_templates() if t.is_builtin][0]
    assert builtin.description  # the seed description is non-empty
    folder = storage.get_folder(builtin.folder_id)
    assert folder is not None and folder.name == "Examples" and folder.kind == "template"
    assert builtin.position is not None


def test_move_project_with_index_reorders_within_group(storage):
    """move_project with an index reorders the target group densely."""
    folder = storage.create_folder("F")
    first = storage.create_project("first", folder_id=folder.id)
    second = storage.create_project("second", folder_id=folder.id)
    third = storage.create_project("third", folder_id=folder.id)

    moved = storage.move_project(third.id, folder.id, 0)
    assert moved.position == 0
    order = sorted(
        (storage.get_project(p.id) for p in (first, second, third)),
        key=lambda p: p.position,
    )
    assert [p.name for p in order] == ["third", "first", "second"]


def test_move_project_into_folder_appends_and_renumbers_source(storage):
    """Moving a project into another folder appends it; both groups stay dense."""
    source = storage.create_folder("source")
    target = storage.create_folder("target")
    a = storage.create_project("a", folder_id=source.id)
    b = storage.create_project("b", folder_id=source.id)
    storage.create_project("t", folder_id=target.id)

    moved = storage.move_project(a.id, target.id)  # index None = append
    assert moved.folder_id == target.id
    assert moved.position == 1  # after "t"
    assert storage.get_project(b.id).position == 0  # source renumbered


def test_move_folder_with_index_reorders_and_reparents(storage):
    """move_folder with an index reorders a group and moves between groups."""
    a = storage.create_folder("a")
    b = storage.create_folder("b")
    c = storage.create_folder("c")

    storage.move_folder(c.id, None, 0)
    order = sorted(
        (storage.get_folder(f.id) for f in (a, b, c)), key=lambda f: f.position
    )
    assert [f.name for f in order] == ["c", "a", "b"]

    child = storage.create_folder("child", parent_id=a.id)
    storage.move_folder(b.id, a.id, 0)
    moved = storage.get_folder(b.id)
    assert moved.parent_id == a.id
    assert moved.position == 0
    assert storage.get_folder(child.id).position == 1
    rest = sorted(
        (storage.get_folder(f.id) for f in (a, c)), key=lambda f: f.position
    )
    assert [f.position for f in rest] == [0, 1]


def test_move_noop_leaves_data_unchanged(storage):
    """Moving an entry to the position it already has changes nothing."""
    folder = storage.create_folder("F")
    project = storage.create_project("p", folder_id=folder.id)
    before = storage.snapshot()

    storage.move_project(project.id, folder.id, 0)
    storage.move_folder(folder.id, None, 0)
    assert storage.snapshot() == before


