# Tasks

## 1. Versioning foundation

- [x] 1.1 Add `sqlalchemy-history` and `greenlet` to `pyproject.toml` dependencies and install them; call `make_versioned(user_cls=None)` at the top of `src/pinke/storage.py` before the model classes and add `__versioned__ = {}` to all four row classes; verify the package imports and the app modules still import cleanly.
- [x] 1.2 Call `configure_mappers()` in `Storage.__init__` before `Base.metadata.create_all` so the history tables are created; verify with a new `tests/test_versioning.py` that a fresh database contains the `transaction` table and one `*_version` table per entity.

## 2. Versioned writes

- [x] 2.1 Verify with tests in `tests/test_versioning.py` that creating, updating, and deleting each entity (project, line item, template, CBS entry) writes history rows linked to transaction entries, and that an update keeps the previous version retrievable.
- [x] 2.2 Rewrite the child-reparenting in `Storage.delete_entry` from the Core bulk update to ORM attribute assignment; verify with a test that deleting a parent entry versions the children's reparenting.
- [x] 2.3 Verify with tests that reopening a database (built-in template re-sync) creates no new history rows for unchanged data, and that a database created before versioning gains the history tables on open without losing existing data.

## 3. Integration check

- [x] 3.1 Run the full suite with `env -u LD_LIBRARY_PATH .venv/bin/python -m pytest` and confirm all tests pass; run `openspec validate versioned-data-history --strict` and confirm it is valid.

## Workflow follow-up

- Commit the implementation in one git commit referencing the change name (e.g. `feat: versioned-data-history ...`).
- Sync the delta spec into the main `sqlite-persistence` spec with `openspec-sync-specs` and archive the change with `openspec-archive-change`.
