"""Tests for project, line-item, subproject, phase, allocation, and timestamp storage."""
from datetime import datetime, timedelta, timezone

import pytest

from pinke.storage import Storage
from pinke.validation import ValidationError
from ui_helpers import fresh_storage, seeded_db_copy


def _patch_clock(monkeypatch):
    """Replace the storage UTC clock with a deterministic advancing one."""
    state = {"now": datetime(2026, 1, 1, 10, 0, tzinfo=timezone.utc)}

    def fake_utcnow_iso():
        state["now"] += timedelta(seconds=1)
        return state["now"].isoformat()

    monkeypatch.setattr("pinke.storage._utcnow_iso", fake_utcnow_iso)
    return state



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
    storage.add_line_item(p.id, "work", 2, 50.0, "011")
    storage.delete_project(p.id)
    assert storage.list_projects() == []
    assert storage.line_items_for_project(p.id) == []


def test_project_additional_fields_crud(storage):
    """Sponsor, manager, location, and description are stored and updated."""
    p = storage.create_project(
        "Demo",
        sponsor="ACME",
        project_manager="J. Doe",
        location="Berlin",
        description="Neue Halle",
    )
    assert (p.sponsor, p.project_manager, p.location, p.description) == (
        "ACME",
        "J. Doe",
        "Berlin",
        "Neue Halle",
    )
    assert storage.get_project(p.id).sponsor == "ACME"
    updated = storage.update_project(
        p.id,
        "Demo II",
        p.cbs_template_id,
        sponsor="ACME2",
        location="Hamburg",
    )
    assert updated.name == "Demo II"
    assert updated.sponsor == "ACME2"
    assert updated.project_manager == ""
    assert updated.location == "Hamburg"
    assert storage.update_project(999, "X", None) is None


def test_update_project_rejects_empty_name(storage):
    """Updating with an empty name fails and leaves the project unchanged."""
    p = storage.create_project("Demo")
    with pytest.raises(ValidationError):
        storage.update_project(p.id, "  ", p.cbs_template_id)
    assert storage.get_project(p.id).name == "Demo"


def test_add_line_item_and_total(storage):
    p = storage.create_project("Demo")
    storage.add_line_item(p.id, "a", 2, 50.00, "011")
    storage.add_line_item(p.id, "b", 3, 10.50, "011")
    assert storage.project_total(p.id) == 131.50
    items = storage.line_items_for_project(p.id)
    assert [i.description for i in items] == ["a", "b"]


def test_add_line_item_validation(storage):
    p = storage.create_project("Demo")
    # the description (Description property) is optional now
    item = storage.add_line_item(p.id, "", 1, 1.0, "011")
    assert item.description == ""
    storage.delete_line_item(item.id)
    with pytest.raises(ValidationError):
        storage.add_line_item(p.id, "x", 0, 1.0, "011")
    with pytest.raises(ValidationError):
        storage.add_line_item(p.id, "x", -1, 1.0, "011")
    # a negative unit price is a credit (Gutschrift) and is allowed
    credit = storage.add_line_item(p.id, "x", 1, -1.0, "011")
    assert credit.unit_price == -1.0
    storage.delete_line_item(credit.id)
    with pytest.raises(ValidationError):
        storage.add_line_item(9999, "x", 1, 1.0, "011")
    assert storage.line_items_for_project(p.id) == []


def test_update_line_item(storage):
    p = storage.create_project("Demo")
    item = storage.add_line_item(p.id, "a", 2, 50.0, "011")
    updated = storage.update_line_item(item.id, "b", 3, 10.5, "011")
    assert updated.description == "b"
    assert updated.quantity == 3
    assert storage.project_total(p.id) == 31.5
    assert storage.update_line_item(9999, "x", 1, 1.0, "011") is None
    with pytest.raises(ValidationError):
        storage.update_line_item(item.id, "b", 0, 10.5, "011")


def test_line_item_notes_roundtrip(storage):
    """Line-item notes default to empty and survive add/update/reload."""
    p = storage.create_project("Demo")
    item = storage.add_line_item(p.id, "a", 1, 10.0, "011")
    assert item.notes == ""
    updated = storage.update_line_item(item.id, "a", 1, 10.0, "011", notes="  call supplier  ")
    assert updated.notes == "call supplier"  # stripped like the description
    reloaded = storage.line_items_for_project(p.id)[0]
    assert reloaded.notes == "call supplier"
    # adding with notes stores them directly
    item2 = storage.add_line_item(p.id, "b", 2, 5.0, "011", notes="note b")
    assert item2.notes == "note b"


def test_create_and_list_subprojects(storage):
    """Subprojects belong to a project and are listed in position order."""
    p = storage.create_project("Demo")
    other = storage.create_project("Other")
    a = storage.create_subproject(p.id, "Part A", "first part")
    b = storage.create_subproject(p.id, "  Part B  ")
    assert a.project_id == p.id
    assert a.name == "Part A" and a.description == "first part"
    assert b.name == "Part B" and b.description == ""  # name stripped, default desc
    # position is auto-assigned, appended at the end (dense, 0-based)
    assert (a.position, b.position) == (0, 1)
    subs = storage.list_subprojects(p.id)
    assert [s.id for s in subs] == [a.id, b.id]
    assert [s.name for s in subs] == ["Part A", "Part B"]
    assert storage.list_subprojects(other.id) == []


def test_reorder_subprojects(storage):
    """reorder_subprojects persists a new order with dense positions."""
    p = storage.create_project("Demo")
    a = storage.create_subproject(p.id, "A")
    b = storage.create_subproject(p.id, "B")
    c = storage.create_subproject(p.id, "C")
    storage.reorder_subprojects(p.id, [c.id, a.id, b.id])
    subs = storage.list_subprojects(p.id)
    assert [s.name for s in subs] == ["C", "A", "B"]
    assert [s.position for s in subs] == [0, 1, 2]
    with pytest.raises(ValidationError):
        storage.reorder_subprojects(p.id, [a.id, b.id])  # incomplete set
    with pytest.raises(ValidationError):
        storage.reorder_subprojects(p.id, [a.id, b.id, c.id, 9999])  # foreign id
    with pytest.raises(ValidationError):
        storage.reorder_subprojects(9999, [])  # unknown project
    # the failed reorders changed nothing
    assert [s.name for s in storage.list_subprojects(p.id)] == ["C", "A", "B"]


def test_update_subproject(storage):
    """update_subproject changes name/description, keeps id and position."""
    p = storage.create_project("Demo")
    a = storage.create_subproject(p.id, "Part A", "old")
    b = storage.create_subproject(p.id, "Part B")
    updated = storage.update_subproject(a.id, "  Part A renamed  ", "new text")
    assert updated is not None
    assert (updated.id, updated.project_id, updated.position) == (a.id, p.id, 0)
    assert updated.name == "Part A renamed" and updated.description == "new text"
    subs = storage.list_subprojects(p.id)
    assert [(s.name, s.description, s.position) for s in subs] == [
        ("Part A renamed", "new text", 0),
        ("Part B", "", 1),
    ]
    assert storage.update_subproject(9999, "x") is None  # unknown id
    with pytest.raises(ValidationError):
        storage.update_subproject(b.id, "   ")  # empty name
    # the failed update changed nothing
    assert storage.list_subprojects(p.id)[1].name == "Part B"


def test_delete_subproject_renumbers(storage):
    """Deleting a subproject removes it and renumbers the rest densely."""
    p = storage.create_project("Demo")
    a = storage.create_subproject(p.id, "A")
    b = storage.create_subproject(p.id, "B")
    c = storage.create_subproject(p.id, "C")
    assert storage.delete_subproject(b.id) is True
    subs = storage.list_subprojects(p.id)
    assert [(s.name, s.position) for s in subs] == [("A", 0), ("C", 1)]
    assert storage.delete_subproject(9999) is False  # unknown id


def test_create_subproject_validation(storage):
    p = storage.create_project("Demo")
    with pytest.raises(ValidationError):
        storage.create_subproject(p.id, "   ")  # empty name
    with pytest.raises(ValidationError):
        storage.create_subproject(9999, "x")  # unknown project
    assert storage.list_subprojects(p.id) == []


def test_delete_project_deletes_its_subprojects(storage):
    p = storage.create_project("Demo")
    storage.create_subproject(p.id, "Part A")
    assert len(storage.snapshot()["subprojects"]) == 1
    storage.delete_project(p.id)
    assert storage.snapshot()["subprojects"] == {}


def test_create_and_list_phases(storage):
    """Phases belong to a project and are listed in position order."""
    p = storage.create_project("Demo")
    other = storage.create_project("Other")
    a = storage.create_phase(p.id, "Phase A", "first phase")
    b = storage.create_phase(p.id, "  Phase B  ")
    assert a.project_id == p.id
    assert a.name == "Phase A" and a.description == "first phase"
    assert b.name == "Phase B" and b.description == ""  # name stripped, default desc
    assert (a.position, b.position) == (0, 1)  # dense 0-based, appended at the end
    subs = storage.list_phases(p.id)
    assert [ph.id for ph in subs] == [a.id, b.id]
    assert [ph.name for ph in subs] == ["Phase A", "Phase B"]
    assert storage.list_phases(other.id) == []


def test_update_phase(storage):
    """update_phase changes name/description, keeps id and position."""
    p = storage.create_project("Demo")
    a = storage.create_phase(p.id, "Phase A", "old")
    b = storage.create_phase(p.id, "Phase B")
    updated = storage.update_phase(a.id, "  Phase A renamed  ", "new text")
    assert updated is not None
    assert (updated.id, updated.project_id, updated.position) == (a.id, p.id, 0)
    assert updated.name == "Phase A renamed" and updated.description == "new text"
    phases = storage.list_phases(p.id)
    assert [(ph.name, ph.description, ph.position) for ph in phases] == [
        ("Phase A renamed", "new text", 0),
        ("Phase B", "", 1),
    ]
    assert storage.update_phase(9999, "x") is None  # unknown id
    with pytest.raises(ValidationError):
        storage.update_phase(b.id, "   ")  # empty name
    assert storage.list_phases(p.id)[1].name == "Phase B"  # failed update changed nothing


def test_reorder_phases(storage):
    """reorder_phases persists a new order with dense positions."""
    p = storage.create_project("Demo")
    a = storage.create_phase(p.id, "A")
    b = storage.create_phase(p.id, "B")
    c = storage.create_phase(p.id, "C")
    storage.reorder_phases(p.id, [c.id, a.id, b.id])
    phases = storage.list_phases(p.id)
    assert [ph.name for ph in phases] == ["C", "A", "B"]
    assert [ph.position for ph in phases] == [0, 1, 2]
    with pytest.raises(ValidationError):
        storage.reorder_phases(p.id, [a.id, b.id])  # incomplete set
    with pytest.raises(ValidationError):
        storage.reorder_phases(p.id, [a.id, b.id, c.id, 9999])  # foreign id
    with pytest.raises(ValidationError):
        storage.reorder_phases(9999, [])  # unknown project
    assert [ph.name for ph in storage.list_phases(p.id)] == ["C", "A", "B"]


def test_delete_phase_renumbers(storage):
    """Deleting a phase removes it and renumbers the rest densely."""
    p = storage.create_project("Demo")
    a = storage.create_phase(p.id, "A")
    b = storage.create_phase(p.id, "B")
    c = storage.create_phase(p.id, "C")
    assert storage.delete_phase(b.id) is True
    phases = storage.list_phases(p.id)
    assert [(ph.name, ph.position) for ph in phases] == [("A", 0), ("C", 1)]
    assert storage.delete_phase(9999) is False  # unknown id


def test_create_phase_validation(storage):
    p = storage.create_project("Demo")
    with pytest.raises(ValidationError):
        storage.create_phase(p.id, "   ")  # empty name
    with pytest.raises(ValidationError):
        storage.create_phase(9999, "x")  # unknown project
    assert storage.list_phases(p.id) == []


def test_delete_project_deletes_its_phases(storage):
    p = storage.create_project("Demo")
    storage.create_phase(p.id, "Phase A")
    assert len(storage.snapshot()["project_phases"]) == 1
    storage.delete_project(p.id)
    assert storage.snapshot()["project_phases"] == {}


def test_delete_line_item(storage):
    p = storage.create_project("Demo")
    item = storage.add_line_item(p.id, "a", 2, 50.0, "011")
    storage.delete_line_item(item.id)
    assert storage.line_items_for_project(p.id) == []
    assert storage.project_total(p.id) == 0.0


def test_copy_project_copies_line_items(storage):
    """Copying a project deep-copies its line items into the target folder."""
    source_folder = storage.create_folder("Source")
    target_folder = storage.create_folder("Target")
    project = storage.create_project("P", folder_id=source_folder.id)
    storage.add_line_item(project.id, "a", 2, 50.0, "011")
    clone = storage.copy_project(project.id, target_folder.id)
    assert clone.id != project.id
    assert clone.name == "P"
    assert clone.folder_id == target_folder.id
    items = storage.line_items_for_project(clone.id)
    assert [(i.description, i.quantity, i.unit_price) for i in items] == [("a", 2, 50.0)]
    # the original is unchanged
    assert storage.get_project(project.id).folder_id == source_folder.id
    assert storage.copy_project(9999, None) is None


def test_copied_projects_keep_their_currency(storage):
    """Copy and duplicate carry the project's primary currency over."""
    folder = storage.create_folder("F")
    project = storage.create_project("Demo", folder_id=folder.id, currency_code="USD")
    clone = storage.copy_project(project.id, None)
    assert clone.currency_code == "USD"
    folder_clone = storage.copy_folder(folder.id, None)
    copied = [p for p in storage.list_projects() if p.folder_id == folder_clone.id]
    assert [p.currency_code for p in copied] == ["USD"]


def test_copy_project_copies_item_currencies_and_rates(storage):
    """A duplicated project carries the line-item currencies and the rate table."""
    p = storage.create_project("Demo")
    item = storage.add_line_item(p.id, "a", 1, 100.0, "011", currency_code="EUR")
    storage.set_exchange_rate(p.id, "EUR", 1.10, 1.05)
    clone = storage.copy_project(p.id, None)
    assert clone is not None
    cloned_item = storage.line_items_for_project(clone.id)[0]
    assert cloned_item.currency_code == "EUR"
    assert cloned_item.total_default == pytest.approx(110.0)
    assert [
        (r.currency_code, r.buy_price, r.sell_price)
        for r in storage.exchange_rates_for_project(clone.id)
    ] == [("EUR", 1.10, 1.05)]


def test_set_allocations_replaces_rows_and_sums_quantity(storage):
    """set_allocations stores the rows, sets the item quantity to their sum,
    and recomputes the stored converted total."""
    p = storage.create_project("Demo")
    phase = storage.create_phase(p.id, "Planning")
    sub = storage.create_subproject(p.id, "Part A")
    item = storage.add_line_item(p.id, "a", 1, 10.0, "011")
    assert storage.allocations_for_item(item.id) == []

    storage.set_allocations(item.id, [(phase.id, sub.id, 2.0), (None, None, 3.0)])
    rows = storage.allocations_for_item(item.id)
    assert [(r.phase_id, r.subproject_id, r.quantity) for r in rows] == [
        (phase.id, sub.id, 2.0),
        (None, None, 3.0),
    ]
    reloaded = storage.line_items_for_project(p.id)[0]
    assert reloaded.quantity == 5.0  # the sum of the allocation quantities
    assert reloaded.total_default == 50.0
    # replacing drops the old rows
    storage.set_allocations(item.id, [(phase.id, None, 1.5)])
    rows = storage.allocations_for_item(item.id)
    assert [(r.phase_id, r.subproject_id, r.quantity) for r in rows] == [(phase.id, None, 1.5)]
    assert storage.line_items_for_project(p.id)[0].quantity == 1.5


def test_set_allocations_validates_ownership_quantities_and_uniqueness(storage):
    p = storage.create_project("Demo")
    other = storage.create_project("Other")
    phase = storage.create_phase(p.id, "Planning")
    foreign_phase = storage.create_phase(other.id, "Foreign")
    sub = storage.create_subproject(p.id, "Part A")
    foreign_sub = storage.create_subproject(other.id, "Foreign")
    item = storage.add_line_item(p.id, "a", 1, 10.0, "011")
    with pytest.raises(ValidationError, match="phase does not belong"):
        storage.set_allocations(item.id, [(foreign_phase.id, None, 1.0)])
    with pytest.raises(ValidationError, match="subproject does not belong"):
        storage.set_allocations(item.id, [(None, foreign_sub.id, 1.0)])
    with pytest.raises(ValidationError, match="greater than zero"):
        storage.set_allocations(item.id, [(None, None, 0.0)])
    with pytest.raises(ValidationError, match="only once"):
        storage.set_allocations(
            item.id, [(phase.id, sub.id, 1.0), (phase.id, sub.id, 2.0)]
        )
    with pytest.raises(ValidationError, match="line item does not exist"):
        storage.set_allocations(9999, [(None, None, 1.0)])
    # a failed call leaves the item unchanged
    assert storage.allocations_for_item(item.id) == []
    assert storage.line_items_for_project(p.id)[0].quantity == 1


def test_allocations_for_project_groups_by_item(storage):
    p = storage.create_project("Demo")
    phase = storage.create_phase(p.id, "Planning")
    item_a = storage.add_line_item(p.id, "a", 2, 10.0, "011")
    item_b = storage.add_line_item(p.id, "b", 3, 10.0, "011")
    storage.set_allocations(item_a.id, [(phase.id, None, 2.0)])
    # the same (phase, subproject) key on another item is fine: uniqueness is per item
    storage.set_allocations(item_b.id, [(phase.id, None, 1.0), (None, None, 2.0)])
    grouped = storage.allocations_for_project(p.id)
    assert set(grouped) == {item_a.id, item_b.id}
    assert [r.quantity for r in grouped[item_a.id]] == [2.0]
    assert [r.quantity for r in grouped[item_b.id]] == [1.0, 2.0]


def test_delete_line_item_removes_its_allocations(storage):
    p = storage.create_project("Demo")
    item = storage.add_line_item(p.id, "a", 1, 10.0, "011")
    storage.set_allocations(item.id, [(None, None, 1.0)])
    storage.delete_line_item(item.id)
    assert storage.allocations_for_item(item.id) == []
    assert storage.allocations_for_project(p.id) == {}


def test_copy_project_copies_unit_code(storage):
    """Copying a project carries its line items' unit codes over."""
    p = storage.create_project("Demo")
    storage.add_line_item(p.id, "work", 8, 120.0, "011", unit_code="h")
    clone = storage.copy_project(p.id, None)
    assert [i.unit_code for i in storage.line_items_for_project(clone.id)] == ["h"]


def test_line_item_use_unit_defaults_to_true(storage):
    p = storage.create_project("Demo")
    item = storage.add_line_item(p.id, "a", 2, 50.0, "011")
    assert item.use_unit is True


def test_direct_cost_item_total_is_the_amount_not_qty_times_price(storage):
    """With use_unit false the stored total is the quantity (the direct cost)."""
    p = storage.create_project("Demo")
    item = storage.add_line_item(p.id, "flat", 200.0, 0.0, "011", use_unit=False)
    assert item.use_unit is False
    assert item.total_default == 200.0
    assert storage.project_total(p.id) == 200.0


def test_direct_cost_allows_credits_but_unit_mode_rejects_them(storage):
    """With use_unit false negative amounts are credits; with true they are rejected."""
    p = storage.create_project("Demo")
    item = storage.add_line_item(p.id, "credit", -50.0, 0.0, "011", use_unit=False)
    assert storage.line_items_for_project(p.id)[0].total_default == -50.0
    storage.set_allocations(item.id, [(None, None, -50.0)])
    assert storage.line_items_for_project(p.id)[0].quantity == -50.0
    with pytest.raises(ValidationError):
        storage.add_line_item(p.id, "x", -1, 10.0, "011", use_unit=True)
    with pytest.raises(ValidationError):
        storage.set_allocations(
            storage.add_line_item(p.id, "y", 1, 10.0, "011", use_unit=True).id,
            [(None, None, -1.0)],
        )


def test_update_line_item_use_unit_none_keeps_and_value_toggles(storage):
    p = storage.create_project("Demo")
    item = storage.add_line_item(p.id, "a", 2, 50.0, "011", use_unit=False)
    updated = storage.update_line_item(item.id, "a", 2, 50.0, "011")
    assert updated.use_unit is False  # None keeps the flag
    updated = storage.update_line_item(item.id, "a", 2, 50.0, "011", use_unit=True)
    assert updated.use_unit is True
    assert updated.total_default == 100.0  # now quantity x unit_price applies


def test_copy_project_copies_use_unit(storage):
    p = storage.create_project("Demo")
    storage.add_line_item(p.id, "flat", 200.0, 0.0, "011", use_unit=False)
    clone = storage.copy_project(p.id, None)
    assert storage.line_items_for_project(clone.id)[0].use_unit is False


def test_project_timestamps_created_once_and_bumped_on_changes(storage, monkeypatch):
    """Created is set once; Last modified bumps on project and line-item changes."""
    _patch_clock(monkeypatch)
    p = storage.create_project("Demo")
    assert p.created_at == p.last_modified
    created = p.created_at

    storage.update_project(p.id, "Demo2", p.cbs_template_id)
    p2 = storage.get_project(p.id)
    assert p2.last_modified > created
    assert p2.created_at == created

    item = storage.add_line_item(p.id, "a", 1, 10.0, "011")
    storage.update_line_item(item.id, "b", 2, 20.0, "011")
    storage.set_allocations(item.id, [])
    storage.delete_line_item(item.id)
    p3 = storage.get_project(p.id)
    assert p3.last_modified > p2.last_modified
    assert p3.created_at == created

    folder = storage.create_folder("F")
    storage.move_project(p.id, folder.id)  # a real move into a folder
    p4 = storage.get_project(p.id)
    assert p4.last_modified > p3.last_modified
    assert p4.created_at == created


def test_template_timestamps_created_once_and_bumped_on_entry_changes(storage, monkeypatch):
    """Created is set once; Last modified bumps on template and CBS-entry changes."""
    _patch_clock(monkeypatch)
    t = storage.create_template("T")
    assert t.created_at == t.last_modified
    created = t.created_at

    entry = storage.add_entry(t.id, "A", "Alpha")
    t2 = storage.get_template(t.id)
    assert t2.last_modified > created
    assert t2.created_at == created

    storage.update_entry(entry.id, "A", "Beta")
    storage.copy_entry(entry.id)
    storage.delete_entry(entry.id)
    t3 = storage.get_template(t.id)
    assert t3.last_modified > t2.last_modified
    assert t3.created_at == created

    storage.update_template(t.id, "T2")
    storage.move_template(t.id, None)
    t4 = storage.get_template(t.id)
    assert t4.last_modified > t3.last_modified
    assert t4.created_at == created


def test_copies_get_fresh_timestamps(storage, monkeypatch):
    """A copied project/template is a new object with its own creation time."""
    _patch_clock(monkeypatch)
    p = storage.create_project("P")
    storage.add_line_item(p.id, "a", 1, 10.0, "011")
    clone = storage.copy_project(p.id, None)
    assert clone.created_at == clone.last_modified
    assert clone.created_at > p.last_modified

    t = storage.create_template("T")
    storage.add_entry(t.id, "A")
    tclone = storage.copy_template(t.id)
    assert tclone.created_at == tclone.last_modified
    assert tclone.created_at > t.last_modified


def test_update_project_template_change_guarded_by_line_items(storage):
    """Switching the CBS template is allowed only while the project has no line items."""
    builtin = [t for t in storage.list_templates() if t.is_builtin][0]
    other = storage.create_template("Other")

    # empty project: switching the template is allowed
    empty = storage.create_project("Empty", cbs_template_id=builtin.id)
    updated = storage.update_project(empty.id, "Empty", other.id)
    assert updated.cbs_template_id == other.id

    # project with a line item: switching is rejected, template unchanged
    p = storage.create_project("Demo", cbs_template_id=builtin.id)
    storage.add_line_item(p.id, "a", 1, 10.0, "011")
    with pytest.raises(ValidationError):
        storage.update_project(p.id, "Demo", other.id)
    assert storage.get_project(p.id).cbs_template_id == builtin.id

    # saving with the unchanged template still works with items present
    updated = storage.update_project(p.id, "Demo2", builtin.id)
    assert updated.name == "Demo2"
    assert updated.cbs_template_id == builtin.id


