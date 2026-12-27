# Tasks

## 1. Model + storage: position column, delete/reorder

- [x] 1.1 `models.py`: `Subproject.position`.
- [x] 1.2 `storage.py`: `SubprojectRow.position`, `_backfill_subproject_positions`, create appends position, `list_subprojects` ordered, `delete_subproject`, `reorder_subprojects`, `_to_subproject`.
- [x] 1.3 `undo.py`: register `delete_subproject`, `reorder_subprojects`.

## 2. UI: panel section with 2-column dnd tree + buttons, dialog, save-first

- [x] 2.1 `panels.py`: subprojects section in `ProjectEditorPanel` (No./Name tree, InternalMove, Add/Delete buttons, pending order, refresh/show/hide/retranslate); remove `SubprojectEditorPanel`.
- [x] 2.2 `dialogs.py`: `SubprojectDialog` (Name + Description, OK/Cancel, validation).
- [x] 2.3 `overview.py`: remove pane + side panel; wire Add (dialog) / Delete (confirm) buttons; `_save_panel` persists pending subproject order first.
- [x] 2.4 `app.py`: remove the overview "Add subproject" toolbar action.
- [x] 2.5 i18n: 4 new msgids + German + pybabel compile.

## 3. Tests

- [x] 3.1 `test_storage.py`: positions, delete renumber, reorder + validation, backfill.
- [x] 3.2 `test_versioning.py` / `test_undo.py`: reorder + delete versioned/undoable.
- [x] 3.3 `test_dialogs.py`: `SubprojectDialog` save + validation.
- [x] 3.4 `test_overview.py`: rewrite subproject UI tests (dialog create, delete, drag reorder + Save-first, hidden in create mode, German).
- [x] 3.5 `test_main_window.py`: toolbar lists lose the action.
- [x] 3.6 Run touched modules, then the full suite.

## 4. Specs, archive, commit

- [x] 4.1 Sync MODIFIED deltas (project-management, sqlite-persistence), validate, archive, one commit.
