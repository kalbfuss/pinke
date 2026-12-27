# Tasks

## 1. Model and storage

- [x] 1.1 `src/pinke/models.py`: add `sponsor`, `project_manager`, `location`, `description` (all `str = ""`) to `Project`.
- [x] 1.2 `src/pinke/storage.py`: add the four columns to `ProjectRow` (nullable=False, server_default="", default=""); add `_to_project(row)` and use it in create/list/get; add `update_project(...)` with shared name validation; register `update_project` in `UndoableStorage.MUTATING_METHODS` (src/pinke/undo.py).

## 2. UI

- [x] 2.1 `src/pinke/app.py`: new `ProjectEditorPanel` (fields for name, CBS template, sponsor, project manager, location, short description; Save/Delete/Close buttons; error label; edit and create modes; `retranslate()`).
- [x] 2.2 `ProjectListScreen`: panel below the table, shown on row click/selection, Save creates or updates via storage, Delete shares the toolbar confirmation, Close hides; Add project opens the panel in create mode; `refresh()` hides the panel when its project vanished; remove the `ProjectDialog` import.
- [x] 2.3 `src/pinke/dialogs.py`: remove `ProjectDialog`.

## 3. i18n

- [x] 3.1 Add the new msgids with German translations and recompile the catalogs (pybabel extract/update/compile per AGENTS.md).

## 4. Tests

- [x] 4.1 `tests/test_storage.py`: create/update with all fields, persistence across reopen, migration of a pre-fields database (columns added empty, data preserved).
- [x] 4.2 `tests/test_app.py`: rewrite the two creation-flow tests against the panel; new tests for click-shows-panel, close, save-updates, empty-name error, create-with-all-fields, delete-from-panel, fields-not-in-table, German panel texts.
- [x] 4.3 `tests/test_dialogs.py`: remove the `ProjectDialog` tests and its assertions in the language test.
- [x] 4.4 Targeted tests for the touched modules, then exactly one full suite run (`env -u LD_LIBRARY_PATH .venv/bin/python -m pytest -q`).

## 5. Workflow

- [x] 5.1 Validate (`openspec validate --strict project-detail-view`), merge the MODIFIED deltas into the main specs (agent-driven), archive with `--skip-specs`, and make exactly one git commit at the end referencing the change name.
