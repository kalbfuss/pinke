# Tasks

## 1. Storage: manual order (src/pinke/)

- [x] 1.1 `models.py`: `position` on `Folder` and `Project`; `storage.py`:
  position columns on `FolderRow`/`ProjectRow`, startup backfill of NULL
  positions (dense, per parent group), position handling in
  create/copy/delete, `move_project`/`move_folder` with optional target
  index and dense renumbering of affected groups.

## 2. DescriptionField and folder panel height (src/pinke/app.py)

- [x] 2.1 New `DescriptionField` component (splitter + buffer pane,
  persisted height via own showEvent timer); refactor `ProjectEditorPanel`
  onto it keeping `description_label`/`description_edit`/`splitter`
  aliases and the existing key/default.
- [x] 2.2 `FolderEditorPanel` gains the field with key
  `folderPanel/descriptionHeight` and default 240.

## 3. Drag'n'drop (src/pinke/app.py)

- [x] 3.1 `OverviewTree` subclass (drag recording, dragMoveEvent
  validation, dropEvent delegation); `TreeSort` natural order by position
  plus `clear()`; screen `drop_target` / `handle_drop` with the drop rules
  from the design.

## 4. Tests

- [x] 4.1 `tests/test_storage.py`: backfill, move with index (reorder,
  move into folder, append), no-op detection, migration of a pre-position
  database.
- [x] 4.2 `tests/test_app.py`: folder description height persists across
  restarts and is draggable with the mouse; drop handling (reorder within
  group, drop onto folder, viewport drop, invalid targets rejected,
  cycle error, undo of a drop, order survives restart).
- [x] 4.3 Targeted tests, then exactly one full suite run
  (`env -u LD_LIBRARY_PATH .venv/bin/python -m pytest -q`).

## 5. Workflow

- [x] 5.1 Validate (`openspec validate --strict folder-height-and-dnd-sorting`),
  archive (ADDED-only delta: `openspec archive -y` syncs and archives in
  one step), and make exactly one git commit at the end referencing the
  change name.
