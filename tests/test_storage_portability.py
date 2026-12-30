"""Tests for selective ORM export and transactional portability imports."""
import copy
from decimal import Decimal

import pytest

from pinke.cbs import BUILTIN_SIA_BKP_UUID, leaf_entry_codes
from pinke.models import PREFIX, SUFFIX
from pinke.portability import PortabilityError, package_documents
from pinke.storage import Storage
from ui_helpers import seeded_storage


def _project_aggregate(storage):
    """Create a complete project and unrelated rows in an isolated database."""
    template = storage.create_template("Export template")
    parent = storage.add_entry(template.id, "A", "Parent", entry_type="direct")
    child = storage.add_entry(
        template.id, "A.1", "Child", parent_id=parent.id, entry_type="indirect"
    )
    folder = storage.create_folder("Target folder")
    storage.create_currency("GBP", "£", PREFIX)
    storage.create_currency("XXX", "X", PREFIX)
    storage.create_unit("day", "Work days")
    storage.create_unit("unused", "Unused unit")
    project = storage.create_project(
        "Export project",
        cbs_template_id=template.id,
        sponsor="Sponsor",
        project_manager="Manager",
        location="Bern",
        description="Description",
        folder_id=folder.id,
        currency_code="CHF",
    )
    subproject = storage.create_subproject(project.id, "Subproject", "Sub description")
    phase = storage.create_phase(project.id, "Phase", "Phase description")
    item = storage.add_line_item(
        project.id,
        "Line item",
        2.5,
        100.25,
        child.code,
        currency_code="GBP",
        notes="Notes",
        unit_code="day",
    )
    storage.set_allocations(item.id, [(phase.id, subproject.id, 2.5)])
    storage.set_exchange_rate(project.id, "GBP", 0.95, 0.94)
    unrelated = storage.create_project("Unrelated project")
    builtin = storage.get_template(unrelated.cbs_template_id)
    unrelated_code = sorted(leaf_entry_codes(builtin.entries))[0]
    storage.add_line_item(unrelated.id, "Unrelated item", 1, 10, unrelated_code)
    storage.create_folder("Independent folder")
    return project, template, parent, child, subproject, phase, item


def test_export_uuid_lookups_use_persistent_identities(storage):
    """UUID lookups find the same logical rows and reject unknown identities."""
    project, template, *_rest = _project_aggregate(storage)

    assert storage.get_project_by_uuid(project.uuid).id == project.id
    assert storage.get_template_by_uuid(template.uuid).id == template.id
    assert storage.get_project_by_uuid("123e4567-e89b-42d3-a456-426614174000") is None
    assert storage.get_template_by_uuid("123e4567-e89b-42d3-a456-426614174000") is None


def test_export_project_aggregate_contains_only_owned_data(storage):
    """Project export contains its complete owned graph and no unrelated rows."""
    project, template, parent, child, subproject, phase, item = _project_aggregate(storage)

    package = storage.build_project_export(project.id, include_template=True)

    assert package.manifest.kind == "project"
    assert package.manifest.project_uuid == project.uuid
    assert package.manifest.template_uuid == template.uuid
    assert package.manifest.template_included is True
    exported = package.project
    assert exported.uuid == project.uuid
    assert exported.name == "Export project"
    assert exported.sponsor == "Sponsor"
    assert exported.project_manager == "Manager"
    assert exported.location == "Bern"
    assert exported.description == "Description"
    assert exported.template_uuid == template.uuid
    assert len(exported.line_items) == 1
    exported_item = exported.line_items[0]
    assert exported_item.key == item.id
    assert exported_item.notes == "Notes"
    assert exported_item.quantity == Decimal("2.5")
    assert exported_item.unit_price == Decimal("100.25")
    assert exported_item.unit_code == "day"
    assert exported_item.currency_code == "GBP"
    assert exported_item.allocations[0].phase_key == phase.id
    assert exported_item.allocations[0].subproject_key == subproject.id
    assert exported.subprojects[0].key == subproject.id
    assert exported.subprojects[0].position == subproject.position
    assert exported.phases[0].key == phase.id
    assert exported.phases[0].position == phase.position
    assert exported.exchange_rates[0].currency_code == "GBP"
    assert exported.exchange_rates[0].buy_price == Decimal("0.95")
    assert package.template.uuid == template.uuid
    assert {entry.key for entry in package.template.entries} == {parent.id, child.id}
    exported_child = next(entry for entry in package.template.entries if entry.key == child.id)
    assert exported_child.parent_key == parent.id
    assert exported_child.entry_type == "indirect"
    payload = b"".join(package_documents(package).values())
    assert b"Unrelated project" not in payload
    assert b"Unrelated item" not in payload
    assert b"Independent folder" not in payload
    assert b"Target folder" not in payload


def test_export_project_can_exclude_assigned_template(storage):
    """Excluding a template retains only its UUID reference in project data."""
    project, template, *_rest = _project_aggregate(storage)

    package = storage.build_project_export(project.id, include_template=False)

    assert package.template is None
    assert package.manifest.template_included is False
    assert package.project.template_uuid == template.uuid
    assert "cbs-template.json" not in package_documents(package)


def test_export_template_contains_complete_hierarchy_only(storage):
    """Template export includes every entry but no project or supporting rows."""
    _project, template, parent, child, *_rest = _project_aggregate(storage)

    package = storage.build_template_export(template.id)

    assert package.manifest.kind == "template"
    assert package.manifest.template_uuid == template.uuid
    assert package.manifest.template_included is True
    assert package.project is None
    assert package.currencies == []
    assert package.units == []
    assert len(package.template.entries) == 2
    exported_child = next(entry for entry in package.template.entries if entry.key == child.id)
    assert exported_child.parent_key == parent.id
    assert exported_child.entry_type == "indirect"
    assert exported_child.position == child.position
    assert list(package_documents(package)) == ["manifest.json", "cbs-template.json"]


def test_export_includes_exact_required_supporting_definitions(storage):
    """Only referenced currency and unit definitions enter a project package."""
    project, _template, *_rest = _project_aggregate(storage)

    package = storage.build_project_export(project.id, include_template=False)

    assert package.manifest.currency_codes == ["CHF", "GBP"]
    assert package.manifest.unit_codes == ["day"]
    assert [currency.code for currency in package.currencies] == ["CHF", "GBP"]
    assert package.currencies[1].symbol == "£"
    assert package.currencies[1].symbol_position == PREFIX
    assert [unit.code for unit in package.units] == ["day"]
    assert package.units[0].label == "Work days"
    assert "XXX" not in package.manifest.currency_codes
    assert "unused" not in package.manifest.unit_codes


def test_export_missing_roots_are_rejected(storage):
    """Unknown project and template roots produce stable portability errors."""
    with pytest.raises(PortabilityError) as project_error:
        storage.build_project_export(999999, include_template=True)
    with pytest.raises(PortabilityError) as template_error:
        storage.build_template_export(999999)

    assert project_error.value.message_key == "project_not_found"
    assert template_error.value.message_key == "template_not_found"


def test_import_inspection_detects_existing_aggregate_without_writes(storage):
    """Existing UUIDs produce update actions and leave the snapshot untouched."""
    project, _template, *_rest = _project_aggregate(storage)
    package = storage.build_project_export(project.id, include_template=True)
    before = storage.snapshot()

    inspection = storage.inspect_portability_import(package, expected_kind="project")

    assert inspection.kind == "project"
    assert inspection.action == "update"
    assert inspection.object_uuid == project.uuid
    assert inspection.requires_confirmation is True
    assert inspection.template_inspection.action == "update"
    assert inspection.template_inspection.requires_confirmation is True
    assert "Export project" in inspection.summary
    assert "Export template" in inspection.summary
    assert storage.snapshot() == before


def test_import_inspection_detects_new_aggregate_in_fresh_target(storage, tmp_path):
    """Unknown UUIDs produce create actions with no update confirmation."""
    project, _template, *_rest = _project_aggregate(storage)
    package = storage.build_project_export(project.id, include_template=True)
    target = seeded_storage(tmp_path, "target.db")
    try:
        before = target.snapshot()

        inspection = target.inspect_portability_import(package, expected_kind="project")

        assert inspection.action == "create"
        assert inspection.requires_confirmation is False
        assert inspection.template_inspection.action == "create"
        assert inspection.template_inspection.requires_confirmation is False
        assert target.snapshot() == before
    finally:
        target.close()


def test_import_inspection_rejects_template_name_conflict(storage, tmp_path):
    """A different local UUID may not be overwritten through a template name."""
    _project, template, *_rest = _project_aggregate(storage)
    package = storage.build_template_export(template.id)
    target = seeded_storage(tmp_path, "target.db")
    try:
        target.create_template("Export template")
        before = target.snapshot()

        with pytest.raises(PortabilityError) as caught:
            target.inspect_portability_import(package, expected_kind="template")

        assert caught.value.message_key == "template_name_conflict"
        assert target.snapshot() == before
    finally:
        target.close()


def test_import_inspection_rejects_unavailable_assigned_template(storage, tmp_path):
    """A project without its included template reports the missing UUID read-only."""
    project, template, *_rest = _project_aggregate(storage)
    package = storage.build_project_export(project.id, include_template=False)
    target = seeded_storage(tmp_path, "target.db")
    try:
        before = target.snapshot()

        with pytest.raises(PortabilityError) as caught:
            target.inspect_portability_import(package, expected_kind="project")

        assert caught.value.message_key == "template_unavailable"
        assert caught.value.fields["uuid"] == template.uuid
        assert target.snapshot() == before
    finally:
        target.close()


@pytest.mark.parametrize("kind", ["currency", "unit"])
def test_import_inspection_rejects_supporting_definition_conflicts(
    storage, tmp_path, kind
):
    """Different local definitions conflict while identical definitions are accepted."""
    project, _template, *_rest = _project_aggregate(storage)
    package = storage.build_project_export(project.id, include_template=True)
    target = seeded_storage(tmp_path, "target.db")
    try:
        if kind == "currency":
            target.create_currency("GBP", "different", SUFFIX)
            target.create_unit("day", "Work days")
        else:
            target.create_currency("GBP", "£", PREFIX)
            target.create_unit("day", "Different")
        before = target.snapshot()

        with pytest.raises(PortabilityError) as caught:
            target.inspect_portability_import(package, expected_kind="project")

        assert caught.value.message_key == "supporting_definition_conflict"
        assert caught.value.fields["kind"] == kind
        assert caught.value.fields["code"] == ("GBP" if kind == "currency" else "day")
        assert target.snapshot() == before
    finally:
        target.close()


def test_import_inspection_rejects_wrong_package_kind_without_writes(storage):
    """Menu-specific kind checks fail before inspection can change any data."""
    project, _template, *_rest = _project_aggregate(storage)
    package = storage.build_project_export(project.id, include_template=True)
    before = storage.snapshot()

    with pytest.raises(PortabilityError) as caught:
        storage.inspect_portability_import(package, expected_kind="template")

    assert caught.value.message_key == "wrong_package_kind"
    assert storage.snapshot() == before


def _template_import_package(storage):
    """Create a small source template with a parent and child entry."""
    template = storage.create_template("Portable template")
    parent = storage.add_entry(template.id, "P", "Parent", entry_type="direct")
    child = storage.add_entry(
        template.id, "C", "Child", parent_id=parent.id, entry_type="reserves"
    )
    return storage.build_template_export(template.id), parent, child


def test_import_template_create_preserves_uuid_and_remaps_parent_ids(storage, tmp_path):
    """A new target template keeps its recorded UUID and remaps local references."""
    package, source_parent, source_child = _template_import_package(storage)
    target = seeded_storage(tmp_path, "target.db")
    try:
        padding = target.create_template("Padding")
        target.add_entry(padding.id, "X1", "Padding 1")
        target.add_entry(padding.id, "X2", "Padding 2")

        inspection = target.apply_portability_import(package, expected_kind="template")

        assert inspection.action == "create"
        imported = target.get_template_by_uuid(package.template.uuid)
        assert imported is not None
        assert imported.uuid == package.template.uuid
        assert imported.name == "Portable template"
        parent = next(entry for entry in imported.entries if entry.code == "P")
        child = next(entry for entry in imported.entries if entry.code == "C")
        assert parent.id != source_parent.id
        assert child.id != source_child.id
        assert child.parent_id == parent.id
        assert child.position == source_child.position
        assert parent.entry_type == "direct"
        assert child.entry_type == "reserves"
    finally:
        target.close()


def test_import_template_update_replaces_entries_and_preserves_identity(storage, tmp_path):
    """Reimport replaces local template data without replacing row ID or UUID."""
    package, _source_parent, _source_child = _template_import_package(storage)
    target = seeded_storage(tmp_path, "target.db")
    try:
        target.apply_portability_import(package, expected_kind="template")
        local = target.get_template_by_uuid(package.template.uuid)
        target.rename_template(local.id, "Local rename")
        target.add_entry(local.id, "EXTRA", "Extra")
        local_id = local.id
        local_uuid = local.uuid

        inspection = target.apply_portability_import(package, expected_kind="template")

        assert inspection.action == "update"
        updated = target.get_template_by_uuid(local_uuid)
        assert updated.id == local_id
        assert updated.uuid == local_uuid
        assert updated.name == "Portable template"
        assert {entry.code for entry in updated.entries} == {"P", "C"}
        parent = next(entry for entry in updated.entries if entry.code == "P")
        child = next(entry for entry in updated.entries if entry.code == "C")
        assert child.parent_id == parent.id
        assert parent.entry_type == "direct"
        assert child.entry_type == "reserves"
    finally:
        target.close()


def test_import_template_round_trip_preserves_every_type_and_unassigned(
    storage, tmp_path
):
    """All stable keys and null survive export, import, and a second export."""
    template = storage.create_template("All types")
    expected = {
        "A": "direct",
        "B": "indirect",
        "C": "reserves",
        "D": None,
    }
    for code, entry_type in expected.items():
        storage.add_entry(template.id, code, entry_type=entry_type)
    package = storage.build_template_export(template.id)
    target = seeded_storage(tmp_path, "target.db")
    try:
        target.apply_portability_import(package, expected_kind="template")

        imported = target.get_template_by_uuid(package.template.uuid)
        assert {entry.code: entry.entry_type for entry in imported.entries} == expected
        reexported = target.build_template_export(imported.id)
        assert {
            entry.code: entry.entry_type for entry in reexported.template.entries
        } == expected
    finally:
        target.close()


def test_import_template_rejects_invalid_type_without_writes(storage, tmp_path):
    """Even a directly supplied neutral package cannot bypass type validation."""
    package, _parent, _child = _template_import_package(storage)
    package = copy.deepcopy(package)
    package.template.entries[0].entry_type = "invalid"
    target = seeded_storage(tmp_path, "target.db")
    try:
        before = target.snapshot()

        with pytest.raises(PortabilityError) as caught:
            target.apply_portability_import(package, expected_kind="template")

        assert caught.value.message_key == "invalid_schema"
        assert caught.value.fields["field"] == "cbsEntry.type"
        assert target.snapshot() == before
    finally:
        target.close()


def test_import_template_apply_rolls_back_every_write_on_failure(
    storage, tmp_path, monkeypatch
):
    """An injected commit failure leaves the complete target snapshot unchanged."""
    package, _source_parent, _source_child = _template_import_package(storage)
    target = seeded_storage(tmp_path, "target.db")
    try:
        before = target.snapshot()

        def fail_commit():
            """Simulate a database failure after ORM writes were flushed."""
            raise RuntimeError("injected commit failure")

        monkeypatch.setattr(target._session, "commit", fail_commit)

        with pytest.raises(RuntimeError, match="injected commit failure"):
            target.apply_portability_import(package, expected_kind="template")

        assert target.snapshot() == before
        assert target.get_template_by_uuid(package.template.uuid) is None
    finally:
        target.close()


def test_import_template_apply_rechecks_name_conflict_atomically(storage, tmp_path):
    """Apply repeats conflict inspection and writes nothing when it fails."""
    package, _source_parent, _source_child = _template_import_package(storage)
    target = seeded_storage(tmp_path, "target.db")
    try:
        target.create_template("Portable template")
        before = target.snapshot()

        with pytest.raises(PortabilityError) as caught:
            target.apply_portability_import(package, expected_kind="template")

        assert caught.value.message_key == "template_name_conflict"
        assert target.snapshot() == before
    finally:
        target.close()


def test_import_project_create_applies_complete_aggregate_in_target_folder(
    storage, tmp_path
):
    """A new project import recreates its full graph and only required definitions."""
    project, template, _parent, _child, subproject, phase, item = _project_aggregate(
        storage
    )
    package = storage.build_project_export(project.id, include_template=True)
    target = seeded_storage(tmp_path, "target.db")
    try:
        folder = target.create_folder("Import target")
        padding = target.create_project("Padding", folder_id=folder.id)
        builtin = target.get_template(padding.cbs_template_id)
        padding_code = sorted(leaf_entry_codes(builtin.entries))[0]
        target.add_line_item(padding.id, "Padding item", 1, 1, padding_code)
        target.create_subproject(padding.id, "Padding subproject")
        target.create_phase(padding.id, "Padding phase")

        inspection = target.apply_portability_import(
            package, expected_kind="project", target_folder_id=folder.id
        )

        assert inspection.action == "create"
        imported = target.get_project_by_uuid(project.uuid)
        assert imported is not None
        assert imported.id != project.id
        assert imported.uuid == project.uuid
        assert imported.name == "Export project"
        assert imported.sponsor == "Sponsor"
        assert imported.project_manager == "Manager"
        assert imported.location == "Bern"
        assert imported.description == "Description"
        assert imported.folder_id == folder.id
        assert imported.position == 1
        local_template = target.get_template_by_uuid(template.uuid)
        assert imported.cbs_template_id == local_template.id
        assert {
            entry.code: entry.entry_type for entry in local_template.entries
        } == {"A": "direct", "A.1": "indirect"}
        assert target.get_currency("GBP").symbol == "£"
        assert target.get_unit("day").label == "Work days"
        assert target.get_currency("XXX") is None
        assert target.get_unit("unused") is None
        items = target.line_items_for_project(imported.id)
        assert len(items) == 1
        local_item = items[0]
        assert local_item.id != item.id
        assert local_item.quantity == 2.5
        assert local_item.unit_price == 100.25
        assert local_item.unit_code == "day"
        assert local_item.currency_code == "GBP"
        allocations = target.allocations_for_item(local_item.id)
        local_subproject = target.list_subprojects(imported.id)[0]
        local_phase = target.list_phases(imported.id)[0]
        assert local_subproject.id != subproject.id
        assert local_phase.id != phase.id
        assert allocations[0].line_item_id == local_item.id
        assert allocations[0].subproject_id == local_subproject.id
        assert allocations[0].phase_id == local_phase.id
        rates = target.exchange_rates_for_project(imported.id)
        assert len(rates) == 1
        assert rates[0].currency_code == "GBP"
        assert rates[0].buy_price == 0.95
        assert rates[0].sell_price == 0.94
    finally:
        target.close()


def test_import_project_with_separately_imported_template(storage, tmp_path):
    """An excluded template resolves against an existing local UUID on import."""
    project, template, *_rest = _project_aggregate(storage)
    project_package = storage.build_project_export(project.id, include_template=False)
    template_package = storage.build_template_export(template.id)
    target = seeded_storage(tmp_path, "target.db")
    try:
        target.apply_portability_import(template_package, expected_kind="template")
        local_template = target.get_template_by_uuid(template.uuid)

        inspection = target.apply_portability_import(
            project_package, expected_kind="project"
        )

        assert inspection.template_inspection is None
        imported = target.get_project_by_uuid(project.uuid)
        assert imported.cbs_template_id == local_template.id
    finally:
        target.close()


def test_import_project_update_preserves_identity_folder_and_position(storage, tmp_path):
    """Reimport replaces owned data but keeps project identity and tree context."""
    project, _template, *_rest = _project_aggregate(storage)
    package = storage.build_project_export(project.id, include_template=True)
    target = seeded_storage(tmp_path, "target.db")
    try:
        target.apply_portability_import(package, expected_kind="project")
        local = target.get_project_by_uuid(project.uuid)
        folder = target.create_folder("Local folder")
        moved = target.move_project(local.id, folder.id, index=0)
        target.update_project(
            local.id,
            "Local rename",
            local.cbs_template_id,
            sponsor="Local sponsor",
        )
        target.create_subproject(local.id, "Extra subproject")
        local_id = local.id
        local_uuid = local.uuid

        inspection = target.apply_portability_import(package, expected_kind="project")

        assert inspection.action == "update"
        updated = target.get_project_by_uuid(local_uuid)
        assert updated.id == local_id
        assert updated.uuid == local_uuid
        assert updated.name == "Export project"
        assert updated.sponsor == "Sponsor"
        assert updated.folder_id == moved.folder_id
        assert updated.position == moved.position
        assert [subproject.name for subproject in target.list_subprojects(local_id)] == [
            "Subproject"
        ]
        assert len(target.line_items_for_project(local_id)) == 1
    finally:
        target.close()


def test_import_project_rolls_back_template_supporting_rows_and_project(
    storage, tmp_path, monkeypatch
):
    """A late project failure rolls back every earlier dependency write as well."""
    project, template, *_rest = _project_aggregate(storage)
    package = storage.build_project_export(project.id, include_template=True)
    target = seeded_storage(tmp_path, "target.db")
    try:
        before = target.snapshot()

        def fail_commit():
            """Simulate a failure at the single final transaction commit."""
            raise RuntimeError("injected project commit failure")

        monkeypatch.setattr(target._session, "commit", fail_commit)

        with pytest.raises(RuntimeError, match="injected project commit failure"):
            target.apply_portability_import(package, expected_kind="project")

        assert target.snapshot() == before
        assert target.get_project_by_uuid(project.uuid) is None
        assert target.get_template_by_uuid(template.uuid) is None
        assert target.get_currency("GBP") is None
        assert target.get_unit("day") is None
    finally:
        target.close()


def test_import_project_rejects_missing_target_folder_without_writes(storage, tmp_path):
    """A new project's target folder is validated before any apply writes."""
    project, _template, *_rest = _project_aggregate(storage)
    package = storage.build_project_export(project.id, include_template=True)
    target = seeded_storage(tmp_path, "target.db")
    try:
        before = target.snapshot()

        with pytest.raises(PortabilityError) as caught:
            target.apply_portability_import(
                package, expected_kind="project", target_folder_id=999999
            )

        assert caught.value.message_key == "folder_not_found"
        assert target.snapshot() == before
    finally:
        target.close()


def _builtin_export(storage):
    """Export the complete application-provided built-in template."""
    template = storage.get_template_by_uuid(BUILTIN_SIA_BKP_UUID)
    return storage.build_template_export(template.id), template


def _builtin_state(storage):
    """Return the local built-in row's titles and parent codes for comparison."""
    template = storage.get_template_by_uuid(BUILTIN_SIA_BKP_UUID)
    by_id = {entry.id: entry for entry in template.entries}
    return {
        entry.code: (
            entry.description,
            by_id[entry.parent_id].code if entry.parent_id is not None else None,
        )
        for entry in template.entries
    }


def test_import_builtin_identical_content_is_atomic_noop(storage, tmp_path):
    """Identical built-in content preserves every row and creates no duplicate."""
    package, _template = _builtin_export(storage)
    target = seeded_storage(tmp_path, "target.db")
    try:
        before = target.snapshot()
        seed_before = _builtin_state(target)

        inspection = target.apply_portability_import(package, expected_kind="template")

        assert inspection.action == "noop"
        assert inspection.requires_confirmation is False
        assert target.snapshot() == before
        assert _builtin_state(target) == seed_before
        assert len([row for row in target.list_templates() if row.is_builtin]) == 1
    finally:
        target.close()


def test_import_builtin_older_archive_without_types_is_atomic_noop(storage, tmp_path):
    """Missing portable types leave the locally mapped protected seed unchanged."""
    package, _template = _builtin_export(storage)
    package = copy.deepcopy(package)
    for entry in package.template.entries:
        entry.entry_type = None
    target = seeded_storage(tmp_path, "target.db")
    try:
        before = target.snapshot()

        inspection = target.apply_portability_import(package, expected_kind="template")

        assert inspection.action == "noop"
        assert target.snapshot() == before
    finally:
        target.close()


def test_import_builtin_adds_only_unambiguous_user_entries(storage, tmp_path):
    """Valid user additions are inserted once while every seed row stays unchanged."""
    _package, builtin = _builtin_export(storage)
    parent = storage.add_entry(
        builtin.id, "X100", "Custom parent", entry_type="direct"
    )
    child = storage.add_entry(
        builtin.id,
        "X100.1",
        "Custom child",
        parent_id=parent.id,
        entry_type="reserves",
    )
    package = storage.build_template_export(builtin.id)
    target = seeded_storage(tmp_path, "target.db")
    try:
        target_builtin = target.get_template_by_uuid(BUILTIN_SIA_BKP_UUID)
        target.add_entry(target_builtin.id, "PAD", "Independent local entry")
        seed_before = _builtin_state(target)

        inspection = target.apply_portability_import(package, expected_kind="template")

        assert inspection.action == "add_entries"
        assert inspection.requires_confirmation is True
        state_after = _builtin_state(target)
        assert {code: state_after[code] for code in seed_before} == seed_before
        imported = target.get_template_by_uuid(BUILTIN_SIA_BKP_UUID)
        local_parent = next(entry for entry in imported.entries if entry.code == "X100")
        local_child = next(entry for entry in imported.entries if entry.code == "X100.1")
        assert local_child.parent_id == local_parent.id
        assert local_parent.entry_type == "direct"
        assert local_child.entry_type == "reserves"
        assert any(entry.code == "PAD" for entry in imported.entries)
        assert local_parent.id != parent.id
        assert local_child.id != child.id
        assert len([row for row in target.list_templates() if row.is_builtin]) == 1

        before_second = target.snapshot()
        second = target.apply_portability_import(package, expected_kind="template")
        assert second.action == "noop"
        assert target.snapshot() == before_second
    finally:
        target.close()


@pytest.mark.parametrize("mutation", ["title", "parent", "type", "flag"])
def test_import_builtin_rejects_seed_and_identity_conflicts(
    storage, tmp_path, mutation
):
    """Changed or misidentified built-in content leaves target data intact."""
    package, _template = _builtin_export(storage)
    package = copy.deepcopy(package)
    seeded = next(
        entry for entry in package.template.entries if entry.parent_key is not None
    )
    seed_code = seeded.code
    if mutation == "title":
        entry = next(entry for entry in package.template.entries if entry.code == seed_code)
        entry.description = "Changed seed title"
    elif mutation == "parent":
        entry = next(entry for entry in package.template.entries if entry.code == seed_code)
        entry.parent_key = None
    elif mutation == "type":
        entry = next(entry for entry in package.template.entries if entry.code == seed_code)
        entry.entry_type = "direct" if entry.entry_type != "direct" else "indirect"
    elif mutation == "flag":
        package.template.is_builtin = False
    target = seeded_storage(tmp_path, "target.db")
    try:
        before = target.snapshot()

        with pytest.raises(PortabilityError) as caught:
            target.apply_portability_import(package, expected_kind="template")

        assert caught.value.message_key == "builtin_conflict"
        assert target.snapshot() == before
    finally:
        target.close()


def test_import_builtin_archive_missing_entry_keeps_local_row(storage, tmp_path):
    """An older archive lacking a local built-in entry succeeds; local wins."""
    package, _template = _builtin_export(storage)
    package = copy.deepcopy(package)
    parent_keys = {entry.parent_key for entry in package.template.entries}
    seeded = next(
        entry
        for entry in package.template.entries
        if entry.parent_key is not None and entry.key not in parent_keys
    )
    package.template.entries = [
        entry for entry in package.template.entries if entry.code != seeded.code
    ]
    target = seeded_storage(tmp_path, "target.db")
    try:
        inspection = target.apply_portability_import(package, expected_kind="template")
        assert inspection.action == "noop"
        builtin = target.get_template_by_uuid(BUILTIN_SIA_BKP_UUID)
        codes = {entry.code for entry in target.entries_for_template(builtin.id)}
        assert seeded.code in codes  # the local-only entry was kept
    finally:
        target.close()


def test_import_builtin_rejects_ambiguous_user_entry_conflict(storage, tmp_path):
    """A different local user entry with the same code aborts the whole import."""
    _package, builtin = _builtin_export(storage)
    storage.add_entry(builtin.id, "X100", "Source description")
    package = storage.build_template_export(builtin.id)
    target = seeded_storage(tmp_path, "target.db")
    try:
        local_builtin = target.get_template_by_uuid(BUILTIN_SIA_BKP_UUID)
        target.add_entry(local_builtin.id, "X100", "Local description")
        before = target.snapshot()

        with pytest.raises(PortabilityError) as caught:
            target.apply_portability_import(package, expected_kind="template")

        assert caught.value.message_key == "builtin_conflict"
        assert caught.value.fields["code"] == "X100"
        assert target.snapshot() == before
    finally:
        target.close()


def test_import_builtin_rejects_user_entry_type_conflict(storage, tmp_path):
    """The same user entry code with a different type aborts without writes."""
    _package, builtin = _builtin_export(storage)
    storage.add_entry(
        builtin.id, "X100", "Same description", entry_type="direct"
    )
    package = storage.build_template_export(builtin.id)
    target = seeded_storage(tmp_path, "target.db")
    try:
        local_builtin = target.get_template_by_uuid(BUILTIN_SIA_BKP_UUID)
        target.add_entry(
            local_builtin.id,
            "X100",
            "Same description",
            entry_type="indirect",
        )
        before = target.snapshot()

        with pytest.raises(PortabilityError) as caught:
            target.apply_portability_import(package, expected_kind="template")

        assert caught.value.message_key == "builtin_conflict"
        assert caught.value.fields["code"] == "X100"
        assert target.snapshot() == before
    finally:
        target.close()


def test_import_project_with_builtin_template_never_duplicates_seed(storage, tmp_path):
    """A project package reuses the local built-in UUID and its protected seed."""
    project = storage.create_project("Built-in project")
    package = storage.build_project_export(project.id, include_template=True)
    target = seeded_storage(tmp_path, "target.db")
    try:
        seed_before = _builtin_state(target)

        inspection = target.apply_portability_import(package, expected_kind="project")

        assert inspection.template_inspection.action == "noop"
        imported = target.get_project_by_uuid(project.uuid)
        builtin = target.get_template_by_uuid(BUILTIN_SIA_BKP_UUID)
        assert imported.cbs_template_id == builtin.id
        assert _builtin_state(target) == seed_before
        assert len([row for row in target.list_templates() if row.is_builtin]) == 1
    finally:
        target.close()


# -- first-start examples import -------------------------------------------


@pytest.mark.slow
def test_install_examples_imports_into_examples_folders(tmp_path):
    """An empty database gets both Examples folders: SIA BKP plus 3 projects."""
    from pinke.storage_portability import (
        EXAMPLES_FOLDER_NAME,
        default_examples_dir,
        install_examples,
    )

    target = Storage(tmp_path / "empty.db")
    try:
        assert target.list_templates() == []
        imported = install_examples(target, default_examples_dir())
        assert imported[0] == "SIA BKP"  # templates first …
        assert imported[1:] == [  # … then the project examples, sorted by file
            "Bürogebäude",
            "Produktionsgebäude",
            "Produktionszelle in bestehendem Gebäude",
        ]
        template_folders = target.list_folders("template")
        assert [f.name for f in template_folders] == [EXAMPLES_FOLDER_NAME]
        project_folders = target.list_folders("project")
        assert [f.name for f in project_folders] == [EXAMPLES_FOLDER_NAME]
        builtin = [t for t in target.list_templates() if t.is_builtin][0]
        assert builtin.name == "SIA BKP"
        assert builtin.uuid == BUILTIN_SIA_BKP_UUID
        assert builtin.folder_id == template_folders[0].id
        assert builtin.description  # the built-in seed description
        entries = target.entries_for_template(builtin.id)
        assert len(entries) == 917
        by_code = {e.code: e for e in entries}
        assert by_code["21"].parent_id == by_code["2"].id
        assert by_code["58"].entry_type == "reserves"
        parent_ids = {e.parent_id for e in entries if e.parent_id is not None}
        # every example project sits in the project "Examples" folder and
        # references the built-in template; each has line items with BKP codes
        # that resolve to lowest-level entries, so no example row carries the
        # legacy warning
        projects = target.list_projects()
        assert len(projects) == 3
        for project in projects:
            assert project.folder_id == project_folders[0].id
            assert project.cbs_template_id == builtin.id
            items = target.line_items_for_project(project.id)
            assert items and all(i.cbs_code for i in items)
            for item in items:
                assert by_code[item.cbs_code].id not in parent_ids
            assert target.project_total(project.id) > 0
        # the office building example demonstrates phases, subprojects, and
        # allocations; every allocation names both a phase and a subproject,
        # and its planning phase carries only indirect costs
        office = [p for p in projects if p.name == "Bürogebäude"][0]
        phases = target.list_phases(office.id)
        assert [p.name for p in phases] == ["Planung", "Ausführung"]
        assert [s.name for s in target.list_subprojects(office.id)] == [
            "Grundausbau",
            "Büros",
            "Kantine",
            "Auditorium",
        ]
        phase_names = {p.id: p.name for p in phases}
        office_items = target.line_items_for_project(office.id)
        office_allocs = target.allocations_for_project(office.id)
        for item in office_items:
            rows = office_allocs.get(item.id, [])
            assert rows
            assert sum(r.quantity for r in rows) == pytest.approx(item.quantity)
            for row in rows:
                assert row.phase_id is not None
                assert row.subproject_id is not None
                if phase_names[row.phase_id] == "Planung":
                    assert by_code[item.cbs_code].entry_type == "indirect"
        # the production building example demonstrates three phases and four
        # subprojects; every allocation names both a phase and a subproject,
        # and its planning and bridging phases carry only indirect costs
        production = [p for p in projects if p.name == "Produktionsgebäude"][0]
        production_phases = target.list_phases(production.id)
        assert [p.name for p in production_phases] == [
            "Planung",
            "Überbrückung",
            "Ausführung",
        ]
        assert [s.name for s in target.list_subprojects(production.id)] == [
            "Grundausbau",
            "Synthese",
            "Aufreinigung",
            "Isolation",
        ]
        production_phase_names = {p.id: p.name for p in production_phases}
        production_items = target.line_items_for_project(production.id)
        production_allocs = target.allocations_for_project(production.id)
        for item in production_items:
            rows = production_allocs.get(item.id, [])
            assert rows
            assert sum(r.quantity for r in rows) == pytest.approx(item.quantity)
            pairs = set()
            for row in rows:
                assert row.phase_id is not None
                assert row.subproject_id is not None
                pair = (row.phase_id, row.subproject_id)
                assert pair not in pairs
                pairs.add(pair)
                if production_phase_names[row.phase_id] in (
                    "Planung",
                    "Überbrückung",
                ):
                    assert by_code[item.cbs_code].entry_type == "indirect"
        # a second run on the now non-empty database is a no-op
        assert install_examples(target, default_examples_dir()) == []
        assert len(target.list_folders("template")) == 1
        assert len(target.list_folders("project")) == 1
        assert len(target.list_projects()) == 3
    finally:
        target.close()


def test_install_examples_noop_without_examples_dir(tmp_path):
    """A missing examples directory leaves an empty database untouched."""
    from pinke.storage_portability import install_examples

    target = Storage(tmp_path / "empty.db")
    try:
        assert install_examples(target, tmp_path / "no-such-dir") == []
        assert target.list_templates() == []
        assert target.list_projects() == []
        assert target.list_folders("template") == []
        assert target.list_folders("project") == []
    finally:
        target.close()


def test_install_examples_skips_wrong_kind_containers(tmp_path):
    """Each subfolder imports only its own kind; the other kind is skipped."""
    import shutil

    from pinke.portability import write_container
    from pinke.storage_portability import (
        EXAMPLES_FOLDER_NAME,
        PROJECT_EXAMPLES_SUBDIR,
        TEMPLATE_EXAMPLES_SUBDIR,
        default_examples_dir,
        install_examples,
    )

    examples = tmp_path / "examples"
    (examples / TEMPLATE_EXAMPLES_SUBDIR).mkdir(parents=True)
    (examples / PROJECT_EXAMPLES_SUBDIR).mkdir(parents=True)
    # a project-kind container in "cbs templates" must be skipped there …
    source = seeded_storage(tmp_path, "source.db")
    project = source.create_project("Example project")
    write_container(
        examples / TEMPLATE_EXAMPLES_SUBDIR / "a-project.pinke",
        source.build_project_export(project.id, include_template=False),
    )
    # … and a template container in "projects" must be skipped there
    shutil.copyfile(
        default_examples_dir() / TEMPLATE_EXAMPLES_SUBDIR / "SIA-BKP.pinke",
        examples / PROJECT_EXAMPLES_SUBDIR / "z-bkp.pinke",
    )
    source.close()
    shutil.copyfile(
        default_examples_dir() / TEMPLATE_EXAMPLES_SUBDIR / "SIA-BKP.pinke",
        examples / TEMPLATE_EXAMPLES_SUBDIR / "SIA-BKP.pinke",
    )
    target = Storage(tmp_path / "empty.db")
    try:
        imported = install_examples(target, examples)
        assert imported == ["SIA BKP"]  # only the template from its subfolder
        assert not target.list_projects()
        assert [f.name for f in target.list_folders("template")] == [EXAMPLES_FOLDER_NAME]
        assert target.list_folders("project") == []  # no project folder created
        assert len(target.list_templates()) == 1
    finally:
        target.close()


def test_import_builtin_archive_installs_missing_builtin(tmp_path):
    """A built-in template archive installs the built-in row when none exists."""
    from pinke.storage_portability import (
        EXAMPLES_FOLDER_NAME,
        TEMPLATE_EXAMPLES_SUBDIR,
        default_examples_dir,
    )
    from pinke.portability import read_container

    source = seeded_storage(tmp_path, "source.db")
    package = read_container(
        default_examples_dir() / TEMPLATE_EXAMPLES_SUBDIR / "SIA-BKP.pinke"
    )
    source.close()
    target = Storage(tmp_path / "target.db")
    try:
        folder = target.create_folder(EXAMPLES_FOLDER_NAME, kind="template")
        inspection = target.inspect_portability_import(
            package, expected_kind="template", target_folder_id=folder.id
        )
        assert inspection.action == "create"
        assert not inspection.requires_confirmation
        applied = target.apply_portability_import(
            package, expected_kind="template", target_folder_id=folder.id
        )
        assert applied.action == "create"
        builtin = target.get_template_by_uuid(BUILTIN_SIA_BKP_UUID)
        assert builtin is not None and builtin.is_builtin
        assert builtin.folder_id == folder.id
        assert len(target.entries_for_template(builtin.id)) == 917
        # re-importing is a no-op now that the row exists
        again = target.apply_portability_import(
            package, expected_kind="template", target_folder_id=folder.id
        )
        assert again.action == "noop"
        assert len([t for t in target.list_templates() if t.is_builtin]) == 1
    finally:
        target.close()
