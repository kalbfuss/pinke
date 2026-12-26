# Tasks

## 1. BKP seed data module

- [x] 1.1 Create `src/pinke/bkp_seed.py` with `BKP_SEED_ENTRIES`: the full BKP hierarchy transcribed from https://edict.ch/de/bkp (accessed 2026-12-26) as `(code, title, parent_code)` tuples — 917 entries (7 chapters, 65 groups, 459 trades, 386 sub-positions), parents first; verify with `env -u LD_LIBRARY_PATH .venv/bin/python -m pytest tests/test_cbs.py` after updating it to assert the seed size, uniqueness of codes, and that every parent code exists

## 2. Model layer: hierarchy helpers

- [x] 2.1 Extend `CbsEntry` with `parent_id: int | None = None` in `src/pinke/cbs.py`, replace `SIA_BKP_ENTRIES` with the `bkp_seed` import, and add pure helpers `sort_entries_tree(entries)` (DFS, siblings by code then id) and `entry_depths(entries)` (id → depth); verify with new tests in `tests/test_cbs.py` via `env -u LD_LIBRARY_PATH .venv/bin/python -m pytest tests/test_cbs.py`

## 3. Shared validation

- [x] 3.1 Add `require_entry_parent(parent_id, template, self_id=None)` to `src/pinke/validation.py` (parent None or an entry of the same template; reject self and descendants/cycles); verify with new cases in `tests/test_validation.py` via `env -u LD_LIBRARY_PATH .venv/bin/python -m pytest tests/test_validation.py`

## 4. Storage: schema, migration, seed sync

- [x] 4.1 Add `parent_id` (nullable, self-referencing `cbs_entries.id`) to `CbsEntryRow` in `src/pinke/storage.py`; the existing additive `_migrate` picks the column up on old databases; verify with a migration test that opens a pre-hierarchy database and checks the column exists and entries are top-level
- [x] 4.2 Implement `_sync_builtin_template()` in `Storage.__init__` (after `_migrate`): insert missing seed entries into the built-in template, refresh title/`parent_id` of seed entries, keep extra entries, link parents in a second pass via a code→id map; verify fresh-database seeding (917 entries, spot-check `2`/`21`/`211`/`211.0` chain) and upgrade of an old database via `env -u LD_LIBRARY_PATH .venv/bin/python -m pytest tests/test_storage.py`

## 5. Storage: hierarchical entry CRUD

- [x] 5.1 Extend `add_entry`/`update_entry` with `parent_id` (validated via `require_entry_parent`), make `delete_entry` clear children's `parent_id`, and return `entries_for_template` in tree order via `sort_entries_tree`; verify hierarchy, cycle rejection, child promotion, and tree order with new tests in `tests/test_storage.py` via `env -u LD_LIBRARY_PATH .venv/bin/python -m pytest tests/test_storage.py`

## 6. Views: Kivy UI

- [x] 6.1 In `CbsEntriesScreen` (`src/pinke/app.py`): add a parent `Spinner` ("top level" plus all entries of the template) to the add-entry form, pass the chosen `parent_id` to `add_entry`, and render the entry list in tree order with depth indentation and left-aligned labels (`halign="left"` + `text_size` binding); verify with new tests in `tests/test_app.py` via `env -u LD_LIBRARY_PATH .venv/bin/python -m pytest tests/test_app.py`

## 7. Integration check

- [x] 7.1 Run the full suite `env -u LD_LIBRARY_PATH .venv/bin/python -m pytest` and confirm all tests pass, including the new hierarchy, seed, migration, and UI tests

## Workflow follow-up

- After implementation and review, sync the delta specs into the main specs (`openspec sync specs`) and archive the change (`openspec archive change hierarchical-bkp-cbs`).
