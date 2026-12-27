# Design

## Context

The subprojects tree in `ProjectEditorPanel` was a `ConfiguredTree` with
plain `InternalMove`. On a drop onto a row, `QTreeModel.dropMimeData` inserts
the dragged row as a **child** of the target row (verified directly against
the model); with `rootIsDecorated(False)` and no expansion that child is
invisible, so the row vanished from the list — the reported bug.

## Goals / Non-Goals

**Goals:** drag'n'drop in the subprojects list always moves a top-level row
to the drop position; no row is ever nested or lost. Dropping onto a row
inserts before it (the dragged row takes the target's place), between rows
above/below, on the empty viewport appends.

**Non-Goals:** no change to the overview tree's own drag'n'drop, no
multi-row drags, no external drops.

## Decisions

1. **New building block** `ReorderableTree(ConfiguredTree)` in `ui_trees.py`:
   flat list (`rootIsDecorated(False)`, `InternalMove`, move action, drop
   indicator) whose `dropEvent` handles the drop itself: it accepts only
   model mime data (`application/x-qabstractitemmodeldatalist`), computes
   the target index from `dropIndicatorPosition()` + `itemAt(event.position())`
   (OnItem → insert before the target, OnViewport → append), then
   `takeTopLevelItem`/`insertTopLevelItem` and emits `reordered`. The
   model's `dropMimeData` is never called with a parent, so nesting is
   impossible.
2. **Panel:** `subprojects_tree` becomes a `ReorderableTree`; the pending
   order handler connects to `reordered` (a manual move does not emit
   `rowsMoved`).
3. **Tests:** the drag helper drives `reordered`; a regression test
   fabricates a `QDropEvent` over the upper row with `OnItem` while the
   lower row is dragged: asserts both rows remain top-level, they swap, the
   order is pending, and Save persists it. Full suite: 403 passed.
