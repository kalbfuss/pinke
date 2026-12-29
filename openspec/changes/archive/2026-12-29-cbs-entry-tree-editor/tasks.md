# Tasks

## 1. Storage + undo

- [x] 1.1 `storage.py`: `move_entry_to(entry_id, parent_id)` (cycle-checked move to end of target sibling group, renumber) and `copy_entry(entry_id, parent_id)` (deep subtree copy, unique codes "<code> (copy)"/"(copy n)", remapped parents)
- [x] 1.2 `undo.py`: register both in `MUTATING_METHODS`
- [x] 1.3 `tests/test_storage.py`: move (incl. into own descendant rejected), deep copy with unique codes, duplicate

## 2. UI

- [x] 2.1 `panels.py`: new `CbsEntryEditorPanel(EditorPanelBase)` — code/description inputs, parent combo, Save/Delete, close, `show_entry`/`show_new`/`retranslate`
- [x] 2.2 `cbs_screens.py`: `CbsEntriesScreen` rework — entries `ConfiguredTree` + `ColumnConfig` (content-fit), tree build with CollapseTracker, click opens panel in splitter, expand_all/collapse_all/expand_to_level/max_tree_level, clipboard (copy/cut/paste/duplicate), keep add/move/indent/outdent/delete
- [x] 2.3 `app.py`: CBS editor toolbar — Add, Up, Down, In, Out, Delete, Copy, Cut, Paste, Duplicate, Expand all, Collapse all, Expand to level…; LevelMenuAction hint widened

## 3. Specs

- [x] 3.1 Merge deltas into cbs-template-management, cbs-hierarchy, app-shell

## 4. Tests

- [x] 4.1 Rework `tests/test_cbs_screens.py` entry tests to tree+panel (selection opens panel, save via panel, expand/collapse/level, clipboard ops); adjust toolbar assertions in test_main_window/test_cbs_screens
- [x] 4.2 Targeted modules, then exactly one full suite run

## 5. Workflow

- [x] 5.1 validate, sync specs, archive the change, single commit referencing `cbs-entry-tree-editor`
