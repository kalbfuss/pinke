# Proposal

## Why

Drag'n'drop reordering of the subprojects list still loses rows in real
drags: the previous fix (`subproject-dnd-no-nesting`) moved the dragged row
manually in `dropEvent` (`takeTopLevelItem`/`insertTopLevelItem`). After a
real drag, `QAbstractItemView.startDrag` sees the accepted `MoveAction` and
runs `clearOrRemove()`, which removes the dragged source row a second time —
so one row vanishes on every drag, not only on onto-row drops.

## What Changes

- **`ReorderableTree.dropEvent`** (`ui_trees.py`) no longer moves rows
  itself. It computes the target top-level row from the drop indicator
  position (OnItem → insert before the target, BelowItem → after it,
  OnViewport → append) and routes the drop through the model:
  `model().dropMimeData(mime, MoveAction, row, 0, QModelIndex())` with the
  invisible root as parent, so a drop can never nest. The model inserts the
  dragged row there; the view's `startDrag` then removes the source row
  (`clearOrRemove`), completing a proper move — the same mechanism as a
  plain between-rows `InternalMove`, which always worked.
- **`reordered` signal timing:** emitted on the model's `rowsRemoved` /
  `rowsMoved` (the move's actual completion) instead of inside `dropEvent`,
  where the inserted copy and the not-yet-removed source row transiently
  coexist and the panel would read a duplicated order.
- **Test:** the regression test emulates the full real-drag sequence
  (drop inserts the copy via `dropEvent`, then the source row is removed
  through a persistent index like `startDrag` does) and asserts both rows
  survive, swap, keep their ids, and persist on Save.

## Capabilities

### New Capabilities
(none)

### Modified Capabilities
- `project-management`: "Create and list subprojects in the project detail
  view" — the drag'n'drop scenario now requires that any drag moves exactly
  one row to the drop position via the model, with no row lost, nested, or
  duplicated.

## Impact

- `src/pinke/ui_trees.py` (`ReorderableTree.dropEvent`, signal wiring),
  `tests/test_overview.py` (regression test emulates drop + source removal).
- Full suite: 403 passed.
