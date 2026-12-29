# Design

## Context

`CbsEntriesScreen` (cbs_screens.py) currently renders entries as a flat
QTableWidget with text-indented codes plus a form below. The models are
`ProjectListScreen` (overview: tree + right panel + clipboard/expand
toolbar) and `ProjectDetailScreen` (items tree + right panel + expand
toolbar). The CBS entry editor shall mirror them.

## Decisions

- **Tree**: `ConfiguredTree(["Code", "Description"])`; entries nested per
  `sort_entries_tree` with the entry id in `Qt.UserRole`. Fixed columns via
  `ColumnConfig(..., CBS_ENTRY_COLUMNS)` — content-fit widths
  (`stretch_last=False`), no configuration UI. `CollapseTracker` keeps
  the per-session expansion state, keyed by entry id.
- **Detail panel right of the tree**: new `CbsEntryEditorPanel`
  (EditorPanelBase) in panels.py — Code input, Description input, Parent
  combo ("top level" + all entries), Save/Delete buttons, close symbol —
  in a `QSplitter` with `PanelWidthController` (key
  `cbsEntryPanel/width`), exactly like ProjectDetailScreen. Clicking a node
  opens the panel in edit mode; Add opens it in create mode (parent combo
  defaults to the selected entry). Save in the panel (not the toolbar),
  matching the project/line-item panels.
- **Toolbar** (app.py): Add, Up, Down, In, Out, Delete, Copy, Cut, Paste,
  Duplicate, Expand all, Collapse all, Expand to level… — clipboard icons
  identical to the overview's (`make_pages_icon`, CUT_GLYPH,
  `make_clipboard_icon`, `make_pages_icon(with_plus=True)`), expand glyphs and
  `LevelMenuAction` like the project detail. `expand_all` / `collapse_all` /
  `expand_to_level` / `max_tree_level` on the screen, adapted from the
  overview (keys = entry ids).
- **Clipboard**: session clipboard `(entry_id, "copy"|"cut")`. Paste target
  = selected entry as parent (None = top level). Cut+paste →
  `storage.move_entry_to`; copy+paste → `storage.copy_entry`; Duplicate →
  `copy_entry(entry_id, entry.parent_id)`. After pasting, expand the
  ancestors of the pasted node and select it.
- **Storage**: `move_entry_to(entry_id, parent_id)` validates the parent with
  `require_entry_parent(..., self_id=entry_id)` (rejects cycles), appends at
  the end of the target sibling group, renumbers positions.
  `copy_entry(entry_id, parent_id)` deep-copies the subtree in tree order
  with fresh unique codes (`<code> (copy)`, `<code> (copy 2)`, …) and
  remapped parent links. Both go into `UndoableStorage.MUTATING_METHODS`.
- **Specs**: cbs-template-management (tree + panel + actions + clipboard),
  cbs-hierarchy (tree indentation, expand/collapse/level), app-shell (CBS
  editor toolbar scenario).

## Non-applicable qt-ui-design sections

Motion, embedded, and AI-specific sections do not apply. Applied: the tree
keeps keyboard navigation and whole-row selection, the panel keeps the
close-symbol-first tab order and WCAG minimum button sizes (EditorPanelBase),
and column widths are content-measured (text expansion covered).

## Risks

- `SelectableTableScreen` stays for the template manager only; the entries
  screen manages its own tree selection (like the overview).
- Existing tests drive `screen.entries_table` / `code_input` / `parent_combo`
  on the screen — they move to the tree and the panel.
- Deep copy must assign ids before remapping child parent links (flush per
  row) and must not collide on codes within the same transaction.
