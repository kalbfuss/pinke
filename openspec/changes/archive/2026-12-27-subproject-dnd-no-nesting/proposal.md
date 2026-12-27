# Proposal

## Why

Drag'n'drop reordering of the subprojects list does not work: dragging the
lower row onto the upper one makes a row vanish from the list. Cause: a
plain `InternalMove` `QTreeWidget` nests a row dropped onto another row as
its child; with `rootIsDecorated(False)` that child is invisible, so the row
"disappears" from the top-level list.

## What Changes

- **New tree building block:** `ReorderableTree` in `ui_trees.py` — a flat
  top-level list (`rootIsDecorated(False)`, `InternalMove`) whose custom
  `dropEvent` moves the dragged row itself instead of using the model's
  drop: dropping onto a row inserts before it, between rows above/below
  them, on the empty viewport appends at the end. No row can ever become a
  child, so no row can vanish. It emits a `reordered` signal after each move.
- **Panel:** the subprojects tree in `ProjectEditorPanel` becomes a
  `ReorderableTree`; the pending-order handler connects to `reordered`.
- **Test:** regression test fabricating a drop onto the upper row while
  dragging the lower one: both rows remain, they swap, the order is pending
  and persisted on Save.

## Capabilities

### New Capabilities
(none)

### Modified Capabilities
- `project-management`: "Create and list subprojects in the project detail
  view" gains the scenario that dropping a row onto another row moves it
  without losing any row.

## Impact

- `src/pinke/ui_trees.py` (`ReorderableTree`), `src/pinke/panels.py`
  (subprojects tree type + signal), `tests/test_overview.py` (regression
  test, drag helper drives the `reordered` signal).
