# Design

## Context

The project overview is currently a flat `QTableWidget` (columns Project,
CBS, Total) with click-to-sort headers (`TableSort`), persisted
content-minimum column widths (`ColumnWidths`), and an editable
`ProjectEditorPanel` right of the table whose width and description height
are draggable and persisted. All data changes go through the recording
`UndoableStorage` facade (snapshot-based undo), and all rows are versioned
via sqlalchemy-history. The request adds hierarchical folders around the
projects, a folder detail panel, expand/collapse, and
copy/cut/paste/duplicate toolbar actions.

Per the standing AGENTS.md rule the `qt-ui-design` skill was considered:
- Jakob's Law / affordance: folders with disclosure triangles follow the
  file-explorer metaphor users already know — a native `QTreeWidget`
  instead of a faked indentation in a flat table (which would lose native
  arrows, keyboard expand/collapse with left/right keys, and screen-reader
  tree semantics).
- Progressive disclosure: folder contents collapse; new elements are
  revealed by expanding the target folder after create/paste.
- Feedback (Doherty threshold): every action refreshes immediately and
  selects the created/pasted element; impossible actions show a hint in the
  error label, matching the existing "select a project first" pattern.
- Keyboard operability: the tree is fully keyboard-navigable natively; no
  global Ctrl+C/X/V shortcuts are registered because window-level shortcuts
  would override text-field editing in the panels (buttons + tooltips carry
  the actions).
- Non-applicable skill sections (QML, embedded, AI, motion) are unchanged
  from `qt-ui-design-compliance`.

Icon rendering was verified empirically in this environment (same fonts as
the host): the glyphs ❐ (U+2750, copy), ✂ (U+2702, cut), ⊞ (U+229E,
expand), ⊟ (U+229F, collapse) render as real glyphs via Qt's font
fallback, while ⧉ (U+29C9) and the clipboard emoji (U+1F4CB) render as
tofu. Paste and Duplicate therefore get small QPainter-drawn icons
(clipboard shape; two pages with a plus badge) — deterministic on every
platform, the same rationale as the existing `make_glyph_icon`.

## Decisions

### Data model and storage

- New `Folder` dataclass (`name`, `id`, `description`, `parent_id`) in
  `models.py`; `Project` gains `folder_id: int | None = None` (NULL = top
  level).
- New versioned `FolderRow` (`__versioned__ = {}`, so sqlalchemy-history
  versions folders like every other table): `name` (non-empty), 
  `description` (default ""), `parent_id` self-FK (NULL = root).
  `ProjectRow` gains a nullable `folder_id` FK; the existing additive
  `_migrate` adds the column to older databases.
- New `Storage` methods: `create_folder`, `update_folder`, `get_folder`,
  `list_folders`, `delete_folder`, `move_project`, `move_folder`,
  `copy_project`, `copy_folder`. All are registered in
  `UndoableStorage.MUTATING_METHODS`; `snapshot()`/`restore()` include the
  folders table (deletes child-first, inserts folders before projects).
- `delete_folder` removes subfolders recursively and re-assigns the
  contained projects to the deleted folder's parent (non-destructive to
  projects; recorded in the spec).
- `move_folder` rejects cycles (target is the folder itself or one of its
  descendants) with a validation error; `copy_folder` deep-copies
  subfolders, projects, and line items with fresh ids. Copies keep the
  original names (no unique-name constraint exists; renaming is one panel
  edit away).
- Validation messages (new msgids): "folder name", "folder does not exist",
  "folder cannot be its own parent", "folder parent reference would create
  a cycle".

### Overview tree (UI)

- `ProjectListScreen` replaces its `QTableWidget` with a `QTreeWidget`
  (columns Name, CBS, Total; folders leave CBS/Total empty). Each item
  carries `(kind, id)` — "folder"/"project" — as `Qt.UserRole` data on
  column 0. The screen keeps `self._rows`, the visible `(kind, id)` list in
  display order, for index-based selection.
- Sorting: a small `TreeSort` holds the sort state (column, direction,
  toggled by header clicks like `TableSort`) and orders each sibling group
  during the tree build — folders before projects, each group by the active
  column (default: name ascending, no indicator until the first click).
  `TableSort` stays untouched for the other tables.
- `ColumnWidths` generalizes its content-minimum computation to tree items
  (iteration via `QTreeWidgetItemIterator`, plus the tree indentation for
  column 0); the QSettings key `columns/overview` and the persisted format
  are unchanged, so existing saved widths stay valid.
- Expansion state: folders start expanded; collapsed folder ids are tracked
  in a session set updated by `itemCollapsed`/`itemExpanded` and re-applied
  after every rebuild. Expand-all/Collapse-all toolbar buttons clear/fill
  that set. After creating or pasting into a folder, the target is expanded
  and the new element selected.
- Panels: the existing `ProjectEditorPanel` gains a target folder
  (`show_new(folder_id)`; create passes `folder_id`, updates leave the
  folder unchanged). A new `FolderEditorPanel` (name + multi-line short
  description, Save/Delete/close symbol, error label — analogous to the
  project panel, without its own draggable-height persistence) sits beside
  it inside a zero-margin container widget; the horizontal splitter holds
  tree + container, and the width persistence now measures the container
  (key `projectPanel/width` unchanged). Only one panel is visible at a
  time; clicking a row of the other kind switches panels.
- Clipboard (UI state, not undoable): `(kind, id, "copy"|"cut")` on the
  screen. Paste target = selected folder, else the selected project's
  folder, else top level. Cut+paste moves and clears the clipboard;
  copy+paste deep-copies and keeps it; Duplicate copies into the same
  parent. Impossible actions (empty clipboard, no selection, cycle) show a
  hint in the error label.

### Toolbar and i18n

- Overview toolbar order: Add project (SP_FileIcon), New folder
  (SP_FileDialogNewFolder), Delete (SP_TrashIcon), Copy (glyph ❐), Cut
  (glyph ✂), Paste (drawn clipboard), Duplicate (drawn pages+plus), Expand
  all (glyph ⊞), Collapse all (glyph ⊟), CBS templates (SP_DirIcon).
  Add project previously used SP_FileDialogNewFolder, which now belongs to
  New folder; CBS templates keeps SP_DirIcon.
- All new texts are English msgids with German translations; the pybabel
  extract/update/compile cycle refreshes `pinke.pot`, `de/LC_MESSAGES/
  pinke.po`, and the committed `pinke.mo`.

## Consequences

- The overview tests migrate from the QTableWidget API (`selectRow`,
  `rowCount`, `item`, `cellClicked`) to tree helpers (visible-row
  iteration, `setCurrentItem`, `itemClicked`); other screens keep their
  tables and tests unchanged.
- Folder deletion is non-destructive to projects by design; users who want
  projects gone delete them individually (or per folder after deletion).
- The folder panel deliberately omits the project panel's draggable
  description height (out of scope for this change).
- Undo/redo covers all folder operations because they mutate through the
  recording facade; the clipboard itself is session UI state.
