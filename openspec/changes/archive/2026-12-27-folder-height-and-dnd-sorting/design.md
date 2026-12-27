# Design

## Context

`project-folders` introduced the folder panel without the project panel's
draggable description height (deliberately out of scope then) and a
name-sorted tree with header-click sorting (`TreeSort`). This change adds
the folder panel height and manual drag'n'drop ordering. Per the standing
AGENTS.md rule the `qt-ui-design` skill was considered: direct manipulation
(drag'n'drop) needs immediate visual feedback — the drop indicator shows
the target and invalid targets show a forbidden cursor (dragMoveEvent
validation), and a successful drop refreshes immediately and keeps the
moved item selected. Keyboard users keep the copy/cut/paste toolbar
actions as the accessible alternative for moving items. Non-applicable
skill sections (QML, embedded, AI, motion) are unchanged from
`qt-ui-design-compliance`.

## Decisions

### Shared DescriptionField component

- New `DescriptionField(QWidget)`: label + `QPlainTextEdit` in a pane, a
  vertical splitter `[pane][buffer]` (empty buffer below, stretch (0, 1),
  `setChildrenCollapsible(False)`, handle width 6) — the same structure
  that fixed the project panel's drag bug. The handle sits at the field's
  bottom edge; dragging resizes gradually in both directions.
- Persistence is self-contained: `splitterMoved` saves the pane height
  under the given QSettings key; a pending saved-or-default height is
  applied once via a zero timer started by the field's own `showEvent`
  (guarded by `isVisible()`), because `setSizes` only scales
  proportionally before the splitter has its real geometry.
- `ProjectEditorPanel` is refactored onto it with its key
  `projectPanel/descriptionHeight` and default 320 unchanged; the panel
  keeps `description_label`, `description_edit`, and `splitter` as aliases
  so all existing tests and call sites keep working.
- `FolderEditorPanel` gains the same field with the new key
  `folderPanel/descriptionHeight` and `DEFAULT_FOLDER_DESCRIPTION_HEIGHT =
  240` (the folder panel has less content than the project panel).

### Manual order: position columns

- `FolderRow` and `ProjectRow` gain a nullable `position` column (the
  additive `_migrate` adds it to existing databases, including the
  history tables, which `_migrate` already covers). Folders order among
  folders per parent, projects among projects per folder — the kinds live
  in separate tables, so no cross-kind position conflicts exist and the
  folders-first display grouping is preserved.
- Startup backfill: any group containing NULL positions is renumbered
  densely in (position, name, id) order — existing databases keep their
  name order, rows created later append at the end.
- `create_project` / `create_folder` / copies append at the end of their
  target group; `delete_folder` appends the moved projects at the end of
  the parent group; `move_project` / `move_folder` gain an optional
  `index` (manual-order index within the target group, None = append) and
  renumber the affected source and target groups densely. No new public
  method names, so the undo facade needs no changes; snapshot/restore
  cover the new columns automatically.
- `list_folders` / `list_projects` keep their name ordering (other
  consumers and tests rely on it); the tree build orders by position via
  `TreeSort`.

### Drag'n'drop in the overview tree

- New `OverviewTree(QTreeWidget)` subclass (built by `make_tree`):
  `DragDrop` mode, move action, drop indicator shown. `startDrag` records
  the dragged `(kind, id)`; `dragMoveEvent` asks the screen for the drop
  target and ignores invalid ones (forbidden cursor, no indicator);
  `dropEvent` executes the screen's `handle_drop` and accepts the event
  without calling super (the screen rebuilds the tree from storage, so Qt
  never moves items itself).
- Screen-side target resolution (`drop_target`), computed in MANUAL order
  so it is correct even while a header-click sort is active:
  - OnItem on a folder → move into that folder, appended (folder drags:
    target must not be the folder itself or a descendant).
  - OnItem on a project → project drags: insert after that project in its
    folder; folder drags: invalid.
  - Above/Below on a same-kind item → reorder to that anchor position
    within the anchor's parent group; other kind: invalid.
  - OnViewport (empty area) → move to the top level, appended.
- `handle_drop` calls `storage.move_project` / `move_folder` with the
  resolved parent and index, shows validation errors (e.g. cycles) in the
  error label, clears any active header sort (`TreeSort.clear()`), and
  refreshes with the moved item selected. No-ops (same parent, same
  position) change nothing and are not recorded in undo.
- `TreeSort` natural order (no header sort active) becomes the manual
  position order instead of name order; header-click sorting is unchanged
  and remains a transient view sort.

## Consequences

- The manual order persists across restarts and is undoable; header-click
  sorting still works but is cleared by a successful drop.
- Cross-kind reorder drops are rejected by design (the display groups
  folders before projects); moving between groups happens via drop-on-
  folder or drop-on-viewport.
- No new user-visible texts: drop rejections reuse the existing validation
  messages, so no pybabel cycle is required.
- Real Qt drag-and-drop cannot be simulated reliably with QTest offscreen;
  tests exercise `drop_target` / `handle_drop` directly with real tree
  items and drop-indicator constants, covering target resolution,
  persistence, validation, and refresh.
