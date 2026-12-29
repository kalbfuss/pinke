"""Tests for database migrations, backfills, and persistence across restarts."""
import sqlite3

import pytest
import sqlalchemy as sa

from pinke.storage import Storage
from pinke.validation import ValidationError
from ui_helpers import (
    execute_sql,
    fetch_sql_row,
    fetch_sql_rows,
    fresh_storage,
    migrated_storage,
    seeded_db_copy,
)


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


def test_subproject_positions_backfilled_on_reopen(storage):
    """Rows without a position get dense positions in creation order on startup."""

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


def test_phase_positions_backfilled_on_reopen(storage):
    """Rows without a position get dense positions in creation order on startup."""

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


def test_persistence_across_reopen(tmp_path):
    db = tmp_path / "data.db"
    s1 = fresh_storage(db)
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
    """A database whose cbs_entries lacks parent_id gets the column (no seed sync)."""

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
        # startup no longer syncs the bundled seed: the legacy entry stays as stored
        assert len(entries) == 1
        assert entries[0].description == "Building"
        assert entries[0].parent_id is None
        p = s.list_projects()[0]
        assert p.name == "Old"
        assert s.line_items_for_project(p.id)[0].cbs_code == "2"
        assert s.project_total(p.id) == 100.0
    finally:
        s.close()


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
        # a non-empty database gets no built-in template on startup anymore
        assert s.list_templates() == []
        p = s.list_projects()[0]
        assert p.name == "Old"
        assert p.cbs_template_id is None
        items = s.line_items_for_project(p.id)
        assert items[0].description == "legacy"
        assert items[0].cbs_code == ""
        assert s.project_total(p.id) == 100.0
        with pytest.raises(ValidationError):
            s.add_line_item(p.id, "new", 1, 1.0, "011")
    finally:
        s.close()


def test_migration_adds_template_folder_columns(tmp_path):
    """An old database gains folders.kind and the cbs_templates columns."""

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
        assert builtin.description == ""  # no startup seed sync on legacy databases
        assert builtin.folder_id is None
        assert builtin.position is not None  # dense positions backfilled on startup
        # template folders work right away on the migrated database
        tf = s.create_folder("TF", kind="template")
        t = s.create_template("T", "desc", folder_id=tf.id)
        assert t.folder_id == tf.id
    finally:
        s.close()


def test_item_positions_backfill_on_startup(tmp_path):
    """Startup assigns dense positions where a group has NULL positions.

    Positioned rows keep their relative order and come first; rows without
    a position append in name order. The creation order here is
    deliberately not name order, so the backfill is observable.
    """

    db = tmp_path / "backfill.db"
    s = fresh_storage(db)
    try:
        s.create_folder("B")
        s.create_folder("A")
        s.create_folder("C")
        s.create_project("Y")
        s.create_project("X")
    finally:
        s.close()
    conn = sqlite3.connect(db)
    conn.execute("UPDATE folders SET position = NULL WHERE name IN ('B', 'C', 'Examples')")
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


def test_project_currency_is_backfilled_on_startup(tmp_path):
    """Projects without a currency get the default when the DB is reopened."""

    db = tmp_path / "backfill_currency.db"
    s = fresh_storage(db)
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


def test_migration_from_pre_line_item_currency_database(tmp_path):
    """Old line_items gain currency_code/total_default; the rate table is created."""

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


def test_migration_from_pre_unit_of_measure_database(tmp_path):
    """A database without the units table and unit_code column gains both on startup."""

    db = tmp_path / "old_units.db"
    s = fresh_storage(db)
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


def test_migration_from_pre_use_unit_database(tmp_path):
    """A database without the use_unit column gains it with existing rows true."""

    db = tmp_path / "old_use_unit.db"
    s = fresh_storage(db)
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


