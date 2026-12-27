# Tasks

## 1. Model, storage, validation, undo (src/pinke/)

- [x] 1.1 `models.py`: `Folder` dataclass; `Project.folder_id`.
- [x] 1.2 `storage.py`: versioned `FolderRow`, `ProjectRow.folder_id`,
  folder CRUD (`create_folder`, `update_folder`, `get_folder`,
  `list_folders`, `delete_folder` with recursive subfolder delete and
  project re-assignment to the parent), `move_project`, `move_folder`
  (cycle rejection), `copy_project`, `copy_folder` (deep copy with line
  items); `snapshot()`/`restore()` include folders.
- [x] 1.3 `validation.py`: folder name/parent validation messages.
- [x] 1.4 `undo.py`: register the new mutating methods.

## 2. Overview tree and panels (src/pinke/app.py)

- [x] 2.1 `make_tree` helper + `TreeSort` (sibling-group sorting, folders
  before projects) + `ColumnWidths` tree support (iterator-based minimums,
  indentation for column 0).
- [x] 2.2 `ProjectListScreen`: QTreeWidget with (kind, id) item data,
  visible-rows list, expansion-state tracking, Expand all/Collapse all,
  panel container with `ProjectEditorPanel` + new `FolderEditorPanel`,
  clipboard (copy/cut/paste/duplicate), folder-aware delete, target-folder
  logic for New project/New folder/Paste.
- [x] 2.3 `ProjectEditorPanel.show_new(folder_id)`; create passes
  `folder_id`.
- [x] 2.4 `MainWindow._toolbar_actions` for the overview: New folder,
  Copy, Cut, Paste, Duplicate, Expand all, Collapse all with the verified
  icons; retranslate wiring.

## 3. i18n

- [x] 3.1 New msgids in the code; pybabel extract/update; fill German
  msgstrs in `de/LC_MESSAGES/pinke.po`; pybabel compile.

## 4. Tests

- [x] 4.1 `tests/test_storage.py`: folder CRUD, hierarchy, move cycle
  rejection, deep copy, delete-folder project re-assignment,
  snapshot/restore round-trip, additive migration of an old database.
- [x] 4.2 `tests/test_undo.py`: folder operations are recorded.
- [x] 4.3 `tests/test_app.py`: migrate overview tests to the tree API; new
  tests for folder panel, hierarchy display, expand/collapse persistence
  across refresh, copy/cut/paste/duplicate, folder delete confirmation.
- [x] 4.4 Targeted tests while implementing, then exactly one full suite
  run (`env -u LD_LIBRARY_PATH .venv/bin/python -m pytest -q`).

## 5. Workflow

- [x] 5.1 Validate (`openspec validate --strict project-folders`), sync the
  spec deltas (new capability `project-folders` is ADDED-only; the
  `project-management` MODIFIED delta gets the agent-driven merge), archive,
  and make exactly one git commit at the end referencing the change name.
