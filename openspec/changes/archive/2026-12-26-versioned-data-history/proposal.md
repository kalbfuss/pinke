# Proposal: versioned-data-history

## Why

All estimate data currently lives only in its current state: once a project,
line item, or CBS entry is changed or deleted, the previous value is gone.
Users need a trustworthy audit trail of how their estimates evolved — every
change versioned, including deletions.

## What Changes

- All four data entities (projects, line items, CBS templates, CBS entries)
  become versioned via `sqlalchemy-history`: every insert, update, and
  delete is recorded in per-entity history tables (`*_version`) with one
  `transaction` row per committed change set.
- History tables are created automatically on startup for both new and
  existing databases; existing rows simply start their history from the
  moment versioning is introduced (no backfill of past states).
- The entry-reparenting done when deleting a CBS entry is rewritten from a
  Core bulk update to ORM attribute changes so it is versioned too.
- No UI for browsing or restoring history in this change; the data level
  only.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `sqlite-persistence`: new requirements for automatic history-table
  creation and for versioning every data change including deletions.

## Impact

- `pyproject.toml`: new dependencies `sqlalchemy-history` and `greenlet`
  (import-time requirement of the library).
- `src/pinke/storage.py`: `make_versioned(user_cls=None)` before the model
  classes, `__versioned__` on all four row classes, `configure_mappers()`
  before `create_all` so history tables are created, ORM-based reparenting
  in `delete_entry`.
- `tests/test_storage.py` (or a new `tests/test_versioning.py`): history
  rows for insert/update/delete per entity, no spurious versions on
  restart, history tables added to an existing database.
- Database schema: new `transaction` and `*_version` tables (additive, no
  changes to existing tables).
