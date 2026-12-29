"""Tests for storage snapshot and restore (undo) functionality."""
import pytest

from pinke.storage import Storage
from pinke.validation import ValidationError
from ui_helpers import seeded_db_copy


def test_subprojects_survive_snapshot_restore(storage):
    p = storage.create_project("Demo")
    storage.create_subproject(p.id, "Part A", "desc")
    snap = storage.snapshot()
    storage.delete_project(p.id)
    storage.restore(snap)
    subs = storage.list_subprojects(p.id)
    assert [(s.name, s.description) for s in subs] == [("Part A", "desc")]


def test_phases_survive_snapshot_restore(storage):
    p = storage.create_project("Demo")
    storage.create_phase(p.id, "Phase A", "desc")
    snap = storage.snapshot()
    storage.delete_project(p.id)
    storage.restore(snap)
    phases = storage.list_phases(p.id)
    assert [(ph.name, ph.description) for ph in phases] == [("Phase A", "desc")]


def test_snapshot_captures_all_data_tables(storage):
    """A snapshot holds every data table keyed by row id and column."""
    project = storage.create_project("Demo")
    state = storage.snapshot()
    assert set(state) == {
        "projects",
        "line_items",
        "line_item_allocations",
        "exchange_rates",
        "subprojects",
        "project_phases",
        "cbs_templates",
        "cbs_entries",
        "folders",
        "currencies",
        "units",
    }
    assert state["projects"][project.id]["name"] == "Demo"
    assert state["cbs_entries"]  # the built-in seed is included
    assert state["units"]  # the seeded units of measure are included


def test_restore_is_a_noop_for_an_unchanged_state(storage):
    """Restoring the current state changes nothing."""
    storage.create_project("Demo")
    before = storage.snapshot()
    storage.restore(before)
    assert storage.snapshot() == before


def test_restore_reverts_updates_with_stable_ids(storage):
    """Restore rewrites changed columns and keeps row ids."""
    project = storage.create_project("Demo")
    item = storage.add_line_item(project.id, "a", 2, 50.0, "011")
    target = storage.snapshot()
    storage.update_line_item(item.id, "b", 1, 10.0, "011")
    storage.restore(target)
    restored = storage.line_items_for_project(project.id)[0]
    assert restored.id == item.id
    assert (restored.description, restored.quantity, restored.unit_price) == (
        "a",
        2,
        50.0,
    )


def test_restore_resurrects_deleted_rows_with_dependents(storage):
    """Restore re-inserts deleted rows together with their dependents."""
    project = storage.create_project("Demo")
    storage.add_line_item(project.id, "a", 2, 50.0, "011")
    target = storage.snapshot()
    storage.delete_project(project.id)
    assert storage.list_projects() == []
    storage.restore(target)
    assert [p.name for p in storage.list_projects()] == ["Demo"]
    assert [i.description for i in storage.line_items_for_project(project.id)] == ["a"]


def test_restore_reverts_entry_reparenting(storage):
    """Restore brings back deleted entries and their children's parent links."""
    template = storage.create_template("Plan")
    parent = storage.add_entry(template.id, "1", "Parent")
    child = storage.add_entry(template.id, "1.1", "Child", parent_id=parent.id)
    target = storage.snapshot()
    storage.delete_entry(parent.id)
    assert storage.get_template(template.id).entries[0].parent_id is None
    storage.restore(target)
    entries = {e.id: e for e in storage.entries_for_template(template.id)}
    assert parent.id in entries
    assert entries[child.id].parent_id == parent.id


def test_snapshot_restore_reverts_entry_type(storage):
    template = storage.create_template("Plan")
    entry = storage.add_entry(template.id, "A", "Alpha", entry_type="direct")
    target = storage.snapshot()
    assert target["cbs_entries"][entry.id]["entry_type"] == "direct"

    storage.update_entry(
        entry.id,
        entry.code,
        entry.description,
        entry.parent_id,
        entry_type="reserves",
    )
    storage.restore(target)

    restored = storage.entries_for_template(template.id)[0]
    assert restored.entry_type == "direct"


def test_restore_rejects_invalid_entry_type_without_writes(storage):
    template = storage.create_template("Plan")
    entry = storage.add_entry(template.id, "A", "Alpha", entry_type="direct")
    state = storage.snapshot()
    state["cbs_entries"][entry.id]["entry_type"] = "invalid"
    before = storage.snapshot()

    with pytest.raises(ValueError, match=f"cbs_entries row {entry.id}"):
        storage.restore(state)

    assert storage.snapshot() == before


def test_snapshot_includes_folders(storage):
    folder = storage.create_folder("F")
    project = storage.create_project("P", folder_id=folder.id)
    state = storage.snapshot()
    assert state["folders"][folder.id]["name"] == "F"
    assert state["projects"][project.id]["folder_id"] == folder.id


def test_restore_roundtrip_with_folders(storage):
    """Restore reverts folder creation and project moves with stable ids."""
    folder = storage.create_folder("F")
    project = storage.create_project("P", folder_id=folder.id)
    target = storage.snapshot()
    storage.move_project(project.id, None)
    storage.create_folder("Extra")
    storage.restore(target)
    assert [f.name for f in storage.list_folders()] == ["F"]
    assert storage.get_project(project.id).folder_id == folder.id


def test_snapshot_restore_roundtrip_with_currencies(storage):
    """Snapshots include currencies; restoring undoes currency edits."""
    storage.create_project("Demo", currency_code="CHF")
    before = storage.snapshot()
    storage.create_currency("GBP", "£", "prefix")
    storage.update_currency("EUR", "EUR", "prefix")
    storage.restore(before)
    assert [c.code for c in storage.list_currencies()] == ["CHF", "EUR", "USD"]
    assert storage.get_currency("EUR").symbol == "€"
    assert storage.get_currency("EUR").symbol_position == "suffix"


def test_allocations_survive_snapshot_restore(storage):
    """Undo snapshots include the allocation rows and restore them."""
    p = storage.create_project("Demo")
    phase = storage.create_phase(p.id, "Planning")
    item = storage.add_line_item(p.id, "a", 1, 10.0, "011")
    storage.set_allocations(item.id, [(phase.id, None, 4.0)])
    before = storage.snapshot()
    storage.set_allocations(item.id, [(None, None, 2.0)])
    assert [r.quantity for r in storage.allocations_for_item(item.id)] == [2.0]
    storage.restore(before)
    rows = storage.allocations_for_item(item.id)
    assert [(r.phase_id, r.subproject_id, r.quantity) for r in rows] == [(phase.id, None, 4.0)]
    assert storage.line_items_for_project(p.id)[0].quantity == 4.0


def test_snapshot_restore_roundtrip_with_units(storage):
    """Snapshots include units and line-item unit codes; restoring undoes edits."""
    before = storage.snapshot()
    storage.create_unit("l", "Liters")
    storage.update_unit("h", "Stunden")
    p = storage.create_project("Demo")
    item = storage.add_line_item(p.id, "w", 1, 1.0, "011", unit_code="pc")
    storage.update_line_item(item.id, "w", 1, 1.0, "011", unit_code="h")
    storage.restore(before)
    assert [u.code for u in storage.list_units()] == ["h", "kg", "m", "m2", "m3", "pc"]
    assert storage.get_unit("h").label == "Work hours"
    assert storage.line_items_for_project(p.id) == []


def test_snapshot_restore_roundtrip_with_use_unit(storage):
    p = storage.create_project("Demo")
    item = storage.add_line_item(p.id, "a", 2, 50.0, "011", use_unit=False)
    before = storage.snapshot()
    storage.update_line_item(item.id, "a", 2, 50.0, "011", use_unit=True)
    assert storage.line_items_for_project(p.id)[0].use_unit is True
    storage.restore(before)
    assert storage.line_items_for_project(p.id)[0].use_unit is False


def test_snapshot_roundtrip_keeps_timestamps(storage):
    """Undo snapshots carry the timestamp columns like any other column."""
    p = storage.create_project("P")
    state = storage.snapshot()
    assert state["projects"][p.id]["created_at"] is not None
    assert state["projects"][p.id]["last_modified"] is not None
    storage.update_project(p.id, "P2", p.cbs_template_id)
    assert storage.get_project(p.id).last_modified > p.last_modified
    storage.restore(state)
    restored = storage.get_project(p.id)
    assert restored.created_at == p.created_at
    assert restored.last_modified == p.last_modified


