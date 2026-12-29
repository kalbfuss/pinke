"""Tests for CBS template and entry storage, hierarchy operations."""
from collections import Counter

import pytest

from pinke.cbs import BUILTIN_SIA_BKP_UUID
from pinke.i18n import GERMAN, set_language
from pinke.storage import CbsEntryRow, Storage
from pinke.validation import ValidationError
from ui_helpers import seeded_db_copy


def _spy_entry_row_gets(storage, monkeypatch):
    """Count ``session.get(CbsEntryRow, ...)`` calls; returns the list of id args."""
    gets = []
    original_get = storage._session.get

    def spy(entity, *args, **kwargs):
        if entity is CbsEntryRow:
            gets.append(args)
        return original_get(entity, *args, **kwargs)

    monkeypatch.setattr(storage._session, "get", spy)
    return gets


def test_builtin_template_seeded_on_fresh_db(storage):
    templates = storage.list_templates()
    assert len(templates) == 1
    assert templates[0].is_builtin
    assert templates[0].name == "SIA BKP"
    assert "2" in templates[0].codes()


@pytest.mark.slow
def test_builtin_template_seeded_with_full_bkp_hierarchy(storage):
    builtin = storage.list_templates()[0]
    entries = storage.entries_for_template(builtin.id)
    assert len(entries) == 917
    by_code = {e.code: e for e in entries}
    # the chain 2 -> 21 -> 211 -> 211.0 is linked by parent ids
    assert by_code["2"].parent_id is None
    assert by_code["21"].parent_id == by_code["2"].id
    assert by_code["211"].parent_id == by_code["21"].id
    assert by_code["211.0"].parent_id == by_code["211"].id
    assert by_code["2"].description == "Gebäude"
    # tree order: parents directly before their children, siblings by code
    codes = [e.code for e in entries]
    assert codes.index("21") < codes.index("211") < codes.index("211.0")
    roots = [e.code for e in entries if e.parent_id is None]
    assert roots == ["0", "1", "2", "3", "4", "5", "9"]
    # fresh seed got dense positions in tree order
    assert [e.position for e in entries] == list(range(917))
    assert Counter(e.entry_type for e in entries) == Counter(
        {"direct": 625, "indirect": 286, "reserves": 6}
    )
    assert by_code["05"].entry_type == "direct"
    assert by_code["12"].entry_type == "indirect"
    assert by_code["58"].entry_type == "reserves"
    assert by_code["99"].entry_type == "indirect"


def test_hierarchical_entry_crud(storage):
    t = storage.create_template("Tree")
    root = storage.add_entry(t.id, "A", "Root")
    child = storage.add_entry(t.id, "A1", "Child", parent_id=root.id)
    grandchild = storage.add_entry(t.id, "A1.1", "Grandchild", parent_id=child.id)
    assert child.parent_id == root.id
    # entries come back in tree order
    assert [e.code for e in storage.entries_for_template(t.id)] == ["A", "A1", "A1.1"]
    # update can move an entry (here: to top level) and rejects cycles
    moved = storage.update_entry(grandchild.id, "A1.1", "Grandchild", parent_id=None)
    assert moved.parent_id is None
    with pytest.raises(ValidationError):
        storage.update_entry(root.id, "A", "Root", parent_id=child.id)
    with pytest.raises(ValidationError):
        storage.update_entry(root.id, "A", "Root", parent_id=root.id)
    # parent must belong to the same template
    other = storage.create_template("Other")
    other_root = storage.add_entry(other.id, "B", "Other root")
    with pytest.raises(ValidationError):
        storage.add_entry(t.id, "A2", "Bad parent", parent_id=other_root.id)
    with pytest.raises(ValidationError):
        storage.add_entry(t.id, "A2", "Bad parent", parent_id=9999)


def test_delete_parent_promotes_children_to_top_level(storage):
    t = storage.create_template("Tree")
    root = storage.add_entry(t.id, "A", "Root")
    child = storage.add_entry(t.id, "A1", "Child", parent_id=root.id)
    grandchild = storage.add_entry(t.id, "A1.1", "Grandchild", parent_id=child.id)
    storage.delete_entry(root.id)
    entries = {e.code: e for e in storage.entries_for_template(t.id)}
    assert entries["A1"].parent_id is None
    assert entries["A1.1"].parent_id == entries["A1"].id
    assert [e.code for e in storage.entries_for_template(t.id)] == ["A1", "A1.1"]
    # line items keep their stored code as plain text
    p = storage.create_project("Demo", cbs_template_id=t.id)
    storage.add_line_item(p.id, "x", 1, 5.0, "A1.1")
    storage.delete_entry(child.id)
    assert storage.line_items_for_project(p.id)[0].cbs_code == "A1.1"
    entries = {e.code: e for e in storage.entries_for_template(t.id)}
    assert entries["A1.1"].parent_id is None
    assert grandchild.id is not None


def test_move_entry_up_down_and_edge_noops(storage):
    t = storage.create_template("T")
    a = storage.add_entry(t.id, "A")
    b = storage.add_entry(t.id, "B")
    c = storage.add_entry(t.id, "C")
    assert [e.code for e in storage.entries_for_template(t.id)] == ["A", "B", "C"]
    storage.move_entry(b.id, -1)
    assert [e.code for e in storage.entries_for_template(t.id)] == ["B", "A", "C"]
    storage.move_entry(b.id, 1)
    assert [e.code for e in storage.entries_for_template(t.id)] == ["A", "B", "C"]
    storage.move_entry(c.id, 1)  # last down: no-op
    storage.move_entry(a.id, -1)  # first up: no-op
    assert [e.code for e in storage.entries_for_template(t.id)] == ["A", "B", "C"]
    assert storage.move_entry(9999, 1) is None


def test_move_entry_only_within_sibling_group(storage):
    t = storage.create_template("T")
    root = storage.add_entry(t.id, "R")
    storage.add_entry(t.id, "A", parent_id=root.id)
    storage.add_entry(t.id, "B", parent_id=root.id)
    top = storage.add_entry(t.id, "T")
    storage.move_entry(top.id, -1)  # T swaps with R among the roots
    assert [e.code for e in storage.entries_for_template(t.id)] == ["T", "R", "A", "B"]
    b = [e for e in storage.entries_for_template(t.id) if e.code == "B"][0]
    storage.move_entry(b.id, -1)  # B up within the children of R only
    assert [e.code for e in storage.entries_for_template(t.id)] == ["T", "R", "B", "A"]


def test_indent_entry_becomes_last_child_of_previous_sibling(storage):
    t = storage.create_template("T")
    root = storage.add_entry(t.id, "R")
    storage.add_entry(t.id, "X", parent_id=root.id)
    storage.add_entry(t.id, "Y", parent_id=root.id)
    z = storage.add_entry(t.id, "Z")
    storage.indent_entry(z.id)  # Z becomes last child of R
    entries = {e.code: e for e in storage.entries_for_template(t.id)}
    assert entries["Z"].parent_id == entries["R"].id
    assert [e.code for e in storage.entries_for_template(t.id)] == ["R", "X", "Y", "Z"]
    first = storage.entries_for_template(t.id)[0]
    storage.indent_entry(first.id)  # first sibling: no-op
    assert storage.entries_for_template(t.id)[0].code == "R"
    assert storage.indent_entry(9999) is None


def test_outdent_entry_moves_up_after_former_parent(storage):
    t = storage.create_template("T")
    a = storage.add_entry(t.id, "A")
    b = storage.add_entry(t.id, "B", parent_id=a.id)
    c = storage.add_entry(t.id, "C")
    storage.outdent_entry(b.id)  # B to top level, directly after A
    entries = {e.code: e for e in storage.entries_for_template(t.id)}
    assert entries["B"].parent_id is None
    assert [e.code for e in storage.entries_for_template(t.id)] == ["A", "B", "C"]
    storage.outdent_entry(a.id)  # top level: no-op
    assert storage.entries_for_template(t.id)[0].parent_id is None
    assert storage.outdent_entry(9999) is None


def test_add_entry_appends_at_end_of_sibling_group(storage):
    t = storage.create_template("T")
    root = storage.add_entry(t.id, "R")
    storage.add_entry(t.id, "A", parent_id=root.id)
    storage.add_entry(t.id, "B", parent_id=root.id)
    storage.add_entry(t.id, "Z")  # top level: appended after R
    assert [e.code for e in storage.entries_for_template(t.id)] == ["R", "A", "B", "Z"]


def test_move_entry_to_reparents_subtree_and_rejects_cycles(storage):
    t = storage.create_template("T")
    a = storage.add_entry(t.id, "A")
    b = storage.add_entry(t.id, "B", parent_id=a.id)
    c = storage.add_entry(t.id, "C", parent_id=b.id)  # grandchild
    d = storage.add_entry(t.id, "D")

    # move the whole subtree A under D: appended at the end of D's children
    moved = storage.move_entry_to(a.id, d.id)
    assert moved is not None and moved.id == a.id
    entries = {e.code: e for e in storage.entries_for_template(t.id)}
    assert entries["A"].parent_id == d.id
    assert entries["B"].parent_id == a.id
    assert entries["C"].parent_id == b.id
    assert [e.code for e in storage.entries_for_template(t.id)] == ["D", "A", "B", "C"]

    # move back to the top level: appended at the end of the root group
    storage.move_entry_to(a.id, None)
    entries = {e.code: e for e in storage.entries_for_template(t.id)}
    assert entries["A"].parent_id is None
    assert [e.code for e in storage.entries_for_template(t.id)] == ["D", "A", "B", "C"]

    # moving under itself or one of its descendants is rejected
    with pytest.raises(ValidationError):
        storage.move_entry_to(a.id, a.id)
    with pytest.raises(ValidationError):
        storage.move_entry_to(a.id, c.id)
    # the parent must belong to the same template
    other = storage.create_template("Other")
    other_entry = storage.add_entry(other.id, "X")
    with pytest.raises(ValidationError):
        storage.move_entry_to(a.id, other_entry.id)
    assert storage.move_entry_to(9999, None) is None


def test_copy_entry_deep_copies_subtree_with_unique_codes(storage):
    t = storage.create_template("T")
    a = storage.add_entry(t.id, "A", "Alpha", entry_type="direct")
    storage.add_entry(t.id, "B", "Beta", parent_id=a.id, entry_type="indirect")
    storage.add_entry(t.id, "C", "Gamma", parent_id=a.id)
    d = storage.add_entry(t.id, "D")

    # deep copy of A under D: fresh unique codes, descriptions kept,
    # parent links remapped to the copies
    copy = storage.copy_entry(a.id, d.id)
    assert copy is not None and copy.code == "A (copy)"
    entries = {e.code: e for e in storage.entries_for_template(t.id)}
    assert entries["A (copy)"].parent_id == d.id
    assert entries["A (copy)"].description == "Alpha"
    assert entries["B (copy)"].parent_id == entries["A (copy)"].id
    assert entries["C (copy)"].parent_id == entries["A (copy)"].id
    assert entries["A (copy)"].entry_type == "direct"
    assert entries["B (copy)"].entry_type == "indirect"
    assert entries["C (copy)"].entry_type is None
    assert [e.code for e in storage.entries_for_template(t.id)] == [
        "A", "B", "C", "D", "A (copy)", "B (copy)", "C (copy)",
    ]

    # copying again derives the next unique codes; default parent is top level
    again = storage.copy_entry(a.id)
    assert again is not None and again.code == "A (copy 2)"
    entries = {e.code: e for e in storage.entries_for_template(t.id)}
    assert entries["A (copy 2)"].parent_id is None
    assert entries["B (copy 2)"].parent_id == again.id

    # unknown entry or parent from another template
    assert storage.copy_entry(9999) is None
    other = storage.create_template("Other")
    other_entry = storage.add_entry(other.id, "X")
    with pytest.raises(ValidationError):
        storage.copy_entry(a.id, other_entry.id)


def test_renumber_positions_updates_loaded_rows_without_reload(storage, monkeypatch):
    """_renumber_positions assigns positions on the already-loaded rows.

    A ``session.get`` per row triggers an autoflush per row — on large
    templates (the built-in BKP has hundreds of entries) that froze the UI
    for tens of seconds during duplicate/move operations.
    """
    t = storage.create_template("T")
    for i in range(10):
        storage.add_entry(t.id, f"E{i}")
    gets = _spy_entry_row_gets(storage, monkeypatch)
    storage._renumber_positions(t.id)
    assert gets == []  # rows updated directly, no per-row reload
    assert [e.position for e in storage.entries_for_template(t.id)] == list(range(10))


def test_copy_entry_loads_each_row_at_most_once(storage, monkeypatch):
    """copy_entry inserts the subtree and flushes once to assign the ids for
    the parent remapping — a flush per row plus per-row reloads froze the UI
    when duplicating a large subtree."""
    t = storage.create_template("T")
    root = storage.add_entry(t.id, "R")
    for i in range(5):
        storage.add_entry(t.id, f"R{i}", parent_id=root.id)
    gets = _spy_entry_row_gets(storage, monkeypatch)
    copy = storage.copy_entry(root.id)
    assert copy is not None and copy.code == "R (copy)"
    copied = [e for e in storage.entries_for_template(t.id) if "(copy" in e.code]
    assert len(copied) == 6  # the whole subtree was copied
    # only the source row and the returned copy are loaded — not one per row
    assert len(gets) <= 2


def test_create_project_defaults_to_builtin_template(storage):
    builtin = storage.list_templates()[0]
    p = storage.create_project("Demo")
    assert p.cbs_template_id == builtin.id
    assert storage.get_project(p.id).cbs_template_id == builtin.id


def test_template_crud(storage):
    t = storage.create_template("My CBS")
    assert t.id is not None and not t.is_builtin
    with pytest.raises(ValidationError):
        storage.create_template("My CBS")
    with pytest.raises(ValidationError):
        storage.create_template("   ")
    renamed = storage.rename_template(t.id, "Renamed")
    assert renamed.name == "Renamed"
    assert storage.get_template(t.id).name == "Renamed"
    storage.delete_template(t.id)
    assert storage.get_template(t.id) is None


def test_builtin_template_cannot_be_deleted(storage):
    builtin = storage.list_templates()[0]
    with pytest.raises(ValidationError):
        storage.delete_template(builtin.id)
    assert storage.get_template(builtin.id) is not None


def test_delete_template_rejects_templates_referenced_by_projects(storage):
    """A template that any project uses SHALL NOT be deleted; the project is unchanged."""
    t = storage.create_template("Other")
    p = storage.create_project("Demo", cbs_template_id=t.id)
    with pytest.raises(ValidationError):
        storage.delete_template(t.id)
    assert storage.get_template(t.id) is not None
    assert storage.get_project(p.id).cbs_template_id == t.id  # unchanged, not repointed

    # an unreferenced template deletes fine
    free = storage.create_template("Free")
    storage.delete_template(free.id)
    assert storage.get_template(free.id) is None


def test_entry_crud_and_unique_code_per_template(storage):
    builtin = storage.list_templates()[0]
    e = storage.add_entry(builtin.id, "X1", "Excavation")
    assert e.code == "X1" and e.description == "Excavation"
    with pytest.raises(ValidationError):
        storage.add_entry(builtin.id, "X1")
    with pytest.raises(ValidationError):
        storage.add_entry(9999, "x")
    updated = storage.update_entry(e.id, "X2", "Digging")
    assert updated.code == "X2" and updated.description == "Digging"
    storage.delete_entry(e.id)
    assert "X2" not in [x.code for x in storage.entries_for_template(builtin.id)]


def test_entry_type_crud_preserves_omitted_and_clears_explicit_none(storage):
    template = storage.create_template("Typed")
    root = storage.add_entry(template.id, "A", "Alpha", entry_type="direct")
    child = storage.add_entry(
        template.id, "B", "Beta", parent_id=root.id, entry_type="indirect"
    )
    unassigned = storage.add_entry(template.id, "C")

    assert root.entry_type == "direct"
    assert child.entry_type == "indirect"
    assert unassigned.entry_type is None

    updated = storage.update_entry(child.id, "B", "Beta", parent_id=root.id)
    assert updated.entry_type == "indirect"

    changed = storage.update_entry(
        child.id, "B", "Beta", parent_id=root.id, entry_type="reserves"
    )
    assert changed.entry_type == "reserves"

    cleared = storage.update_entry(
        child.id, "B", "Beta", parent_id=root.id, entry_type=None
    )
    assert cleared.entry_type is None


def test_entry_type_rejects_invalid_writes_without_changing_entries(storage):
    template = storage.create_template("Typed")
    entry = storage.add_entry(template.id, "A", "Alpha", entry_type="direct")

    with pytest.raises(ValidationError):
        storage.add_entry(template.id, "Bad", entry_type="invalid")
    with pytest.raises(ValidationError):
        storage.update_entry(
            entry.id, "Changed", "Changed", entry_type="invalid"
        )

    entries = storage.entries_for_template(template.id)
    assert [(item.code, item.description, item.entry_type) for item in entries] == [
        ("A", "Alpha", "direct")
    ]


def test_line_item_cbs_code_validation_and_shared_codes(storage):
    p = storage.create_project("Demo")
    item = storage.add_line_item(p.id, "a", 1, 10.0, "011")
    assert item.cbs_code == "011"
    assert storage.line_items_for_project(p.id)[0].cbs_code == "011"
    # only lowest-level entries are valid codes: "2" has children
    with pytest.raises(ValidationError):
        storage.add_line_item(p.id, "b", 1, 1.0, "2")
    with pytest.raises(ValidationError):
        storage.add_line_item(p.id, "b", 1, 1.0, "not-a-code")
    with pytest.raises(ValidationError):
        storage.add_line_item(p.id, "b", 1, 1.0)
    # several line items may share the same CBS code
    storage.add_line_item(p.id, "b", 1, 5.0, "011")
    assert len(storage.line_items_for_project(p.id)) == 2
    with pytest.raises(ValidationError):
        storage.update_line_item(item.id, "a", 1, 10.0, "not-a-code")
    with pytest.raises(ValidationError):
        storage.update_line_item(item.id, "a", 1, 10.0, "2")


def test_german_storage_messages(storage):
    """Storage error messages are translated to German."""
    set_language(GERMAN)
    try:
        storage.create_template("Plan")
        with pytest.raises(ValidationError, match="existiert bereits"):
            storage.create_template("Plan")
        builtin = [t for t in storage.list_templates() if t.is_builtin][0]
        with pytest.raises(ValidationError, match="kann nicht gelöscht werden"):
            storage.delete_template(builtin.id)
        with pytest.raises(ValidationError, match="Das Projekt existiert nicht"):
            storage.add_line_item(999, "a", 1, 1.0, "011")
    finally:
        set_language("en")


