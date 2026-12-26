# Design

## Context

`src/pinke/storage.py` defines four declarative row classes (`ProjectRow`,
`LineItemRow`, `CbsTemplateRow`, `CbsEntryRow`) on one `Base`, opens the
SQLite database with `Base.metadata.create_all(checkfirst=True)` plus an
additive `_migrate()`, and does all writes through one SQLAlchemy `Session`.
One write bypasses the ORM: `delete_entry` reparents children with a Core
`update(CbsEntryRow)...` execute. The app has no user concept.

`sqlalchemy-history` (the maintained SQLAlchemy-Continuum fork) versions
ORM-mapped classes that carry a `__versioned__` attribute: it builds a
`*_version` history table per class plus a `transaction` table into the
same declarative base/metadata, and tracks inserts, updates, and deletes
via mapper and session events. Verified against the installed 2.2.1:

- `make_versioned()` attaches `instrument_class` / `after_configured`
  mapper listeners, so it must run **before** the model classes are
  defined, and the history models are only built into the metadata when
  mappers are configured (`configure_mappers()`).
- `user_cls` defaults to `"User"` and raises without such a class, so it
  must be passed as `None`.
- Core bulk updates bypass versioning (only ORM after_insert/update/delete
  events are tracked); Core inserts/deletes on unmapped tables are tracked
  for association tables only.
- The default history table name is `transaction`, which SQLAlchemy quotes
  automatically on SQLite (verified); the default per-entity suffix is
  `_version` with the `validity` strategy.
- The library imports `sqlalchemy.ext.asyncio` at module import, which
  requires `greenlet` — an undeclared dependency that must be added
  explicitly.

## Goals / Non-Goals

**Goals:**
- Every ORM write to the four data entities is versioned, deletes included.
- History tables appear automatically on new and existing databases.
- No behavior change for users; no history UI in this change.

**Non-Goals:**
- No backfill of history for data written before versioning existed.
- No UI to browse, compare, or restore versions.
- No versioning of the QSettings preferences (not database data).

## Decisions

### 1. `make_versioned(user_cls=None)` at the top of `storage.py`
Called at module import, before the row class definitions, so the
instrumentation listener collects all four classes. `user_cls=None`
because pinke has no user model. The call patches `Mapper` and `Session`
globally — intended: all data access in the app goes through this storage
module.

### 2. `__versioned__ = {}` on all four row classes, subquery strategy
The library's opt-in marker. Options: `user_cls=None` (see decision 1) and
`strategy="subquery"` instead of the default `validity` strategy. Measured
on the 917-entry built-in seed load: the validity strategy maintains
`end_transaction_id` with a subquery per version row (1.34 s per seed
commit, quadratic behavior), while the subquery strategy appends one
history row per change without per-row maintenance (0.14 s). With the
subquery strategy the current version of a row is the one not superseded
by a later transaction, determined by subquery at read time; the audit
trail (one row per change, operation type, transaction link) is identical.
Table names keep the defaults: `transaction` plus `<table>_version` per
entity.

### 3. `configure_mappers()` before `create_all` in `Storage.__init__`
History models are built into `Base.metadata` only when mappers are
configured; without this call, `create_all` would run before the history
tables exist in metadata and they would never be created. Idempotent and
cheap.

### 4. ORM reparenting in `delete_entry`
Replace the Core `update(CbsEntryRow).where(...)` execute with loading the
children via the ORM and assigning `parent_id = None`, so the reparenting
is tracked like any other update. Behavior stays identical (children
become top-level entries).

### 5. Dependencies
Add `sqlalchemy-history>=2.2` and `greenlet>=3` to `pyproject.toml`
(greenlet is an undeclared import-time requirement of the library).

## Risks / Trade-offs

- [Risk] History tables grow unboundedly over time → accepted for this
  app's data volumes; the library ships a `vacuum` utility if cleanup is
  ever needed.
- [Risk] Versioning slows writes → mitigated by the subquery strategy
  (fresh-database init measured at 0.74 s including the 917-entry seed
  load, vs 3.8 s with the validity strategy); the full test suite remains
  under two minutes.
- [Risk] Existing databases start with empty history for pre-existing rows
  → stated in the spec; no backfill possible (past states are unknown).
- [Trade-off] Every commit now also writes transaction/history rows —
  negligible for a single-user desktop app.
- [Risk] The global `Session` patch affects tests too → intended; the
  existing suite runs against temp databases and must stay green.

## Migration Plan

Additive only: on first start with the new version, `create_all` adds the
`transaction` and `*_version` tables to existing databases; no existing
table or row is modified. Rollback = removing the change; the extra tables
remain but are unused (dropping them is a manual step if ever desired).
