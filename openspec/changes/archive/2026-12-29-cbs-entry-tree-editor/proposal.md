# Proposal

## Why

The CBS template editor tab currently shows the entries as a flat table with
text-indented codes and a form below the list. The user wants it reworked like
the project cost overview: a real tree with expand/collapse, a detail panel
on the right of the tree for editing the selected entry, content-fitted
column widths, expand/collapse/expand-to-level toolbar tools, and
copy/cut/paste/duplicate tools for entries.

## What Changes

- `CbsEntriesScreen` (cbs_screens.py) is rebuilt: entries render as a
  `QTreeWidget` (Code, Description) with native expand/collapse of nodes
  with children, `CollapseTracker`-backed expansion state, and content-fit
  column widths via `ColumnConfig` (fixed columns, `stretch_last=False`).
  Clicking an entry opens `CbsEntryEditorPanel` (new, panels.py — modeled on
  the project/line-item editor panels) in a splitter right of the tree:
  Code, Description, Parent picker, Save/Delete buttons, close symbol.
  Toolbar actions for the tab: Add, Up, Down, In, Out, Delete, Copy, Cut,
  Paste, Duplicate, Expand all, Collapse all, Expand to level… (Save lives in
  the panel, like the other detail panels).
- Storage gains `move_entry_to(entry_id, parent_id)` (cut/paste: moves the
  subtree, cycle-checked, appended at the end of the target sibling group)
  and `copy_entry(entry_id, parent_id)` (deep-copies the subtree with fresh
  unique codes "<code> (copy)", "<code> (copy 2)", …); both registered in
  `UndoableStorage.MUTATING_METHODS`. Paste target = the selected entry (as
  parent) or top level; Duplicate = copy into the entry's own parent.
- app.py: the CBS editor toolbar gets the new actions (clipboard icons like
  the overview's, expand glyphs and the level menu like the project detail);
  `LevelMenuAction` accepts the entries screen too.
- Specs: cbs-template-management — entry editor shows a tree, detail panel
  right of the tree, new toolbar action set, clipboard operations; app-shell —
  CBS editor toolbar scenario updated; cbs-hierarchy — tree indentation,
  expand/collapse/expand-to-level.
- Tests: storage tests for move_entry_to/copy_entry; the CBS entry screen
  tests reworked to the tree + panel (selection opens panel, save via panel,
  expand/collapse/level, copy/cut/paste/duplicate).

## Capabilities

### Modified Capabilities
- `cbs-template-management`: entry editor = tree + right detail panel +
  clipboard/expand toolbar tools.
- `cbs-hierarchy`: entries displayed as an expandable tree.
- `app-shell`: CBS editor toolbar actions.

## Impact

- `src/pinke/storage.py` (move_entry_to, copy_entry), `src/pinke/undo.py`
- `src/pinke/cbs_screens.py` (CbsEntriesScreen rework)
- `src/pinke/panels.py` (new CbsEntryEditorPanel)
- `src/pinke/app.py` (toolbar)
- `openspec/specs/{cbs-template-management,cbs-hierarchy,app-shell}/spec.md`
- `tests/test_cbs_screens.py`, `tests/test_storage.py`, `tests/test_main_window.py`
