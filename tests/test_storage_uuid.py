"""Tests for UUID identity management, conflicts, and migration."""
import sqlite3
import uuid

import pytest
from sqlalchemy import Index
from sqlalchemy.exc import IntegrityError

from pinke.cbs import BUILTIN_SIA_BKP_UUID
from pinke.storage import CbsTemplateRow, ProjectRow, Storage
from ui_helpers import (
    assert_canonical_uuid4,
    execute_sql,
    fetch_sql_row,
    fetch_sql_rows,
    fresh_storage,
)


def test_uuid_identities_survive_rename_and_reopen(tmp_path):
    db = tmp_path / "uuid.db"
    s1 = fresh_storage(db)
    try:
        project = s1.create_project("Project")
        template = s1.create_template("Template")
        builtin = [t for t in s1.list_templates() if t.is_builtin][0]
        project_uuid = project.uuid
        template_uuid = template.uuid
        assert_canonical_uuid4(project_uuid)
        assert_canonical_uuid4(template_uuid)
        assert builtin.uuid == BUILTIN_SIA_BKP_UUID

        s1.update_project(project.id, "Renamed project", project.cbs_template_id)
        s1.rename_template(template.id, "Renamed template")
    finally:
        s1.close()

    s2 = Storage(db)
    try:
        assert s2.get_project(project.id).uuid == project_uuid
        assert s2.get_template(template.id).uuid == template_uuid
        assert [t for t in s2.list_templates() if t.is_builtin][0].uuid == (
            BUILTIN_SIA_BKP_UUID
        )
    finally:
        s2.close()


def test_uuid_project_copies_receive_fresh_identities(storage):
    source = storage.create_project("Source")
    folder = storage.create_folder("Target")

    direct = storage.copy_project(source.id, None)
    nested = storage.copy_project(source.id, folder.id)

    assert len({source.uuid, direct.uuid, nested.uuid}) == 3
    assert_canonical_uuid4(direct.uuid)
    assert_canonical_uuid4(nested.uuid)


def test_uuid_user_templates_receive_distinct_random_identities(storage):
    first = storage.create_template("First")
    second = storage.create_template("Second")

    assert_canonical_uuid4(first.uuid)
    assert_canonical_uuid4(second.uuid)
    assert first.uuid != second.uuid
    assert BUILTIN_SIA_BKP_UUID not in {first.uuid, second.uuid}


def test_uuid_duplicate_project_identity_is_rejected(storage):
    project = storage.create_project("Source")
    storage._session.add(ProjectRow(name="Duplicate", uuid=project.uuid))

    with pytest.raises(IntegrityError):
        storage._session.commit()
    storage._session.rollback()


def test_uuid_duplicate_template_identity_is_rejected(storage):
    template = storage.create_template("Source")
    storage._session.add(
        CbsTemplateRow(name="Duplicate", is_builtin=False, uuid=template.uuid)
    )

    with pytest.raises(IntegrityError):
        storage._session.commit()
    storage._session.rollback()


def test_uuid_builtin_singleton_index_rejects_second_builtin(storage):
    storage._session.add(
        CbsTemplateRow(
            name="Second built-in",
            is_builtin=True,
            uuid="123e4567-e89b-42d3-a456-426614174000",
        )
    )

    with pytest.raises(IntegrityError):
        storage._session.commit()
    storage._session.rollback()
    assert len([t for t in storage.list_templates() if t.is_builtin]) == 1


def test_uuid_builtin_identity_survives_restart(tmp_path):
    """The built-in template installed from the examples keeps its fixed UUID."""
    db = tmp_path / "builtin-uuid.db"
    s1 = fresh_storage(db)
    try:
        builtin = [t for t in s1.list_templates() if t.is_builtin][0]
        assert builtin.uuid == BUILTIN_SIA_BKP_UUID
    finally:
        s1.close()

    s2 = Storage(db)
    try:
        assert s2.get_template(builtin.id).uuid == BUILTIN_SIA_BKP_UUID
    finally:
        s2.close()


@pytest.mark.parametrize(
    "value",
    [
        "not-a-uuid",
        "123E4567-E89B-42D3-A456-426614174000",
        "123e4567-e89b-12d3-a456-426614174000",
    ],
)
def test_uuid_conflict_rejects_invalid_project_identity(tmp_path, value):
    db = tmp_path / "invalid-uuid.db"
    storage = fresh_storage(db)
    project = storage.create_project("Project")
    storage.close()
    execute_sql(db, "UPDATE projects SET uuid = ? WHERE id = ?", (value, project.id))

    with pytest.raises(ValueError, match="UUIDv4"):
        Storage(db)
    assert fetch_sql_row(
        db, "SELECT uuid FROM projects WHERE id = ?", (project.id,)
    ) == (value,)


def test_uuid_conflict_rejects_duplicate_project_identities_before_backfill(tmp_path):
    db = tmp_path / "duplicate-project-uuid.db"
    storage = fresh_storage(db)
    first = storage.create_project("First")
    second = storage.create_project("Second")
    missing = storage.create_project("Missing")
    storage.close()
    execute_sql(db, "DROP INDEX uq_projects_uuid")
    execute_sql(
        db, "UPDATE projects SET uuid = ? WHERE id = ?", (first.uuid, second.id)
    )
    execute_sql(db, "UPDATE projects SET uuid = NULL WHERE id = ?", (missing.id,))

    with pytest.raises(ValueError, match="share UUID"):
        Storage(db)
    assert fetch_sql_row(
        db, "SELECT uuid FROM projects WHERE id = ?", (second.id,)
    ) == (first.uuid,)
    assert fetch_sql_row(
        db, "SELECT uuid FROM projects WHERE id = ?", (missing.id,)
    ) == (None,)


def test_uuid_conflict_rejects_duplicate_template_identities(tmp_path):
    db = tmp_path / "duplicate-template-uuid.db"
    storage = Storage(db)
    first = storage.create_template("First")
    second = storage.create_template("Second")
    storage.close()
    execute_sql(db, "DROP INDEX uq_cbs_templates_uuid")
    execute_sql(
        db, "UPDATE cbs_templates SET uuid = ? WHERE id = ?", (first.uuid, second.id)
    )

    with pytest.raises(ValueError, match="share UUID"):
        Storage(db)
    assert fetch_sql_row(
        db, "SELECT uuid FROM cbs_templates WHERE id = ?", (second.id,)
    ) == (first.uuid,)


def test_uuid_conflict_rejects_multiple_builtin_rows(tmp_path):
    db = tmp_path / "multiple-builtins.db"
    storage = fresh_storage(db)
    storage.close()
    other_uuid = "123e4567-e89b-42d3-a456-426614174000"
    execute_sql(db, "DROP INDEX uq_cbs_templates_builtin_singleton")
    execute_sql(
        db,
        "INSERT INTO cbs_templates (name, is_builtin, uuid) VALUES (?, ?, ?)",
        ("Second built-in", 1, other_uuid),
    )

    with pytest.raises(ValueError, match="multiple built-in"):
        Storage(db)
    assert fetch_sql_row(
        db, "SELECT count(*) FROM cbs_templates WHERE is_builtin = 1"
    ) == (2,)
    assert fetch_sql_row(
        db, "SELECT uuid FROM cbs_templates WHERE name = 'Second built-in'"
    ) == (other_uuid,)


def test_uuid_conflict_rejects_builtin_uuid_mismatch_on_startup(tmp_path):
    db = tmp_path / "builtin-mismatch.db"
    storage = fresh_storage(db)
    storage.close()
    other_uuid = "123e4567-e89b-42d3-a456-426614174000"
    execute_sql(
        db, "UPDATE cbs_templates SET uuid = ? WHERE is_builtin = 1", (other_uuid,)
    )

    with pytest.raises(ValueError, match="UUID conflict"):
        Storage(db)
    assert fetch_sql_row(
        db, "SELECT uuid FROM cbs_templates WHERE is_builtin = 1"
    ) == (other_uuid,)


def test_uuid_conflict_rejects_reserved_builtin_uuid_on_user_template(tmp_path):
    db = tmp_path / "reserved-builtin-uuid.db"
    storage = fresh_storage(db)
    storage.close()
    execute_sql(db, "UPDATE cbs_templates SET is_builtin = 0 WHERE is_builtin = 1")

    with pytest.raises(ValueError, match="reserved built-in UUID"):
        Storage(db)
    assert fetch_sql_row(
        db, "SELECT is_builtin, uuid FROM cbs_templates"
    ) == (0, BUILTIN_SIA_BKP_UUID)


def test_uuid_migration_backfills_legacy_rows_and_indexes(tmp_path):
    db = tmp_path / "legacy-uuid.db"
    conn = sqlite3.connect(db)
    conn.executescript(
        "CREATE TABLE projects ("
        " id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL,"
        " created_at TEXT NOT NULL DEFAULT (datetime('now')), cbs_template_id INTEGER,"
        " sponsor TEXT NOT NULL DEFAULT '', project_manager TEXT NOT NULL DEFAULT '',"
        " location TEXT NOT NULL DEFAULT '', description TEXT NOT NULL DEFAULT '',"
        " folder_id INTEGER, position INTEGER, currency_code TEXT);"
        "CREATE TABLE cbs_templates ("
        " id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL UNIQUE,"
        " is_builtin BOOLEAN NOT NULL DEFAULT 0);"
        "INSERT INTO cbs_templates (name, is_builtin) VALUES ('SIA BKP', 1), ('User', 0);"
        "INSERT INTO projects (name, cbs_template_id, description) VALUES"
        " ('Old', 1, 'Keep'), ('Second', 2, 'Also keep');"
    )
    conn.commit()
    conn.close()

    storage = Storage(db)
    projects = storage.list_projects()
    templates = storage.list_templates()
    storage.close()

    project_uuids = {project.name: project.uuid for project in projects}
    template_uuids = {template.name: template.uuid for template in templates}
    assert {project.name: project.description for project in projects} == {
        "Old": "Keep",
        "Second": "Also keep",
    }
    assert len(set(project_uuids.values())) == 2
    assert len(set(template_uuids.values())) == 2
    for value in (*project_uuids.values(), template_uuids["User"]):
        assert_canonical_uuid4(value)
    assert template_uuids["SIA BKP"] == BUILTIN_SIA_BKP_UUID

    project_indexes = {
        row[1]: row for row in fetch_sql_rows(db, "PRAGMA index_list('projects')")
    }
    template_indexes = {
        row[1]: row
        for row in fetch_sql_rows(db, "PRAGMA index_list('cbs_templates')")
    }
    assert project_indexes["uq_projects_uuid"][2] == 1
    assert template_indexes["uq_cbs_templates_uuid"][2] == 1
    assert template_indexes["uq_cbs_templates_builtin_singleton"][2] == 1
    assert template_indexes["uq_cbs_templates_builtin_singleton"][4] == 1

    reopened = Storage(db)
    try:
        assert {p.name: p.uuid for p in reopened.list_projects()} == project_uuids
        assert {t.name: t.uuid for t in reopened.list_templates()} == template_uuids
        assert {p.name: p.description for p in reopened.list_projects()} == {
            "Old": "Keep",
            "Second": "Also keep",
        }
    finally:
        reopened.close()


def test_uuid_migration_retries_indexes_without_regenerating_identities(
    tmp_path, monkeypatch
):
    db = tmp_path / "retry-uuid.db"
    storage = fresh_storage(db)
    project = storage.create_project("Project")
    template = storage.create_template("Template")
    builtin = [t for t in storage.list_templates() if t.is_builtin][0]
    storage.close()
    for index_name in (
        "uq_projects_uuid",
        "uq_cbs_templates_uuid",
        "uq_cbs_templates_builtin_singleton",
    ):
        execute_sql(db, f"DROP INDEX {index_name}")
    execute_sql(db, "UPDATE projects SET uuid = '' WHERE id = ?", (project.id,))
    execute_sql(
        db, "UPDATE cbs_templates SET uuid = NULL WHERE id IN (?, ?)", (
            template.id,
            builtin.id,
        )
    )

    original_create = Index.create

    def interrupt_create(index, bind, checkfirst=False):
        """Simulate an interrupted post-backfill index creation."""
        raise RuntimeError("interrupted index creation")

    monkeypatch.setattr(Index, "create", interrupt_create)
    with pytest.raises(RuntimeError, match="interrupted index creation"):
        Storage(db)
    monkeypatch.setattr(Index, "create", original_create)

    project_uuid = fetch_sql_row(
        db, "SELECT uuid FROM projects WHERE id = ?", (project.id,)
    )[0]
    template_uuids = {
        row[0]: row[1]
        for row in fetch_sql_rows(db, "SELECT id, uuid FROM cbs_templates")
    }
    assert_canonical_uuid4(project_uuid)
    assert_canonical_uuid4(template_uuids[template.id])
    assert template_uuids[builtin.id] == BUILTIN_SIA_BKP_UUID

    reopened = Storage(db)
    try:
        assert reopened.get_project(project.id).uuid == project_uuid
        assert reopened.get_template(template.id).uuid == template_uuids[template.id]
        assert reopened.get_template(builtin.id).uuid == BUILTIN_SIA_BKP_UUID
    finally:
        reopened.close()


def test_uuid_independent_fresh_databases_share_builtin_identity(tmp_path):
    paths = [tmp_path / "fresh-a.db", tmp_path / "fresh-b.db"]
    stores = [fresh_storage(path) for path in paths]
    try:
        builtin_uuids = []
        user_uuids = []
        expected_templates = []
        for index, storage in enumerate(stores):
            builtin = [t for t in storage.list_templates() if t.is_builtin][0]
            first = storage.create_template(f"First {index}")
            second = storage.create_template(f"Second {index}")
            builtin_uuids.append(builtin.uuid)
            user_uuids.extend((first.uuid, second.uuid))
            expected_templates.append(
                {template.name: template.uuid for template in storage.list_templates()}
            )
    finally:
        for storage in stores:
            storage.close()

    assert builtin_uuids == [BUILTIN_SIA_BKP_UUID, BUILTIN_SIA_BKP_UUID]
    assert len(set(user_uuids)) == 4
    for value in user_uuids:
        assert_canonical_uuid4(value)

    for path, expected in zip(paths, expected_templates):
        reopened = Storage(path)
        try:
            assert {
                template.name: template.uuid for template in reopened.list_templates()
            } == expected
        finally:
            reopened.close()


