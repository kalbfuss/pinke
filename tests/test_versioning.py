"""Tests for sqlalchemy-history versioning of all data entities."""
from collections import Counter

import sqlalchemy as sa
import pytest

from pinke.cbs import BUILTIN_SIA_BKP_UUID
from pinke.storage import Base, Storage
from ui_helpers import seeded_storage

HISTORY_TABLES = [
    "transaction",
    "projects_version",
    "line_items_version",
    "exchange_rates_version",
    "cbs_templates_version",
    "cbs_entries_version",
    "folders_version",
    "subprojects_version",
    "units_version",
]

# sqlalchemy-history operation types.
INSERT, UPDATE, DELETE = 0, 1, 2


def connect(db_path):
    """A raw connection for inspecting history tables."""
    return sa.create_engine(f"sqlite:///{db_path}").connect()


def table_names(db_path):
    with connect(db_path) as conn:
        return {
            row[0]
            for row in conn.execute(
                sa.text("SELECT name FROM sqlite_master WHERE type='table'")
            )
        }


def count_rows(db_path, table):
    with connect(db_path) as conn:
        return conn.execute(sa.text(f'SELECT COUNT(*) FROM "{table}"')).scalar()


def history_rows(db_path, table, where=""):
    with connect(db_path) as conn:
        return conn.execute(
            sa.text(f'SELECT * FROM "{table}" {where}')
        ).all()


def test_history_tables_created_on_new_database(storage, tmp_path):
    """A fresh database contains the transaction and per-entity history tables."""
    names = table_names(storage.path)
    for table in HISTORY_TABLES:
        assert table in names


def test_create_project_is_versioned(storage, tmp_path):
    """Creating a project writes a history row linked to a transaction."""
    project = storage.create_project("Demo")
    rows = history_rows(storage.path, "projects_version")
    assert len(rows) == 1
    row = rows[0]
    assert row.id == project.id
    assert row.name == "Demo"
    assert row.operation_type == INSERT
    with connect(storage.path) as conn:
        tx = conn.execute(
            sa.text('SELECT COUNT(*) FROM "transaction" WHERE id = :tid'),
            {"tid": row.transaction_id},
        ).scalar()
    assert tx == 1


def test_update_line_item_keeps_previous_version(storage, tmp_path):
    """Editing a line item keeps the previous version in the history table."""
    project = storage.create_project("Demo")
    item = storage.add_line_item(project.id, "a", 2, 50.0, "011")
    storage.update_line_item(item.id, "b", 3, 10.0, "011")

    rows = history_rows(
        storage.path, "line_items_version", f"WHERE id = {item.id}"
    )
    assert len(rows) == 2
    by_operation = {row.operation_type: row for row in rows}
    assert by_operation[INSERT].description == "a"
    assert by_operation[UPDATE].description == "b"
    assert by_operation[UPDATE].quantity == 3


def test_delete_line_item_is_versioned(storage, tmp_path):
    """Deleting a line item records a deletion in the history table."""
    project = storage.create_project("Demo")
    item = storage.add_line_item(project.id, "a", 2, 50.0, "011")
    storage.delete_line_item(item.id)

    rows = history_rows(
        storage.path, "line_items_version", f"WHERE id = {item.id}"
    )
    assert [row.operation_type for row in rows] == [INSERT, DELETE]


def test_delete_project_versions_its_line_items(storage, tmp_path):
    """Deleting a project versions the cascade-deleted line items too."""
    project = storage.create_project("Demo")
    item = storage.add_line_item(project.id, "a", 2, 50.0, "011")
    storage.delete_project(project.id)

    rows = history_rows(
        storage.path, "line_items_version", f"WHERE id = {item.id}"
    )
    assert [row.operation_type for row in rows] == [INSERT, DELETE]
    rows = history_rows(storage.path, "projects_version", f"WHERE id = {project.id}")
    # the line-item insert bumps the project's last_modified, so an UPDATE
    # version row exists between INSERT and DELETE
    assert [row.operation_type for row in rows] == [INSERT, UPDATE, DELETE]


def test_template_and_entry_changes_are_versioned(storage, tmp_path):
    """Template and CBS entry inserts, updates, and deletes are versioned."""
    template = storage.create_template("Mine")
    entry = storage.add_entry(template.id, "A", "Alpha", entry_type="direct")
    storage.update_entry(entry.id, "A", "Alpha v2", entry_type="indirect")
    storage.delete_entry(entry.id)

    rows = history_rows(storage.path, "cbs_templates_version")
    # each entry change also bumps the template's last_modified (UPDATE)
    assert [row.operation_type for row in rows if row.name == "Mine"] == [
        INSERT,
        UPDATE,
        UPDATE,
        UPDATE,
    ]
    rows = history_rows(storage.path, "cbs_entries_version", f"WHERE id = {entry.id}")
    assert [row.operation_type for row in rows] == [INSERT, UPDATE, DELETE]
    assert rows[1].description == "Alpha v2"
    assert [row.entry_type for row in rows] == ["direct", "indirect", "indirect"]


def test_delete_entry_reparenting_is_versioned(storage, tmp_path):
    """Deleting a parent entry versions the children's reparenting."""
    template = storage.create_template("Mine")
    parent = storage.add_entry(template.id, "P", "Parent")
    child = storage.add_entry(template.id, "C", "Child", parent_id=parent.id)
    storage.delete_entry(parent.id)

    rows = history_rows(storage.path, "cbs_entries_version", f"WHERE id = {child.id}")
    operations = [row.operation_type for row in rows]
    assert operations == [INSERT, UPDATE]
    assert rows[1].parent_id is None
    # the child really is a top-level entry now
    entries = {e.code: e for e in storage.entries_for_template(template.id)}
    assert entries["C"].parent_id is None


def test_reopen_creates_no_spurious_versions(storage, tmp_path):
    """Restarting (built-in template re-sync) adds no history rows."""
    storage.create_project("Demo")
    before = {table: count_rows(storage.path, table) for table in HISTORY_TABLES}
    storage.close()

    reopened = Storage(storage.path)
    try:
        after = {table: count_rows(storage.path, table) for table in HISTORY_TABLES}
    finally:
        reopened.close()
    assert after == before


@pytest.mark.slow
def test_entry_type_migration_backfills_seed_and_preserves_legacy_custom_rows(tmp_path):
    """Old current/history rows gain nullable types without losing CBS data."""
    db_path = tmp_path / "legacy-entry-types.db"
    storage = seeded_storage(tmp_path, "legacy-entry-types.db")
    template = storage.create_template("Legacy")
    parent = storage.add_entry(
        template.id, "P", "Parent", entry_type="direct"
    )
    child = storage.add_entry(
        template.id,
        "C",
        "Child",
        parent_id=parent.id,
        entry_type="indirect",
    )
    parent_position = parent.position
    child_position = child.position
    storage.close()

    engine = sa.create_engine(f"sqlite:///{db_path}")
    with engine.begin() as conn:
        conn.execute(sa.text("ALTER TABLE cbs_entries DROP COLUMN entry_type"))
        conn.execute(
            sa.text("ALTER TABLE cbs_entries_version DROP COLUMN entry_type")
        )
    engine.dispose()

    reopened = Storage(db_path)
    try:
        inspector = sa.inspect(reopened._engine)
        for table in ("cbs_entries", "cbs_entries_version"):
            columns = {
                column["name"]: column
                for column in inspector.get_columns(table)
            }
            assert columns["entry_type"]["nullable"] is True

        entries = {
            entry.id: entry
            for entry in reopened.entries_for_template(template.id)
        }
        assert entries[parent.id].entry_type is None
        assert entries[child.id].entry_type is None
        assert entries[parent.id].description == "Parent"
        assert entries[parent.id].position == parent_position
        assert entries[child.id].description == "Child"
        assert entries[child.id].parent_id == parent.id
        assert entries[child.id].position == child_position

        builtin = next(t for t in reopened.list_templates() if t.is_builtin)
        seed_entries = reopened.entries_for_template(builtin.id)
        # no startup seed sync anymore: the re-added column stays unassigned
        assert len(seed_entries) == 917
        assert all(entry.entry_type is None for entry in seed_entries)
        legacy_history = history_rows(
            db_path, "cbs_entries_version", f"WHERE id = {parent.id}"
        )
        assert legacy_history
        assert all(row.entry_type is None for row in legacy_history)
    finally:
        reopened.close()

    before = {table: count_rows(db_path, table) for table in HISTORY_TABLES}
    restarted = Storage(db_path)
    try:
        after = {table: count_rows(db_path, table) for table in HISTORY_TABLES}
    finally:
        restarted.close()
    assert after == before


def test_existing_database_gains_history_tables(tmp_path):
    """A pre-versioning database gains history tables without data loss."""
    db_path = tmp_path / "old.db"
    engine = sa.create_engine(f"sqlite:///{db_path}")
    data_tables = [
        Base.metadata.tables[name]
        for name in ("projects", "line_items", "cbs_templates", "cbs_entries")
    ]
    Base.metadata.create_all(engine, tables=data_tables)
    with engine.begin() as conn:
        conn.execute(
            sa.text(
                "INSERT INTO projects (name, created_at, cbs_template_id) "
                "VALUES ('Legacy', '2026-01-01T00:00:00+00:00', NULL)"
            )
        )
    engine.dispose()
    assert "projects_version" not in table_names(db_path)

    storage = Storage(db_path)
    try:
        names = table_names(db_path)
        for table in HISTORY_TABLES:
            assert table in names
        assert [p.name for p in storage.list_projects()] == ["Legacy"]
    finally:
        storage.close()


def test_subproject_changes_are_versioned(storage, tmp_path):
    """Create/reorder/delete of subprojects write history rows."""
    project = storage.create_project("Demo")
    sub = storage.create_subproject(project.id, "Part A", "desc")
    other = storage.create_subproject(project.id, "Part B")
    rows = history_rows(storage.path, "subprojects_version", f"WHERE id = {sub.id}")
    assert [row.operation_type for row in rows] == [INSERT]
    assert rows[0].name == "Part A" and rows[0].description == "desc"
    # reorder updates the versioned rows
    storage.reorder_subprojects(project.id, [other.id, sub.id])
    rows = history_rows(storage.path, "subprojects_version", f"WHERE id = {sub.id}")
    assert [row.operation_type for row in rows] == [INSERT, UPDATE]
    assert rows[-1].position == 1
    # deleting a single subproject is versioned
    storage.delete_subproject(sub.id)
    rows = history_rows(storage.path, "subprojects_version", f"WHERE id = {sub.id}")
    assert [row.operation_type for row in rows] == [INSERT, UPDATE, DELETE]
    # deleting the project versions the remaining subproject
    # (INSERT + UPDATE from the reorder + DELETE from the project deletion)
    storage.delete_project(project.id)
    rows = history_rows(storage.path, "subprojects_version", f"WHERE id = {other.id}")
    assert [row.operation_type for row in rows] == [INSERT, UPDATE, DELETE]


def test_folder_changes_are_versioned(storage, tmp_path):
    """Creating, updating, and deleting a folder writes history rows."""
    folder = storage.create_folder("F", "desc")
    rows = history_rows(storage.path, "folders_version", f"WHERE id = {folder.id}")
    assert [row.operation_type for row in rows] == [INSERT]
    storage.update_folder(folder.id, "F2", "new")
    storage.delete_folder(folder.id)
    rows = history_rows(storage.path, "folders_version", f"WHERE id = {folder.id}")
    assert [row.operation_type for row in rows] == [INSERT, UPDATE, DELETE]


def test_unit_changes_are_versioned(storage, tmp_path):
    """Create/update/delete of a unit of measure writes history rows."""
    unit = storage.create_unit("l", "Liters")
    rows = history_rows(storage.path, "units_version", f"WHERE id = {unit.id}")
    assert [row.operation_type for row in rows] == [INSERT]
    assert rows[0].code == "l" and rows[0].label == "Liters"
    storage.update_unit("l", "Liter")
    rows = history_rows(storage.path, "units_version", f"WHERE id = {unit.id}")
    assert [row.operation_type for row in rows] == [INSERT, UPDATE]
    assert rows[-1].label == "Liter"
    storage.delete_unit("l")
    rows = history_rows(storage.path, "units_version", f"WHERE id = {unit.id}")
    assert [row.operation_type for row in rows] == [INSERT, UPDATE, DELETE]


def test_uuid_history_columns_are_nullable_without_unique_indexes(storage):
    """History inherits nullable UUID storage but no current-row uniqueness."""
    inspector = sa.inspect(storage._engine)
    for table in ("projects_version", "cbs_templates_version"):
        columns = {column["name"]: column for column in inspector.get_columns(table)}
        assert columns["uuid"]["nullable"] is True
        assert all(not index["unique"] for index in inspector.get_indexes(table))


def test_uuid_history_rows_carry_identity_through_edits_and_deletes(storage):
    """Every new project and template history row carries the current UUID."""
    project = storage.create_project("Project")
    template = storage.create_template("Template")
    storage.update_project(project.id, "Renamed", project.cbs_template_id)
    storage.rename_template(template.id, "Renamed template")
    storage.delete_project(project.id)
    storage.delete_template(template.id)

    for table, row_id, expected_uuid in (
        ("projects_version", project.id, project.uuid),
        ("cbs_templates_version", template.id, template.uuid),
    ):
        rows = history_rows(storage.path, table, f"WHERE id = {row_id}")
        assert [row.operation_type for row in rows] == [INSERT, UPDATE, DELETE]
        assert {row.uuid for row in rows} == {expected_uuid}

    builtin = [t for t in storage.list_templates() if t.is_builtin][0]
    builtin_rows = history_rows(
        storage.path, "cbs_templates_version", f"WHERE id = {builtin.id}"
    )
    assert builtin_rows
    assert {row.uuid for row in builtin_rows} == {BUILTIN_SIA_BKP_UUID}


def test_uuid_migration_leaves_legacy_history_null_and_versions_new_changes(tmp_path):
    """Old history stays NULL while new changes receive the current UUID."""
    db_path = tmp_path / "legacy-history-uuid.db"
    storage = seeded_storage(tmp_path, "legacy-history-uuid.db")
    project = storage.create_project("Project")
    template = storage.create_template("Template")
    storage.close()
    engine = sa.create_engine(f"sqlite:///{db_path}")
    with engine.begin() as conn:
        conn.execute(sa.text("ALTER TABLE projects_version DROP COLUMN uuid"))
        conn.execute(sa.text("ALTER TABLE cbs_templates_version DROP COLUMN uuid"))
    engine.dispose()

    reopened = Storage(db_path)
    try:
        inspector = sa.inspect(reopened._engine)
        for table in ("projects_version", "cbs_templates_version"):
            columns = {
                column["name"]: column for column in inspector.get_columns(table)
            }
            assert columns["uuid"]["nullable"] is True
        assert all(
            row.uuid is None
            for row in history_rows(db_path, "projects_version")
        )
        assert all(
            row.uuid is None
            for row in history_rows(db_path, "cbs_templates_version")
        )

        reopened.update_project(project.id, "Renamed", project.cbs_template_id)
        reopened.rename_template(template.id, "Renamed template")
        project_rows = history_rows(db_path, "projects_version")
        template_rows = history_rows(
            db_path, "cbs_templates_version", f"WHERE id = {template.id}"
        )
        assert project_rows[-1].uuid == project.uuid
        assert template_rows[-1].uuid == template.uuid
    finally:
        reopened.close()
