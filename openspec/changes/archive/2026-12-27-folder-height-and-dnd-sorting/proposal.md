# Proposal

## Why

Two follow-ups to `project-folders`:

1. The folder panel's short description field has a fixed height — unlike
   the project panel, whose description height is draggable and persisted.
   Users want the same for folders ("ebenfalls").
2. Folders and projects can only be ordered by name or header-click sorting;
   users want to arrange them manually by drag'n'drop in the overview tree
   (reorder within a folder, move into another folder by dropping onto it).

## What Changes

- A shared `DescriptionField` component (label + multi-line edit in a
  vertical splitter with an empty buffer pane below) provides the draggable,
  persisted height. The project panel is refactored onto it (public
  attribute names kept as aliases, settings key unchanged); the folder panel
  gains it with its own key `folderPanel/descriptionHeight` and default.
- Folders and projects gain a `position` column (manual order within their
  parent group; folders order among folders, projects among projects).
  Existing rows are backfilled in name order on startup; new and copied
  rows append at the end of their group.
- The overview tree becomes draggable: dropping onto a folder moves the
  dragged item into it (append), dropping above/below a same-kind item
  reorders to that position, dropping on the empty viewport moves to the
  top level. Invalid targets (cross-kind reorder, folder into its own
  descendant) show a forbidden indicator and are rejected; validation
  errors appear in the error label. A successful drop clears any active
  header-click sort so the manual order is visible. All moves go through
  the recording storage facade, so they are undoable, and the manual order
  persists across restarts.

## Capabilities

### New Capabilities

- None.

### Modified Capabilities

- `project-folders`: two ADDED requirements — persist the folder
  description field height; reorder folders and projects by drag'n'drop.
  (ADDED-only delta; no existing requirement text changes.)

## Impact

- `src/pinke/models.py`: `position` on `Folder` and `Project`.
- `src/pinke/storage.py`: position columns, backfill, `move_project` /
  `move_folder` with optional target index, position handling in
  create/copy/delete.
- `src/pinke/app.py`: new `DescriptionField` component, `ProjectEditorPanel`
  refactor (aliases keep tests valid), `FolderEditorPanel` height,
  `OverviewTree` drag'n'drop subclass, `TreeSort` manual natural order,
  screen `drop_target` / `handle_drop`.
- `tests/`: storage position tests, folder height tests, drop-handling
  tests; existing panel tests keep passing via the aliases.
- No new user-visible texts (drop rejections reuse existing validation
  messages), so no pybabel cycle is needed.
