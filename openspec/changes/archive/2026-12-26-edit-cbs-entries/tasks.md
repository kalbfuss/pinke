# Tasks

## 1. Model layer: position-aware tree order

- [x] 1.1 Add `position: int | None = None` to `CbsEntry` and make `sort_entries_tree` in `src/pinke/cbs.py` sort siblings by `(position if set else +inf, code, id)` so unpositioned entries keep code order; verify with new tests in `tests/test_cbs.py` via `env -u LD_LIBRARY_PATH .venv/bin/python -m pytest tests/test_cbs.py`

## 2. Storage: position column, backfill, structural operations

- [x] 2.1 Add `position` (nullable Integer) to `CbsEntryRow` in `src/pinke/storage.py`, implement `_backfill_positions()` (called in `__init__` after `_migrate` and seed sync: fill NULL positions per template in current tree order), make `add_entry` append at `max(position)+1`, and carry `position` through `_to_entry`; verify with a migration test (pre-position database gets dense positions in old order) and storage tests via `env -u LD_LIBRARY_PATH .venv/bin/python -m pytest tests/test_storage.py`
- [x] 2.2 Implement `move_entry(entry_id, direction)` (swap with neighbor in sibling group, no-op at edges), `indent_entry(entry_id)` (last child of previous sibling, no-op if first), `outdent_entry(entry_id)` (sibling after former parent, no-op if top level) with `require_entry_parent` validation and `_renumber_positions(template_id)` after each change; verify move/indent/outdent, edge no-ops, persistence across reopen, and cycle safety with new tests in `tests/test_storage.py` via `env -u LD_LIBRARY_PATH .venv/bin/python -m pytest tests/test_storage.py`

## 3. Views: entry editor in the CBS view

- [x] 3.1 In `CbsEntriesScreen` (`src/pinke/app.py`): add per-row buttons Edit / Up / Down / In / Out / Delete; Edit loads code, description, and parent into the form and switches the add button to save mode (`update_entry`); add inserts via the parent picker as before; Up/Down/In/Out call the new storage methods and refresh; verify with new tests in `tests/test_app.py` via `env -u LD_LIBRARY_PATH .venv/bin/python -m pytest tests/test_app.py`

## 4. Integration check

- [x] 4.1 Run the full suite `env -u LD_LIBRARY_PATH .venv/bin/python -m pytest` and confirm all tests pass, including the new editor, ordering, migration, and UI tests

## Workflow follow-up

- After implementation and review, sync the delta specs into the main specs (`openspec sync specs`) and archive the change (`openspec archive change edit-cbs-entries`).
