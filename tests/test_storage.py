from collections import Counter
import sqlite3
import uuid

import pytest
from sqlalchemy.exc import IntegrityError

from pinke.cbs import BUILTIN_SIA_BKP_UUID
from pinke.storage import CbsEntryRow, CbsTemplateRow, ProjectRow, Storage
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


def _assert_canonical_uuid4(value: str) -> None:
    """Assert that a value is a canonical RFC 4122 UUID version 4 string."""
    parsed = uuid.UUID(value)
    assert parsed.version == 4
    assert parsed.variant == uuid.RFC_4122
    assert str(parsed) == value


def _execute_sql(db, statement, parameters=()):
    """Execute and commit one statement on a closed test database."""
    conn = sqlite3.connect(db)
    try:
        conn.execute(statement, parameters)
        conn.commit()
    finally:
        conn.close()


def _fetch_sql_rows(db, statement, parameters=()):
    """Fetch all matching rows from a test database and close the connection."""
    conn = sqlite3.connect(db)
    try:
        return conn.execute(statement, parameters).fetchall()
    finally:
        conn.close()


def _fetch_sql_row(db, statement, parameters=()):
    """Fetch one row from a test database and close the connection."""
    rows = _fetch_sql_rows(db, statement, parameters)
    return rows[0] if rows else None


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


@pytest.mark.slow
def test_project_fields_persist_across_reopen(tmp_path):
    """The additional fields survive a storage reopen."""
    db = seeded_db_copy(tmp_path)
    s1 = Storage(db)
    p = s1.create_project("Demo", sponsor="ACME", location="Berlin")
    s1.close()
    s2 = Storage(db)
    try:
        loaded = s2.get_project(p.id)
        assert loaded.sponsor == "ACME"
        assert loaded.location == "Berlin"
        assert loaded.project_manager == ""
        assert loaded.description == ""
    finally:
        s2.close()


def test_migration_adds_project_field_columns(tmp_path):
    """A database from before the fields gains them empty, data preserved."""
    import sqlite3

    db = tmp_path / "old.db"
    conn = sqlite3.connect(db)
    conn.executescript(
        "CREATE TABLE projects (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL,"
        " created_at TEXT NOT NULL DEFAULT (datetime('now')), cbs_template_id INTEGER);"
        "INSERT INTO projects (name) VALUES ('Old');"
    )
    conn.commit()
    conn.close()

    s = Storage(db)
    try:
        p = s.list_projects()[0]
        assert p.name == "Old"
        assert p.sponsor == ""
        assert p.project_manager == ""
        assert p.location == ""
        assert p.description == ""
        updated = s.update_project(p.id, "Old", p.cbs_template_id, sponsor="ACME")
        assert updated.sponsor == "ACME"
    finally:
        s.close()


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


def test_subproject_positions_backfilled_on_reopen(storage):
    """Rows without a position get dense positions in creation order on startup."""
    import sqlalchemy as sa

    p = storage.create_project("Demo")
    a = storage.create_subproject(p.id, "A")
    b = storage.create_subproject(p.id, "B")
    engine = sa.create_engine(f"sqlite:///{storage.path}")
    with engine.begin() as conn:
        conn.execute(sa.text("UPDATE subprojects SET position = NULL"))
    engine.dispose()
    storage.close()
    reopened = Storage(storage.path)
    try:
        subs = reopened.list_subprojects(p.id)
        assert [(s.name, s.position) for s in subs] == [("A", 0), ("B", 1)]
    finally:
        reopened.close()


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


def test_subprojects_survive_snapshot_restore(storage):
    p = storage.create_project("Demo")
    storage.create_subproject(p.id, "Part A", "desc")
    snap = storage.snapshot()
    storage.delete_project(p.id)
    storage.restore(snap)
    subs = storage.list_subprojects(p.id)
    assert [(s.name, s.description) for s in subs] == [("Part A", "desc")]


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


def test_phase_positions_backfilled_on_reopen(storage):
    """Rows without a position get dense positions in creation order on startup."""
    import sqlalchemy as sa

    p = storage.create_project("Demo")
    a = storage.create_phase(p.id, "A")
    b = storage.create_phase(p.id, "B")
    engine = sa.create_engine(f"sqlite:///{storage.path}")
    with engine.begin() as conn:
        conn.execute(sa.text("UPDATE project_phases SET position = NULL"))
    engine.dispose()
    storage.close()
    reopened = Storage(storage.path)
    try:
        phases = reopened.list_phases(p.id)
        assert [(ph.name, ph.position) for ph in phases] == [("A", 0), ("B", 1)]
    finally:
        reopened.close()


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


def test_phases_survive_snapshot_restore(storage):
    p = storage.create_project("Demo")
    storage.create_phase(p.id, "Phase A", "desc")
    snap = storage.snapshot()
    storage.delete_project(p.id)
    storage.restore(snap)
    phases = storage.list_phases(p.id)
    assert [(ph.name, ph.description) for ph in phases] == [("Phase A", "desc")]


def test_delete_line_item(storage):
    p = storage.create_project("Demo")
    item = storage.add_line_item(p.id, "a", 2, 50.0, "011")
    storage.delete_line_item(item.id)
    assert storage.line_items_for_project(p.id) == []
    assert storage.project_total(p.id) == 0.0


def test_persistence_across_reopen(tmp_path):
    db = tmp_path / "data.db"
    s1 = Storage(db)
    p = s1.create_project("Demo")
    s1.add_line_item(p.id, "a", 2, 50.0, "011")
    s1.close()

    s2 = Storage(db)
    try:
        projects = s2.list_projects()
        assert [x.name for x in projects] == ["Demo"]
        assert s2.project_total(projects[0].id) == 100.0
    finally:
        s2.close()


def test_uuid_identities_survive_rename_and_reopen(tmp_path):
    db = tmp_path / "uuid.db"
    s1 = Storage(db)
    try:
        project = s1.create_project("Project")
        template = s1.create_template("Template")
        builtin = [t for t in s1.list_templates() if t.is_builtin][0]
        project_uuid = project.uuid
        template_uuid = template.uuid
        _assert_canonical_uuid4(project_uuid)
        _assert_canonical_uuid4(template_uuid)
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
    _assert_canonical_uuid4(direct.uuid)
    _assert_canonical_uuid4(nested.uuid)


def test_uuid_user_templates_receive_distinct_random_identities(storage):
    first = storage.create_template("First")
    second = storage.create_template("Second")

    _assert_canonical_uuid4(first.uuid)
    _assert_canonical_uuid4(second.uuid)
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


def test_uuid_builtin_identity_survives_sync_and_restart(tmp_path):
    db = tmp_path / "builtin-uuid.db"
    s1 = Storage(db)
    try:
        builtin = [t for t in s1.list_templates() if t.is_builtin][0]
        assert builtin.uuid == BUILTIN_SIA_BKP_UUID
        s1._sync_builtin_template()
        assert s1.get_template(builtin.id).uuid == BUILTIN_SIA_BKP_UUID
    finally:
        s1.close()

    s2 = Storage(db)
    try:
        assert s2.get_template(builtin.id).uuid == BUILTIN_SIA_BKP_UUID
        s2._sync_builtin_template()
        assert s2.get_template(builtin.id).uuid == BUILTIN_SIA_BKP_UUID
    finally:
        s2.close()


def test_uuid_builtin_conflicting_identity_fails_loudly(storage):
    builtin = [t for t in storage.list_templates() if t.is_builtin][0]
    row = storage._session.get(CbsTemplateRow, builtin.id)
    row.uuid = "123e4567-e89b-42d3-a456-426614174000"
    storage._session.commit()

    with pytest.raises(ValueError, match="UUID conflict"):
        storage._sync_builtin_template()
    assert row.uuid == "123e4567-e89b-42d3-a456-426614174000"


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
    storage = Storage(db)
    project = storage.create_project("Project")
    storage.close()
    _execute_sql(db, "UPDATE projects SET uuid = ? WHERE id = ?", (value, project.id))

    with pytest.raises(ValueError, match="UUIDv4"):
        Storage(db)
    assert _fetch_sql_row(
        db, "SELECT uuid FROM projects WHERE id = ?", (project.id,)
    ) == (value,)


def test_uuid_conflict_rejects_duplicate_project_identities_before_backfill(tmp_path):
    db = tmp_path / "duplicate-project-uuid.db"
    storage = Storage(db)
    first = storage.create_project("First")
    second = storage.create_project("Second")
    missing = storage.create_project("Missing")
    storage.close()
    _execute_sql(db, "DROP INDEX uq_projects_uuid")
    _execute_sql(
        db, "UPDATE projects SET uuid = ? WHERE id = ?", (first.uuid, second.id)
    )
    _execute_sql(db, "UPDATE projects SET uuid = NULL WHERE id = ?", (missing.id,))

    with pytest.raises(ValueError, match="share UUID"):
        Storage(db)
    assert _fetch_sql_row(
        db, "SELECT uuid FROM projects WHERE id = ?", (second.id,)
    ) == (first.uuid,)
    assert _fetch_sql_row(
        db, "SELECT uuid FROM projects WHERE id = ?", (missing.id,)
    ) == (None,)


def test_uuid_conflict_rejects_duplicate_template_identities(tmp_path):
    db = tmp_path / "duplicate-template-uuid.db"
    storage = Storage(db)
    first = storage.create_template("First")
    second = storage.create_template("Second")
    storage.close()
    _execute_sql(db, "DROP INDEX uq_cbs_templates_uuid")
    _execute_sql(
        db, "UPDATE cbs_templates SET uuid = ? WHERE id = ?", (first.uuid, second.id)
    )

    with pytest.raises(ValueError, match="share UUID"):
        Storage(db)
    assert _fetch_sql_row(
        db, "SELECT uuid FROM cbs_templates WHERE id = ?", (second.id,)
    ) == (first.uuid,)


def test_uuid_conflict_rejects_multiple_builtin_rows(tmp_path):
    db = tmp_path / "multiple-builtins.db"
    storage = Storage(db)
    storage.close()
    other_uuid = "123e4567-e89b-42d3-a456-426614174000"
    _execute_sql(db, "DROP INDEX uq_cbs_templates_builtin_singleton")
    _execute_sql(
        db,
        "INSERT INTO cbs_templates (name, is_builtin, uuid) VALUES (?, ?, ?)",
        ("Second built-in", 1, other_uuid),
    )

    with pytest.raises(ValueError, match="multiple built-in"):
        Storage(db)
    assert _fetch_sql_row(
        db, "SELECT count(*) FROM cbs_templates WHERE is_builtin = 1"
    ) == (2,)
    assert _fetch_sql_row(
        db, "SELECT uuid FROM cbs_templates WHERE name = 'Second built-in'"
    ) == (other_uuid,)


def test_uuid_conflict_rejects_builtin_uuid_mismatch_on_startup(tmp_path):
    db = tmp_path / "builtin-mismatch.db"
    storage = Storage(db)
    storage.close()
    other_uuid = "123e4567-e89b-42d3-a456-426614174000"
    _execute_sql(
        db, "UPDATE cbs_templates SET uuid = ? WHERE is_builtin = 1", (other_uuid,)
    )

    with pytest.raises(ValueError, match="UUID conflict"):
        Storage(db)
    assert _fetch_sql_row(
        db, "SELECT uuid FROM cbs_templates WHERE is_builtin = 1"
    ) == (other_uuid,)


def test_uuid_conflict_rejects_reserved_builtin_uuid_on_user_template(tmp_path):
    db = tmp_path / "reserved-builtin-uuid.db"
    storage = Storage(db)
    storage.close()
    _execute_sql(db, "UPDATE cbs_templates SET is_builtin = 0 WHERE is_builtin = 1")

    with pytest.raises(ValueError, match="reserved built-in UUID"):
        Storage(db)
    assert _fetch_sql_row(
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
        _assert_canonical_uuid4(value)
    assert template_uuids["SIA BKP"] == BUILTIN_SIA_BKP_UUID

    project_indexes = {
        row[1]: row for row in _fetch_sql_rows(db, "PRAGMA index_list('projects')")
    }
    template_indexes = {
        row[1]: row
        for row in _fetch_sql_rows(db, "PRAGMA index_list('cbs_templates')")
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
    from sqlalchemy import Index

    db = tmp_path / "retry-uuid.db"
    storage = Storage(db)
    project = storage.create_project("Project")
    template = storage.create_template("Template")
    builtin = [t for t in storage.list_templates() if t.is_builtin][0]
    storage.close()
    for index_name in (
        "uq_projects_uuid",
        "uq_cbs_templates_uuid",
        "uq_cbs_templates_builtin_singleton",
    ):
        _execute_sql(db, f"DROP INDEX {index_name}")
    _execute_sql(db, "UPDATE projects SET uuid = '' WHERE id = ?", (project.id,))
    _execute_sql(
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

    project_uuid = _fetch_sql_row(
        db, "SELECT uuid FROM projects WHERE id = ?", (project.id,)
    )[0]
    template_uuids = {
        row[0]: row[1]
        for row in _fetch_sql_rows(db, "SELECT id, uuid FROM cbs_templates")
    }
    _assert_canonical_uuid4(project_uuid)
    _assert_canonical_uuid4(template_uuids[template.id])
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
    stores = [Storage(path) for path in paths]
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
        _assert_canonical_uuid4(value)

    for path, expected in zip(paths, expected_templates):
        reopened = Storage(path)
        try:
            assert {
                template.name: template.uuid for template in reopened.list_templates()
            } == expected
        finally:
            reopened.close()


# -- CBS templates and codes ---------------------------------------------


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


def test_builtin_template_sync_keeps_user_entries(storage):
    builtin = storage.list_templates()[0]
    storage.add_entry(builtin.id, "X9", "Custom")
    # simulate a restart: re-sync must keep the extra entry and refresh the seed
    storage._sync_builtin_template()
    entries = storage.entries_for_template(builtin.id)
    by_code = {e.code: e for e in entries}
    assert by_code["X9"].description == "Custom"
    assert len(entries) == 918
    assert by_code["2"].description == "Gebäude"
    assert by_code["X9"].entry_type is None


def test_builtin_type_sync_backfills_only_missing_seed_types(storage):
    builtin = storage.list_templates()[0]
    by_code = {e.code: e for e in storage.entries_for_template(builtin.id)}
    missing = by_code["2"]
    explicit = by_code["21"]
    storage.update_entry(
        missing.id,
        missing.code,
        missing.description,
        missing.parent_id,
        entry_type=None,
    )
    storage.update_entry(
        explicit.id,
        explicit.code,
        explicit.description,
        explicit.parent_id,
        entry_type="reserves",
    )
    typed = storage.add_entry(builtin.id, "X-Typed", entry_type="indirect")
    unassigned = storage.add_entry(builtin.id, "X-Unassigned")

    storage._sync_builtin_template()

    by_code = {e.code: e for e in storage.entries_for_template(builtin.id)}
    assert by_code["2"].entry_type == "direct"
    assert by_code["21"].entry_type == "reserves"
    assert by_code[typed.code].entry_type == "indirect"
    assert by_code[unassigned.code].entry_type is None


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


def test_reorder_and_relevel_persist_across_reopen(tmp_path):
    db = tmp_path / "reorder.db"
    s1 = Storage(db)
    t = s1.create_template("T")
    a = s1.add_entry(t.id, "A")
    b = s1.add_entry(t.id, "B")
    s1.move_entry(b.id, -1)  # order: B, A
    s1.indent_entry(a.id)    # A becomes child of B
    s1.close()

    s2 = Storage(db)
    try:
        entries = s2.entries_for_template(t.id)
        assert [e.code for e in entries] == ["B", "A"]
        assert [e.position for e in entries] == [0, 1]
        by_code = {e.code: e for e in entries}
        assert by_code["A"].parent_id == by_code["B"].id
    finally:
        s2.close()


def test_migration_backfills_positions_in_current_order(tmp_path):
    """A pre-position database gets dense positions in code-tree order."""
    import sqlite3

    db = tmp_path / "old_pos.db"
    conn = sqlite3.connect(db)
    conn.executescript(
        "CREATE TABLE cbs_templates (id INTEGER PRIMARY KEY AUTOINCREMENT,"
        " name TEXT NOT NULL UNIQUE, is_builtin BOOLEAN NOT NULL DEFAULT 0);"
        "CREATE TABLE cbs_entries (id INTEGER PRIMARY KEY AUTOINCREMENT,"
        " template_id INTEGER NOT NULL REFERENCES cbs_templates (id) ON DELETE CASCADE,"
        " code TEXT NOT NULL, description TEXT NOT NULL DEFAULT '',"
        " parent_id INTEGER REFERENCES cbs_entries (id),"
        " UNIQUE (template_id, code));"
        "INSERT INTO cbs_templates (name, is_builtin) VALUES ('T', 0);"
        "INSERT INTO cbs_entries (template_id, code, description) VALUES"
        " (1, 'B', ''), (1, 'A', ''), (1, 'C', '');"
    )
    conn.commit()
    conn.close()

    s = Storage(db)
    try:
        t = [t for t in s.list_templates() if t.name == "T"][0]
        entries = s.entries_for_template(t.id)
        assert [e.code for e in entries] == ["A", "B", "C"]
        assert [e.position for e in entries] == [0, 1, 2]
    finally:
        s.close()


def test_migration_from_pre_hierarchy_database(tmp_path):
    """A database whose cbs_entries lacks parent_id gets the column and the seed."""
    import sqlite3

    db = tmp_path / "old_cbs.db"
    conn = sqlite3.connect(db)
    conn.executescript(
        "CREATE TABLE projects (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL,"
        " created_at TEXT NOT NULL DEFAULT (datetime('now')),"
        " cbs_template_id INTEGER REFERENCES cbs_templates (id));"
        "CREATE TABLE line_items (id INTEGER PRIMARY KEY AUTOINCREMENT,"
        " project_id INTEGER NOT NULL REFERENCES projects (id) ON DELETE CASCADE,"
        " description TEXT NOT NULL, quantity REAL NOT NULL, unit_price REAL NOT NULL,"
        " cbs_code TEXT NOT NULL DEFAULT '');"
        "CREATE TABLE cbs_templates (id INTEGER PRIMARY KEY AUTOINCREMENT,"
        " name TEXT NOT NULL UNIQUE, is_builtin BOOLEAN NOT NULL DEFAULT 0);"
        "CREATE TABLE cbs_entries (id INTEGER PRIMARY KEY AUTOINCREMENT,"
        " template_id INTEGER NOT NULL REFERENCES cbs_templates (id) ON DELETE CASCADE,"
        " code TEXT NOT NULL, description TEXT NOT NULL DEFAULT '',"
        " UNIQUE (template_id, code));"
        "INSERT INTO cbs_templates (name, is_builtin) VALUES ('SIA BKP', 1);"
        "INSERT INTO cbs_entries (template_id, code, description) VALUES (1, '2', 'Building');"
        "INSERT INTO projects (name, cbs_template_id) VALUES ('Old', 1);"
        "INSERT INTO line_items (project_id, description, quantity, unit_price, cbs_code)"
        " VALUES (1, 'legacy', 2, 50.0, '2');"
    )
    conn.commit()
    conn.close()

    s = Storage(db)
    try:
        builtin = s.list_templates()[0]
        entries = s.entries_for_template(builtin.id)
        assert len(entries) == 917
        by_code = {e.code: e for e in entries}
        # the old English label was refreshed to the official seed title
        assert by_code["2"].description == "Gebäude"
        assert by_code["21"].parent_id == by_code["2"].id
        p = s.list_projects()[0]
        assert p.name == "Old"
        assert s.line_items_for_project(p.id)[0].cbs_code == "2"
        assert s.project_total(p.id) == 100.0
    finally:
        s.close()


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


@pytest.mark.slow
def test_entry_type_survives_reopen(tmp_path):
    db = tmp_path / "entry-type.db"
    first = Storage(db)
    template = first.create_template("Typed")
    entry = first.add_entry(template.id, "A", entry_type="reserves")
    first.close()

    reopened = Storage(db)
    try:
        template = next(t for t in reopened.list_templates() if t.name == "Typed")
        persisted = reopened.entries_for_template(template.id)[0]
        assert persisted.id == entry.id
        assert persisted.entry_type == "reserves"
    finally:
        reopened.close()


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


@pytest.mark.slow
def test_cbs_persistence_across_reopen(tmp_path):
    db = tmp_path / "cbs.db"
    s1 = Storage(db)
    t = s1.create_template("Mine")
    s1.add_entry(t.id, "A1", "Site work")
    p = s1.create_project("Demo", cbs_template_id=t.id)
    s1.add_line_item(p.id, "x", 2, 10.0, "A1")
    s1.close()

    s2 = Storage(db)
    try:
        t2 = [t for t in s2.list_templates() if t.name == "Mine"][0]
        assert [e.code for e in s2.entries_for_template(t2.id)] == ["A1"]
        p2 = s2.get_project(p.id)
        assert p2.cbs_template_id == t2.id
        assert s2.line_items_for_project(p2.id)[0].cbs_code == "A1"
    finally:
        s2.close()


def test_migration_from_pre_cbs_database(tmp_path):
    import sqlite3

    db = tmp_path / "old.db"
    conn = sqlite3.connect(db)
    conn.executescript(
        "CREATE TABLE projects (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL,"
        " created_at TEXT NOT NULL DEFAULT (datetime('now')));"
        "CREATE TABLE line_items (id INTEGER PRIMARY KEY AUTOINCREMENT,"
        " project_id INTEGER NOT NULL REFERENCES projects (id) ON DELETE CASCADE,"
        " description TEXT NOT NULL, quantity REAL NOT NULL, unit_price REAL NOT NULL);"
        "INSERT INTO projects (name) VALUES ('Old');"
        "INSERT INTO line_items (project_id, description, quantity, unit_price)"
        " VALUES (1, 'legacy', 2, 50.0);"
    )
    conn.commit()
    conn.close()

    s = Storage(db)
    try:
        builtin = s.list_templates()[0]
        assert builtin.is_builtin
        p = s.list_projects()[0]
        assert p.name == "Old"
        assert p.cbs_template_id == builtin.id
        items = s.line_items_for_project(p.id)
        assert items[0].description == "legacy"
        assert items[0].cbs_code == ""
        assert s.project_total(p.id) == 100.0
        with pytest.raises(ValidationError):
            s.add_line_item(p.id, "new", 1, 1.0, "")
        s.add_line_item(p.id, "new", 1, 1.0, "011")
        assert len(s.line_items_for_project(p.id)) == 2
    finally:
        s.close()


def test_german_storage_messages(storage):
    """Storage error messages are translated to German."""
    from pinke.i18n import GERMAN, set_language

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


# -- folders ------------------------------------------------------------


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


# -- template folders and template fields ---------------------------------


def test_template_folder_kinds_are_separate_hierarchies(storage):
    """Project and template folders share the table but stay separate trees."""
    pf = storage.create_folder("Proj folder")  # kind "project" by default
    tf = storage.create_folder("Tmpl folder", kind="template")
    assert pf.kind == "project" and tf.kind == "template"
    assert [f.name for f in storage.list_folders("project")] == ["Proj folder"]
    assert [f.name for f in storage.list_folders("template")] == ["Tmpl folder"]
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
    assert [f.name for f in storage.list_folders("template")] == ["A"]
    assert storage.get_template(t.id).folder_id == root.id
    storage.delete_folder(root.id)  # top-level deletion moves templates to None
    assert storage.list_folders("template") == []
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


def test_builtin_template_has_description_and_top_level(storage):
    builtin = [t for t in storage.list_templates() if t.is_builtin][0]
    assert builtin.description  # the seed description is non-empty
    assert builtin.folder_id is None
    assert builtin.position is not None


def test_migration_adds_template_folder_columns(tmp_path):
    """An old database gains folders.kind and the cbs_templates columns."""
    import sqlite3

    db = tmp_path / "old.db"
    conn = sqlite3.connect(db)
    conn.executescript(
        "CREATE TABLE folders (id INTEGER PRIMARY KEY AUTOINCREMENT,"
        " name TEXT NOT NULL, description TEXT NOT NULL DEFAULT '',"
        " parent_id INTEGER REFERENCES folders (id), position INTEGER);"
        "CREATE TABLE cbs_templates (id INTEGER PRIMARY KEY AUTOINCREMENT,"
        " name TEXT NOT NULL UNIQUE, is_builtin BOOLEAN NOT NULL DEFAULT 0);"
        "INSERT INTO folders (name, description) VALUES ('Old folder', 'd');"
        "INSERT INTO cbs_templates (name, is_builtin) VALUES ('SIA BKP', 1);"
    )
    conn.commit()
    conn.close()

    s = Storage(db)
    try:
        folder = s.list_folders("project")[0]
        assert folder.kind == "project"  # existing folders become project folders
        assert s.list_folders("template") == []
        builtin = s.list_templates()[0]
        assert builtin.description  # backfilled with the built-in seed description
        assert builtin.folder_id is None
        assert builtin.position is not None  # dense positions backfilled on startup
        # template folders work right away on the migrated database
        tf = s.create_folder("TF", kind="template")
        t = s.create_template("T", "desc", folder_id=tf.id)
        assert t.folder_id == tf.id
    finally:
        s.close()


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


def test_item_positions_backfill_on_startup(tmp_path):
    """Startup assigns dense positions where a group has NULL positions.

    Positioned rows keep their relative order and come first; rows without
    a position append in name order. The creation order here is
    deliberately not name order, so the backfill is observable.
    """
    import sqlite3

    db = tmp_path / "backfill.db"
    s = Storage(db)
    try:
        s.create_folder("B")
        s.create_folder("A")
        s.create_folder("C")
        s.create_project("Y")
        s.create_project("X")
    finally:
        s.close()
    conn = sqlite3.connect(db)
    conn.execute("UPDATE folders SET position = NULL WHERE name IN ('B', 'C')")
    conn.execute("UPDATE folders SET position = 5 WHERE name = 'A'")
    conn.execute("UPDATE projects SET position = NULL")
    conn.commit()
    conn.close()

    s = Storage(db)
    try:
        folders = {f.name: f.position for f in s.list_folders()}
        assert folders == {"A": 0, "B": 1, "C": 2}
        projects = {p.name: p.position for p in s.list_projects()}
        assert projects == {"X": 0, "Y": 1}
    finally:
        s.close()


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


def test_currencies_are_seeded_on_first_start(storage):
    """A fresh database starts with CHF, EUR, and USD."""
    currencies = {c.code: c for c in storage.list_currencies()}
    assert set(currencies) == {"CHF", "EUR", "USD"}
    assert currencies["CHF"].symbol == ""
    assert currencies["CHF"].symbol_position == "suffix"
    assert currencies["EUR"].symbol == "€"
    assert currencies["EUR"].symbol_position == "suffix"
    assert currencies["USD"].symbol == "$"
    assert currencies["USD"].symbol_position == "prefix"


def test_new_projects_default_to_chf(storage):
    """A project created without a currency gets the default CHF."""
    project = storage.create_project("Demo")
    assert project.currency_code == "CHF"
    assert storage.default_currency_code() == "CHF"


def test_project_currency_can_be_set_and_changed(storage):
    """Projects store an explicit currency; update with None keeps it."""
    project = storage.create_project("Demo", currency_code="USD")
    assert project.currency_code == "USD"
    updated = storage.update_project(project.id, "Demo", project.cbs_template_id)
    assert updated.currency_code == "USD"  # None leaves it unchanged
    updated = storage.update_project(
        project.id, "Demo", project.cbs_template_id, currency_code="EUR"
    )
    assert updated.currency_code == "EUR"


def test_project_currency_must_exist(storage):
    """Creating or updating with an unknown currency code is rejected."""
    with pytest.raises(ValidationError):
        storage.create_project("Demo", currency_code="XXX")
    project = storage.create_project("Demo")
    with pytest.raises(ValidationError):
        storage.update_project(
            project.id, "Demo", project.cbs_template_id, currency_code="XXX"
        )


def test_currency_crud(storage):
    """Currencies can be created, read, updated, and deleted."""
    created = storage.create_currency("GBP", "£", "prefix")
    assert created.code == "GBP"
    assert storage.get_currency("GBP").symbol == "£"
    updated = storage.update_currency("GBP", "£", "suffix")
    assert updated.symbol_position == "suffix"
    storage.delete_currency("GBP")
    assert storage.get_currency("GBP") is None
    storage.delete_currency("GBP")  # deleting a missing currency is a no-op


def test_currency_code_must_be_unique_and_well_formed(storage):
    """Duplicate and malformed currency codes are rejected."""
    with pytest.raises(ValidationError):
        storage.create_currency("CHF")
    with pytest.raises(ValidationError):
        storage.create_currency("CH")
    with pytest.raises(ValidationError):
        storage.create_currency("GBP", "£", "middle")


def test_currency_in_use_cannot_be_deleted(storage):
    """Deleting a currency that projects use is rejected."""
    storage.create_project("Demo", currency_code="EUR")
    with pytest.raises(ValidationError):
        storage.delete_currency("EUR")
    assert storage.get_currency("EUR") is not None


def test_copied_projects_keep_their_currency(storage):
    """Copy and duplicate carry the project's primary currency over."""
    folder = storage.create_folder("F")
    project = storage.create_project("Demo", folder_id=folder.id, currency_code="USD")
    clone = storage.copy_project(project.id, None)
    assert clone.currency_code == "USD"
    folder_clone = storage.copy_folder(folder.id, None)
    copied = [p for p in storage.list_projects() if p.folder_id == folder_clone.id]
    assert [p.currency_code for p in copied] == ["USD"]


def test_project_currency_is_backfilled_on_startup(tmp_path):
    """Projects without a currency get the default when the DB is reopened."""
    import sqlite3

    db = tmp_path / "backfill_currency.db"
    s = Storage(db)
    try:
        project = s.create_project("Demo")
    finally:
        s.close()
    conn = sqlite3.connect(db)
    conn.execute("UPDATE projects SET currency_code = NULL")
    conn.commit()
    conn.close()

    s = Storage(db)
    try:
        assert s.get_project(project.id).currency_code == "CHF"
    finally:
        s.close()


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


# -- line-item currencies and exchange rates ------------------------------


def test_line_item_currency_defaults_to_project_currency(storage):
    """A line item without an explicit currency gets the project's currency."""
    p = storage.create_project("Demo")  # default CHF
    item = storage.add_line_item(p.id, "a", 2, 50.0, "011")
    assert item.currency_code == "CHF"
    assert item.total_default == 100.0
    assert storage.exchange_rates_for_project(p.id) == []
    # explicit currency equal to the project currency needs no rate row either
    item2 = storage.add_line_item(p.id, "b", 1, 10.0, "012", currency_code="CHF")
    assert item2.currency_code == "CHF"
    assert item2.total_default == 10.0
    assert storage.exchange_rates_for_project(p.id) == []


def test_foreign_currency_creates_rate_row_and_converts(storage):
    """A foreign-currency item creates a 1.0/1.0 rate row; costs use the buy price."""
    p = storage.create_project("Demo")
    item = storage.add_line_item(p.id, "a", 1, 100.0, "011", currency_code="EUR")
    assert item.currency_code == "EUR"
    assert item.total_default == 100.0  # rate 1.0 initially
    rates = storage.exchange_rates_for_project(p.id)
    assert [(r.currency_code, r.buy_price, r.sell_price) for r in rates] == [("EUR", 1.0, 1.0)]

    storage.set_exchange_rate(p.id, "EUR", 1.10, 1.05)
    item = storage.line_items_for_project(p.id)[0]
    assert item.total_default == pytest.approx(110.0)  # cost: amount x buy price
    assert storage.project_total(p.id) == pytest.approx(110.0)


def test_credit_uses_sell_price(storage):
    """A negative line total (Gutschrift) converts with the sell price."""
    p = storage.create_project("Demo")
    storage.add_line_item(p.id, "cost", 1, 100.0, "011", currency_code="EUR")
    credit = storage.add_line_item(p.id, "credit", 1, -100.0, "012", currency_code="EUR")
    storage.set_exchange_rate(p.id, "EUR", 1.10, 1.05)
    items = {i.description: i for i in storage.line_items_for_project(p.id)}
    assert items["cost"].total_default == pytest.approx(110.0)  # buy price
    assert items["credit"].total_default == pytest.approx(-105.0)  # sell price
    assert storage.project_total(p.id) == pytest.approx(5.0)


def test_set_exchange_rate_validation(storage):
    """Rate edits reject unknown/primary/unused currencies and non-positive prices."""
    p = storage.create_project("Demo")
    storage.add_line_item(p.id, "a", 1, 10.0, "011", currency_code="EUR")
    with pytest.raises(ValidationError):
        storage.set_exchange_rate(9999, "EUR", 1.1, 1.1)
    with pytest.raises(ValidationError):
        storage.set_exchange_rate(p.id, "XXX", 1.1, 1.1)  # not configured
    with pytest.raises(ValidationError):
        storage.set_exchange_rate(p.id, "CHF", 1.1, 1.1)  # the primary currency
    with pytest.raises(ValidationError):
        storage.set_exchange_rate(p.id, "USD", 1.1, 1.1)  # not used by items
    with pytest.raises(ValidationError):
        storage.set_exchange_rate(p.id, "EUR", 0, 1.0)
    with pytest.raises(ValidationError):
        storage.set_exchange_rate(p.id, "EUR", 1.0, -1.0)
    # unchanged after all rejections
    assert storage.exchange_rates_for_project(p.id)[0].buy_price == 1.0


def test_rate_row_pruned_when_currency_no_longer_used(storage):
    """The table holds only currencies the project's line items use."""
    p = storage.create_project("Demo")
    item = storage.add_line_item(p.id, "a", 1, 10.0, "011", currency_code="EUR")
    assert [r.currency_code for r in storage.exchange_rates_for_project(p.id)] == ["EUR"]
    # switching the item back to the primary currency removes the row
    storage.update_line_item(item.id, "a", 1, 10.0, "011", currency_code="CHF")
    assert storage.exchange_rates_for_project(p.id) == []
    # deleting the last foreign item removes the row as well
    item2 = storage.add_line_item(p.id, "b", 1, 5.0, "012", currency_code="USD")
    assert [r.currency_code for r in storage.exchange_rates_for_project(p.id)] == ["USD"]
    storage.delete_line_item(item2.id)
    assert storage.exchange_rates_for_project(p.id) == []


def test_default_currency_change_converts_rates_and_totals(storage):
    """Changing the primary currency converts the table and all totals."""
    p = storage.create_project("Demo")  # CHF
    chf_item = storage.add_line_item(p.id, "chf", 1, 100.0, "011")  # CHF
    eur_item = storage.add_line_item(p.id, "eur", 1, 100.0, "012", currency_code="EUR")
    storage.set_exchange_rate(p.id, "EUR", 1.10, 1.05)
    assert storage.project_total(p.id) == pytest.approx(210.0)  # 100 CHF + 100 EUR x 1.10

    storage.update_project(p.id, "Demo", p.cbs_template_id, currency_code="EUR")
    project = storage.get_project(p.id)
    assert project.currency_code == "EUR"
    rates = {r.currency_code: r for r in storage.exchange_rates_for_project(p.id)}
    # the EUR row is gone (now the primary currency); CHF gained 1/1.10 and 1/1.05
    assert set(rates) == {"CHF"}
    assert rates["CHF"].buy_price == pytest.approx(1.0 / 1.10)
    assert rates["CHF"].sell_price == pytest.approx(1.0 / 1.05)
    items = {i.description: i for i in storage.line_items_for_project(p.id)}
    assert items["eur"].total_default == 100.0  # now in the primary currency
    assert items["chf"].total_default == pytest.approx(100.0 / 1.10)
    assert storage.project_total(p.id) == pytest.approx(100.0 + 100.0 / 1.10)


def test_delete_currency_rejects_line_item_and_rate_usage(storage):
    """A currency used by a line item or a rate row cannot be deleted."""
    p = storage.create_project("Demo")
    storage.add_line_item(p.id, "a", 1, 10.0, "011", currency_code="EUR")
    with pytest.raises(ValidationError, match="cannot be deleted"):
        storage.delete_currency("EUR")
    assert storage.get_currency("EUR") is not None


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


def test_migration_from_pre_line_item_currency_database(tmp_path):
    """Old line_items gain currency_code/total_default; the rate table is created."""
    import sqlite3

    db = tmp_path / "old_items.db"
    conn = sqlite3.connect(db)
    conn.executescript(
        "CREATE TABLE currencies (id INTEGER PRIMARY KEY AUTOINCREMENT,"
        " code TEXT NOT NULL UNIQUE, symbol TEXT NOT NULL DEFAULT '',"
        " symbol_position TEXT NOT NULL DEFAULT 'suffix');"
        "INSERT INTO currencies (code) VALUES ('CHF'), ('EUR'), ('USD');"
        "CREATE TABLE projects (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL,"
        " created_at TEXT NOT NULL DEFAULT (datetime('now')),"
        " cbs_template_id INTEGER, sponsor TEXT NOT NULL DEFAULT '',"
        " project_manager TEXT NOT NULL DEFAULT '', location TEXT NOT NULL DEFAULT '',"
        " description TEXT NOT NULL DEFAULT '', folder_id INTEGER,"
        " position INTEGER, currency_code TEXT);"
        "CREATE TABLE cbs_templates (id INTEGER PRIMARY KEY AUTOINCREMENT,"
        " name TEXT NOT NULL UNIQUE, is_builtin BOOLEAN NOT NULL DEFAULT 0);"
        "CREATE TABLE line_items (id INTEGER PRIMARY KEY AUTOINCREMENT,"
        " project_id INTEGER NOT NULL, description TEXT NOT NULL,"
        " quantity REAL NOT NULL, unit_price REAL NOT NULL,"
        " cbs_code TEXT NOT NULL DEFAULT '');"
        "INSERT INTO cbs_templates (name, is_builtin) VALUES ('SIA BKP', 1);"
        "INSERT INTO projects (name, cbs_template_id, currency_code) VALUES ('Old', 1, 'CHF');"
        "INSERT INTO line_items (project_id, description, quantity, unit_price, cbs_code)"
        " VALUES (1, 'a', 2, 50.0, '011');"
    )
    conn.commit()
    conn.close()

    s = Storage(db)
    try:
        item = s.line_items_for_project(1)[0]
        assert item.currency_code == "CHF"  # backfilled with the project currency
        assert item.total_default == 100.0  # backfilled with the raw total
        assert s.exchange_rates_for_project(1) == []
        assert s.project_total(1) == 100.0
    finally:
        s.close()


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


# -- units of measure -------------------------------------------------------


def test_units_are_seeded_on_first_start(storage):
    """A fresh database starts with the six built-in units of measure."""
    units = {u.code: u for u in storage.list_units()}
    assert set(units) == {"h", "pc", "m3", "m2", "m", "kg"}
    assert units["h"].label == "Work hours"
    assert units["pc"].label == "Pieces"
    assert units["m3"].label == "Volume"
    assert units["m2"].label == "Area"
    assert units["m"].label == "Length"
    assert units["kg"].label == "Mass"


def test_unit_crud(storage):
    """Units of measure can be created, read, updated, and deleted."""
    created = storage.create_unit("l", "Liters")
    assert created.code == "l"
    assert storage.get_unit("l").label == "Liters"
    updated = storage.update_unit("l", "Liter")
    assert updated.label == "Liter"
    assert updated.code == "l"  # the code is immutable via update
    assert storage.update_unit("l", "x") is not None
    assert storage.update_unit("nope", "x") is None  # missing unit
    storage.delete_unit("l")
    assert storage.get_unit("l") is None
    storage.delete_unit("l")  # deleting a missing unit is a no-op


def test_unit_code_must_be_unique_and_well_formed(storage):
    """Duplicate, empty, and overlong unit codes are rejected."""
    with pytest.raises(ValidationError):
        storage.create_unit("h")  # duplicate of the seeded unit
    with pytest.raises(ValidationError):
        storage.create_unit("   ")
    with pytest.raises(ValidationError):
        storage.create_unit("x" * 17)


def test_unit_in_use_cannot_be_deleted(storage):
    """Deleting a unit that line items still reference is rejected."""
    p = storage.create_project("Demo")
    storage.add_line_item(p.id, "work", 8, 120.0, "011", unit_code="h")
    with pytest.raises(ValidationError):
        storage.delete_unit("h")
    assert storage.get_unit("h") is not None


def test_line_item_unit_code_add_update_keep_clear(storage):
    """A line item's unit code is set on add, kept on None, changed, and cleared."""
    p = storage.create_project("Demo")
    item = storage.add_line_item(p.id, "work", 8, 120.0, "011", unit_code="h")
    assert item.unit_code == "h"
    assert storage.line_items_for_project(p.id)[0].unit_code == "h"
    updated = storage.update_line_item(item.id, "work", 8, 120.0, "011")
    assert updated.unit_code == "h"  # None keeps the unit
    updated = storage.update_line_item(item.id, "work", 8, 120.0, "011", unit_code="pc")
    assert updated.unit_code == "pc"
    updated = storage.update_line_item(item.id, "work", 8, 120.0, "011", unit_code="")
    assert updated.unit_code is None  # empty string clears the unit


def test_line_item_without_unit_defaults_to_none(storage):
    p = storage.create_project("Demo")
    item = storage.add_line_item(p.id, "x", 1, 1.0, "011")
    assert item.unit_code is None


def test_line_item_unknown_unit_rejected(storage):
    """Assigning a unit code that is not configured fails validation."""
    p = storage.create_project("Demo")
    with pytest.raises(ValidationError):
        storage.add_line_item(p.id, "x", 1, 1.0, "011", unit_code="zzz")
    item = storage.add_line_item(p.id, "x", 1, 1.0, "011", unit_code="h")
    with pytest.raises(ValidationError):
        storage.update_line_item(item.id, "x", 1, 1.0, "011", unit_code="zzz")
    assert storage.line_items_for_project(p.id)[0].unit_code == "h"


def test_copy_project_copies_unit_code(storage):
    """Copying a project carries its line items' unit codes over."""
    p = storage.create_project("Demo")
    storage.add_line_item(p.id, "work", 8, 120.0, "011", unit_code="h")
    clone = storage.copy_project(p.id, None)
    assert [i.unit_code for i in storage.line_items_for_project(clone.id)] == ["h"]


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


def test_migration_from_pre_unit_of_measure_database(tmp_path):
    """A database without the units table and unit_code column gains both on startup."""
    import sqlite3

    db = tmp_path / "old_units.db"
    s = Storage(db)
    try:
        p = s.create_project("Demo")
        s.add_line_item(p.id, "work", 8, 120.0, "011", unit_code="h")
    finally:
        s.close()
    conn = sqlite3.connect(db)
    conn.execute("ALTER TABLE line_items DROP COLUMN unit_code")
    conn.execute("DROP TABLE units")
    conn.execute("DROP TABLE units_version")
    conn.commit()
    conn.close()

    s = Storage(db)
    try:
        assert {u.code for u in s.list_units()} == {"h", "pc", "m3", "m2", "m", "kg"}
        # the re-added column is empty: the legacy item has no unit
        assert s.line_items_for_project(p.id)[0].unit_code is None
    finally:
        s.close()


# -- optional use of the unit of measure (direct costs) ------------------------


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


def test_snapshot_restore_roundtrip_with_use_unit(storage):
    p = storage.create_project("Demo")
    item = storage.add_line_item(p.id, "a", 2, 50.0, "011", use_unit=False)
    before = storage.snapshot()
    storage.update_line_item(item.id, "a", 2, 50.0, "011", use_unit=True)
    assert storage.line_items_for_project(p.id)[0].use_unit is True
    storage.restore(before)
    assert storage.line_items_for_project(p.id)[0].use_unit is False


def test_migration_from_pre_use_unit_database(tmp_path):
    """A database without the use_unit column gains it with existing rows true."""
    import sqlite3

    db = tmp_path / "old_use_unit.db"
    s = Storage(db)
    try:
        p = s.create_project("Demo")
        item = s.add_line_item(p.id, "a", 2, 50.0, "011", use_unit=False)
    finally:
        s.close()
    conn = sqlite3.connect(db)
    conn.execute("ALTER TABLE line_items DROP COLUMN use_unit")
    conn.commit()
    conn.close()

    s = Storage(db)
    try:
        # the re-added NOT NULL column backfills existing rows to true
        assert s.line_items_for_project(p.id)[0].use_unit is True
    finally:
        s.close()


# -- created / last-modified timestamps ------------------------------------


def _patch_clock(monkeypatch):
    """Replace the storage UTC clock with a deterministic advancing one."""
    from datetime import datetime, timedelta, timezone

    state = {"now": datetime(2026, 1, 1, 10, 0, tzinfo=timezone.utc)}

    def fake_utcnow_iso():
        state["now"] += timedelta(seconds=1)
        return state["now"].isoformat()

    monkeypatch.setattr("pinke.storage._utcnow_iso", fake_utcnow_iso)
    return state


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


def test_migration_backfills_timestamps_on_legacy_database(tmp_path):
    """Old databases gain the timestamp columns: projects keep created_at as
    last_modified, templates get both backfilled."""
    db = tmp_path / "legacy.db"
    conn = sqlite3.connect(db)
    conn.executescript(
        "CREATE TABLE projects (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL,"
        " created_at TEXT NOT NULL, cbs_template_id INTEGER, sponsor TEXT NOT NULL DEFAULT '',"
        " project_manager TEXT NOT NULL DEFAULT '', location TEXT NOT NULL DEFAULT '',"
        " description TEXT NOT NULL DEFAULT '', folder_id INTEGER, position INTEGER,"
        " currency_code TEXT, uuid TEXT);"
        "CREATE TABLE cbs_templates (id INTEGER PRIMARY KEY AUTOINCREMENT,"
        " name TEXT NOT NULL UNIQUE, is_builtin BOOLEAN NOT NULL DEFAULT 0, uuid TEXT,"
        " description TEXT NOT NULL DEFAULT '', folder_id INTEGER, position INTEGER);"
        "INSERT INTO projects (name, created_at) VALUES ('Old', '2020-01-01 10:00:00');"
        "INSERT INTO cbs_templates (name, is_builtin) VALUES ('SIA BKP', 1);"
    )
    conn.commit()
    conn.close()

    s = Storage(db)
    try:
        p = s.list_projects()[0]
        assert p.created_at.year == 2020  # the known creation time is kept
        assert p.last_modified == p.created_at  # legacy rows: modified = created
        builtin = [t for t in s.list_templates() if t.is_builtin][0]
        assert builtin.created_at is not None
        assert builtin.last_modified is not None
        # new rows on the migrated database carry timestamps as usual
        t = s.create_template("New")
        assert t.created_at == t.last_modified
    finally:
        s.close()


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
