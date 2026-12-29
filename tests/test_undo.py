"""Tests for the undo stack and the recording storage facade."""
import copy

import pytest

from pinke.cbs import BUILTIN_SIA_BKP_UUID
from pinke.portability import PortabilityError
from pinke.storage import CbsTemplateRow, Storage
from pinke.undo import DEFAULT_MAX_UNDO_STEPS, UndoableStorage, UndoStack
from pinke.validation import ValidationError


def make_state(marker):
    """A minimal stand-in snapshot; only identity matters for stack tests."""
    return {"projects": {1: {"name": marker}}}


class TestUndoStack:
    def test_default_limit(self):
        assert UndoStack().max_steps == DEFAULT_MAX_UNDO_STEPS

    def test_empty_stack_has_no_steps(self):
        stack = UndoStack()
        assert not stack.can_undo()
        assert not stack.can_redo()
        assert stack.undo(make_state("x")) is None
        assert stack.redo(make_state("x")) is None

    def test_push_enables_undo_and_clears_redo(self):
        stack = UndoStack()
        stack.push(make_state("before"))
        assert stack.can_undo()
        stack.undo(make_state("current"))
        assert stack.can_redo()
        stack.push(make_state("new before"))
        assert not stack.can_redo()

    def test_undo_and_redo_are_lifo(self):
        stack = UndoStack()
        stack.push(make_state("s0"))
        stack.push(make_state("s1"))
        assert stack.undo(make_state("cur")) == make_state("s1")
        assert stack.undo(make_state("cur2")) == make_state("s0")
        assert not stack.can_undo()
        assert stack.redo(make_state("cur3")) == make_state("cur2")
        assert stack.redo(make_state("cur4")) == make_state("cur")
        assert not stack.can_redo()

    def test_limit_trims_the_oldest_steps(self):
        stack = UndoStack(max_steps=2)
        for marker in ("s0", "s1", "s2", "s3"):
            stack.push(make_state(marker))
        assert stack.undo(make_state("cur")) == make_state("s3")
        assert stack.undo(make_state("cur")) == make_state("s2")
        assert not stack.can_undo()

    def test_set_max_steps_trims_immediately(self):
        stack = UndoStack(max_steps=5)
        for marker in ("s0", "s1", "s2"):
            stack.push(make_state(marker))
        stack.set_max_steps(1)
        assert stack.undo(make_state("cur")) == make_state("s2")
        assert not stack.can_undo()

    def test_zero_limit_disables_the_history(self):
        stack = UndoStack(max_steps=0)
        stack.push(make_state("s0"))
        assert not stack.can_undo()
        stack.set_max_steps(3)
        stack.push(make_state("s1"))
        assert stack.can_undo()
        stack.set_max_steps(0)
        assert not stack.can_undo()


@pytest.fixture
def facade(storage):
    """An UndoableStorage over the shared storage fixture, with its stack."""
    stack = UndoStack()
    return UndoableStorage(storage, stack), stack


class TestUndoableStorage:
    def test_reads_delegate_unchanged(self, facade, storage):
        wrapped, _stack = facade
        project = storage.create_project("Demo")
        assert [p.name for p in wrapped.list_projects()] == ["Demo"]
        assert wrapped.get_project(project.id).name == "Demo"
        assert wrapped.path == storage.path

    def test_state_changes_are_recorded(self, facade):
        wrapped, stack = facade
        wrapped.create_project("Demo")
        assert stack.can_undo()

    def test_noop_changes_are_not_recorded(self, facade):
        wrapped, stack = facade
        template = [t for t in wrapped.list_templates() if t.is_builtin][0]
        first_root = wrapped.entries_for_template(template.id)[0]
        wrapped.move_entry(first_root.id, -1)  # already first: no-op
        assert not stack.can_undo()

    def test_failed_validation_is_not_recorded(self, facade):
        wrapped, stack = facade
        with pytest.raises(ValidationError):
            wrapped.create_project("")
        assert not stack.can_undo()

    def test_on_record_callback_fires_only_on_changes(self, storage):
        calls = []
        wrapped = UndoableStorage(
            storage, UndoStack(), on_record=lambda: calls.append(1)
        )
        wrapped.create_project("Demo")
        assert calls == [1]
        with pytest.raises(ValidationError):
            wrapped.create_project("")
        assert calls == [1]

    def test_undo_restores_the_previous_state(self, facade):
        wrapped, stack = facade
        project = wrapped.create_project("Demo")
        wrapped.add_line_item(project.id, "a", 2, 50.0, "011")
        target = stack.undo(wrapped.snapshot())
        wrapped.restore(target)
        assert wrapped.line_items_for_project(project.id) == []
        assert [p.name for p in wrapped.list_projects()] == ["Demo"]

    def test_redo_reapplies_with_stable_ids(self, facade):
        wrapped, stack = facade
        project = wrapped.create_project("Demo")
        item = wrapped.add_line_item(project.id, "a", 2, 50.0, "011")
        wrapped.restore(stack.undo(wrapped.snapshot()))
        wrapped.restore(stack.undo(wrapped.snapshot()))
        assert wrapped.list_projects() == []
        wrapped.restore(stack.redo(wrapped.snapshot()))
        wrapped.restore(stack.redo(wrapped.snapshot()))
        assert [p.id for p in wrapped.list_projects()] == [project.id]
        assert [i.id for i in wrapped.line_items_for_project(project.id)] == [item.id]

    def test_entry_type_changes_are_undoable_and_redoable(self, facade):
        """Undo/redo restores assigned, changed, and cleared entry types."""
        wrapped, stack = facade
        template = wrapped.create_template("Plan")
        entry = wrapped.add_entry(template.id, "A", "Alpha", entry_type="direct")

        def current_type():
            """Return the persisted type of the test entry."""
            return wrapped.entries_for_template(template.id)[0].entry_type

        wrapped.update_entry(
            entry.id,
            entry.code,
            entry.description,
            entry.parent_id,
            entry_type="reserves",
        )
        assert current_type() == "reserves"
        wrapped.restore(stack.undo(wrapped.snapshot()))
        assert current_type() == "direct"
        wrapped.restore(stack.redo(wrapped.snapshot()))
        assert current_type() == "reserves"

        wrapped.update_entry(
            entry.id,
            entry.code,
            entry.description,
            entry.parent_id,
            entry_type=None,
        )
        assert current_type() is None
        wrapped.restore(stack.undo(wrapped.snapshot()))
        assert current_type() == "reserves"
        wrapped.restore(stack.redo(wrapped.snapshot()))
        assert current_type() is None

    def test_undo_of_template_deletion_restores_entries(self, facade):
        """Deleting an unreferenced template removes it; undo restores it fully."""
        wrapped, stack = facade
        template = wrapped.create_template("Plan")
        template_uuid = template.uuid
        wrapped.add_entry(template.id, "1", "Entry")
        wrapped.delete_template(template.id)
        assert wrapped.get_template(template.id) is None

        wrapped.restore(stack.undo(wrapped.snapshot()))
        restored = wrapped.get_template(template.id)
        assert restored is not None
        assert restored.uuid == template_uuid
        assert [e.code for e in restored.entries] == ["1"]

    def test_template_referenced_by_a_project_cannot_be_deleted(self, facade):
        """The delete is rejected (no undo step recorded); nothing changes."""
        wrapped, stack = facade
        template = wrapped.create_template("Plan")
        project = wrapped.create_project("Demo", cbs_template_id=template.id)
        steps_before = len(stack._past)
        with pytest.raises(ValidationError):
            wrapped.delete_template(template.id)
        assert wrapped.get_template(template.id) is not None
        assert wrapped.get_project(project.id).cbs_template_id == template.id
        assert len(stack._past) == steps_before  # the rejected delete recorded no step

    def test_restores_are_versioned(self, facade, storage):
        """Undo restores go through the ORM, so sqlalchemy-history sees them."""
        from sqlalchemy import func, select

        from pinke.storage import Base

        wrapped, stack = facade
        project = wrapped.create_project("Demo")
        version_table = Base.metadata.tables["projects_version"]

        def version_count():
            return storage._session.execute(
                select(func.count()).select_from(version_table)
            ).scalar_one()

        before = version_count()
        wrapped.delete_project(project.id)
        after_delete = version_count()
        assert after_delete > before
        wrapped.restore(stack.undo(wrapped.snapshot()))
        assert version_count() > after_delete


def test_folder_operations_are_recorded(facade):
    """Every folder mutation is recorded on the undo stack."""
    wrapped, stack = facade
    folder = wrapped.create_folder("F")
    project = wrapped.create_project("P", folder_id=folder.id)
    wrapped.move_project(project.id, None)
    wrapped.copy_project(project.id, folder.id)
    copy = wrapped.copy_folder(folder.id, None)
    wrapped.update_folder(folder.id, "F2")
    # appending the already-last folder to its own parent is a no-op
    wrapped.move_folder(copy.id, None)
    wrapped.delete_folder(folder.id)
    assert stack.can_undo()
    # seven recorded changes: create folder, create project, move, copy
    # project, copy folder, update, delete (the no-op move_folder above
    # is not recorded)
    depth = 0
    while stack.can_undo():
        stack.undo(wrapped.snapshot())
        depth += 1
    assert depth == 7


def test_currency_operations_are_recorded(facade, storage):
    """Currency mutations are recorded on the undo stack."""
    wrapped, stack = facade
    wrapped.create_currency("GBP", "£", "prefix")
    wrapped.update_currency("GBP", "£", "suffix")
    wrapped.delete_currency("GBP")
    assert stack.can_undo()
    depth = 0
    while stack.can_undo():
        storage.restore(stack.undo(wrapped.snapshot()))
        depth += 1
    assert depth == 3
    assert [c.code for c in storage.list_currencies()] == ["CHF", "EUR", "USD"]


def test_project_currency_change_is_recorded(facade, storage):
    """Changing a project's primary currency is undoable."""
    wrapped, stack = facade
    project = wrapped.create_project("Demo")
    wrapped.update_project(
        project.id, "Demo", project.cbs_template_id, currency_code="USD"
    )
    assert storage.get_project(project.id).currency_code == "USD"
    target = stack.undo(wrapped.snapshot())
    storage.restore(target)
    assert storage.get_project(project.id).currency_code == "CHF"


def test_subproject_operations_are_recorded_and_undoable(facade, storage):
    """Create, reorder, and delete of subprojects are undoable and redoable."""
    wrapped, stack = facade
    project = wrapped.create_project("Demo")
    a = wrapped.create_subproject(project.id, "Part A", "desc")
    b = wrapped.create_subproject(project.id, "Part B")
    assert [s.name for s in storage.list_subprojects(project.id)] == ["Part A", "Part B"]
    # reorder is recorded
    wrapped.reorder_subprojects(project.id, [b.id, a.id])
    assert [s.name for s in storage.list_subprojects(project.id)] == ["Part B", "Part A"]
    storage.restore(stack.undo(wrapped.snapshot()))
    assert [s.name for s in storage.list_subprojects(project.id)] == ["Part A", "Part B"]
    storage.restore(stack.redo(wrapped.snapshot()))
    assert [s.name for s in storage.list_subprojects(project.id)] == ["Part B", "Part A"]
    # update is recorded and undoable
    wrapped.update_subproject(a.id, "Part A edited", "new desc")
    assert [s.name for s in storage.list_subprojects(project.id)] == ["Part B", "Part A edited"]
    storage.restore(stack.undo(wrapped.snapshot()))
    assert [s.name for s in storage.list_subprojects(project.id)] == ["Part B", "Part A"]
    # delete is recorded and renumbers
    wrapped.delete_subproject(b.id)
    subs = storage.list_subprojects(project.id)
    assert [(s.name, s.position) for s in subs] == [("Part A", 0)]
    storage.restore(stack.undo(wrapped.snapshot()))
    subs = storage.list_subprojects(project.id)
    assert [(s.name, s.position) for s in subs] == [("Part B", 0), ("Part A", 1)]
    # undo once more restores the pre-reorder order (A, B)
    storage.restore(stack.undo(wrapped.snapshot()))
    subs = storage.list_subprojects(project.id)
    assert [(s.name, s.position) for s in subs] == [("Part A", 0), ("Part B", 1)]
    # and once more removes the second create (Part B)
    storage.restore(stack.undo(wrapped.snapshot()))
    subs = storage.list_subprojects(project.id)
    assert [(s.name, s.position) for s in subs] == [("Part A", 0)]


def test_phase_operations_are_recorded_and_undoable(facade, storage):
    """Create, update, reorder, and delete of phases are undoable and redoable."""
    wrapped, stack = facade
    project = wrapped.create_project("Demo")
    a = wrapped.create_phase(project.id, "Phase A", "desc")
    b = wrapped.create_phase(project.id, "Phase B")
    assert [ph.name for ph in storage.list_phases(project.id)] == ["Phase A", "Phase B"]
    # update is recorded
    wrapped.update_phase(a.id, "Phase A edited", "new desc")
    assert [ph.name for ph in storage.list_phases(project.id)] == ["Phase A edited", "Phase B"]
    storage.restore(stack.undo(wrapped.snapshot()))
    assert [ph.name for ph in storage.list_phases(project.id)] == ["Phase A", "Phase B"]
    storage.restore(stack.redo(wrapped.snapshot()))
    assert [ph.name for ph in storage.list_phases(project.id)] == ["Phase A edited", "Phase B"]
    # reorder is recorded
    wrapped.reorder_phases(project.id, [b.id, a.id])
    assert [ph.name for ph in storage.list_phases(project.id)] == ["Phase B", "Phase A edited"]
    storage.restore(stack.undo(wrapped.snapshot()))
    assert [ph.name for ph in storage.list_phases(project.id)] == ["Phase A edited", "Phase B"]
    # delete is recorded and renumbers
    wrapped.delete_phase(b.id)
    assert [(ph.name, ph.position) for ph in storage.list_phases(project.id)] == [
        ("Phase A edited", 0)
    ]


def test_set_exchange_rate_is_recorded_and_undoable(facade, storage):
    """Editing a rate is undoable and restores the converted totals."""
    wrapped, stack = facade
    project = wrapped.create_project("Demo")
    wrapped.add_line_item(project.id, "a", 1, 100.0, "011", currency_code="EUR")
    wrapped.set_exchange_rate(project.id, "EUR", 1.10, 1.05)
    assert storage.line_items_for_project(project.id)[0].total_default == pytest.approx(110.0)
    target = stack.undo(wrapped.snapshot())
    storage.restore(target)
    rate = storage.exchange_rates_for_project(project.id)[0]
    assert rate.buy_price == 1.0 and rate.sell_price == 1.0
    assert storage.line_items_for_project(project.id)[0].total_default == 100.0


def test_primary_currency_change_undo_restores_rates_and_totals(facade, storage):
    """Undoing a primary-currency change restores the rate table and totals."""
    wrapped, stack = facade
    project = wrapped.create_project("Demo")
    wrapped.add_line_item(project.id, "a", 1, 100.0, "011", currency_code="EUR")
    wrapped.set_exchange_rate(project.id, "EUR", 1.10, 1.05)
    wrapped.update_project(project.id, "Demo", project.cbs_template_id, currency_code="EUR")
    assert storage.get_project(project.id).currency_code == "EUR"
    target = stack.undo(wrapped.snapshot())
    storage.restore(target)
    assert storage.get_project(project.id).currency_code == "CHF"
    rate = storage.exchange_rates_for_project(project.id)[0]
    assert rate.currency_code == "EUR" and rate.buy_price == 1.10
    assert storage.line_items_for_project(project.id)[0].total_default == pytest.approx(110.0)


def test_unit_operations_are_recorded(facade, storage):
    """Unit-of-measure mutations are recorded on the undo stack."""
    wrapped, stack = facade
    wrapped.create_unit("l", "Liters")
    wrapped.update_unit("l", "Liter")
    wrapped.delete_unit("l")
    assert stack.can_undo()
    depth = 0
    while stack.can_undo():
        storage.restore(stack.undo(wrapped.snapshot()))
        depth += 1
    assert depth == 3
    assert [u.code for u in storage.list_units()] == ["h", "kg", "m", "m2", "m3", "pc"]


def test_line_item_unit_change_is_recorded(facade, storage):
    """Changing a line item's unit of measure is undoable."""
    wrapped, stack = facade
    project = wrapped.create_project("Demo")
    item = wrapped.add_line_item(project.id, "w", 1, 10.0, "011", unit_code="h")
    wrapped.update_line_item(item.id, "w", 1, 10.0, "011", unit_code="pc")
    assert storage.line_items_for_project(project.id)[0].unit_code == "pc"
    target = stack.undo(wrapped.snapshot())
    storage.restore(target)
    assert storage.line_items_for_project(project.id)[0].unit_code == "h"


def test_line_item_use_unit_toggle_is_recorded(facade, storage):
    """Toggling use_unit via update_line_item is undoable."""
    wrapped, stack = facade
    project = wrapped.create_project("Demo")
    item = wrapped.add_line_item(project.id, "a", 2, 50.0, "011", use_unit=True)
    wrapped.update_line_item(item.id, "a", 2, 50.0, "011", use_unit=False)
    assert storage.line_items_for_project(project.id)[0].use_unit is False
    target = stack.undo(wrapped.snapshot())
    storage.restore(target)
    assert storage.line_items_for_project(project.id)[0].use_unit is True


def test_uuid_undo_redo_of_edits_preserves_identities(facade):
    """Undo and redo change metadata without replacing project/template UUIDs."""
    wrapped, stack = facade
    project = wrapped.create_project("Project")
    template = wrapped.create_template("Template")
    project_uuid = project.uuid
    template_uuid = template.uuid
    wrapped.update_project(project.id, "Renamed project", project.cbs_template_id)
    wrapped.rename_template(template.id, "Renamed template")

    wrapped.restore(stack.undo(wrapped.snapshot()))
    assert wrapped.get_template(template.id).name == "Template"
    assert wrapped.get_template(template.id).uuid == template_uuid
    wrapped.restore(stack.redo(wrapped.snapshot()))
    assert wrapped.get_template(template.id).name == "Renamed template"
    assert wrapped.get_template(template.id).uuid == template_uuid

    wrapped.restore(stack.undo(wrapped.snapshot()))
    wrapped.restore(stack.undo(wrapped.snapshot()))
    assert wrapped.get_project(project.id).name == "Project"
    assert wrapped.get_project(project.id).uuid == project_uuid
    assert wrapped.get_template(template.id).uuid == template_uuid


def test_uuid_undo_redo_of_copy_reuses_recorded_identity(facade):
    """Undo removes a copy; redo reinserts it with its recorded fresh UUID."""
    wrapped, stack = facade
    source = wrapped.create_project("Source")
    clone = wrapped.copy_project(source.id, None)
    clone_uuid = clone.uuid
    assert clone_uuid != source.uuid

    wrapped.restore(stack.undo(wrapped.snapshot()))
    assert wrapped.get_project(clone.id) is None
    assert wrapped.get_project(source.id).uuid == source.uuid
    wrapped.restore(stack.redo(wrapped.snapshot()))
    assert wrapped.get_project(clone.id).uuid == clone_uuid
    assert wrapped.get_project(source.id).uuid == source.uuid


def test_uuid_builtin_snapshot_restore_reuses_fixed_identity(storage):
    """Reinserting the built-in template reuses its permanent UUID."""
    target = storage.snapshot()
    builtin = [t for t in storage.list_templates() if t.is_builtin][0]
    row = storage._session.get(CbsTemplateRow, builtin.id)
    storage._session.delete(row)
    storage._session.commit()
    assert storage.get_template(builtin.id) is None

    storage.restore(target)

    restored = storage.get_template(builtin.id)
    assert restored.uuid == BUILTIN_SIA_BKP_UUID
    assert len([t for t in storage.list_templates() if t.is_builtin]) == 1


def test_uuid_restore_rejects_invalid_builtin_identities_before_writes(storage):
    """Conflicting, duplicate, or missing built-in UUIDs leave data untouched."""
    target = storage.snapshot()
    before = storage.snapshot()
    builtin = [t for t in storage.list_templates() if t.is_builtin][0]
    other_uuid = "123e4567-e89b-42d3-a456-426614174000"

    conflicting = copy.deepcopy(target)
    conflicting["cbs_templates"][builtin.id]["uuid"] = other_uuid
    with pytest.raises(ValueError, match="UUID conflict"):
        storage.restore(conflicting)
    assert storage.snapshot() == before

    duplicate = copy.deepcopy(target)
    second_id = max(duplicate["cbs_templates"]) + 1
    second = dict(duplicate["cbs_templates"][builtin.id])
    second.update(id=second_id, name="Second built-in", uuid=other_uuid)
    duplicate["cbs_templates"][second_id] = second
    with pytest.raises(ValueError, match="multiple built-in"):
        storage.restore(duplicate)
    assert storage.snapshot() == before

    missing = copy.deepcopy(target)
    missing["cbs_templates"][builtin.id]["uuid"] = None
    with pytest.raises(ValueError, match="has no UUID"):
        storage.restore(missing)
    assert storage.snapshot() == before


def _project_import_package(tmp_path):
    """Build a project package with template and supporting definitions."""
    source = Storage(tmp_path / "undo-source.db")
    try:
        template = source.create_template("Imported template")
        parent = source.add_entry(template.id, "P", "Parent")
        child = source.add_entry(template.id, "C", "Child", parent_id=parent.id)
        source.create_currency("GBP", "£", "prefix")
        source.create_unit("day", "Work days")
        project = source.create_project(
            "Imported project", cbs_template_id=template.id
        )
        source.add_line_item(
            project.id,
            "Imported item",
            1,
            10,
            child.code,
            currency_code="GBP",
            unit_code="day",
        )
        return source.build_project_export(project.id, include_template=True)
    finally:
        source.close()


def test_import_project_is_one_undo_redo_step(facade, storage, tmp_path):
    """One aggregate import records exactly one complete undo and redo step."""
    wrapped, stack = facade
    package = _project_import_package(tmp_path)
    project_uuid = package.project.uuid
    template_uuid = package.template.uuid

    wrapped.apply_portability_import(package, expected_kind="project")

    assert stack.can_undo()
    assert not stack.can_redo()
    assert wrapped.get_project_by_uuid(project_uuid) is not None
    wrapped.restore(stack.undo(wrapped.snapshot()))
    assert wrapped.get_project_by_uuid(project_uuid) is None
    assert wrapped.get_template_by_uuid(template_uuid) is None
    assert wrapped.get_currency("GBP") is None
    assert wrapped.get_unit("day") is None
    assert not stack.can_undo()
    assert stack.can_redo()

    wrapped.restore(stack.redo(wrapped.snapshot()))
    assert wrapped.get_project_by_uuid(project_uuid).uuid == project_uuid
    assert wrapped.get_template_by_uuid(template_uuid).uuid == template_uuid
    assert wrapped.get_currency("GBP") is not None
    assert wrapped.get_unit("day") is not None
    assert stack.can_undo()
    assert not stack.can_redo()


def test_failed_import_is_not_recorded(facade, storage, tmp_path):
    """An import conflict leaves both the database and undo stack unchanged."""
    wrapped, stack = facade
    package = _project_import_package(tmp_path)
    storage.create_template("Imported template")
    before = storage.snapshot()

    with pytest.raises(PortabilityError):
        wrapped.apply_portability_import(package, expected_kind="project")

    assert storage.snapshot() == before
    assert not stack.can_undo()
    assert not stack.can_redo()


def test_noop_builtin_import_is_not_recorded(facade, storage):
    """An identical built-in import is a successful no-op without an undo step."""
    wrapped, stack = facade
    builtin = storage.get_template_by_uuid(BUILTIN_SIA_BKP_UUID)
    package = storage.build_template_export(builtin.id)
    before = storage.snapshot()

    inspection = wrapped.apply_portability_import(package, expected_kind="template")

    assert inspection.action == "noop"
    assert storage.snapshot() == before
    assert not stack.can_undo()
