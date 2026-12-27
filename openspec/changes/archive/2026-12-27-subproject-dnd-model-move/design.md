# Design

## Context

Qt 6.8 `QAbstractItemView` drag internals (verified against qtbase v6.8.0
source and empirically against the model):

- `QTreeModel.dropMimeData(mime, MoveAction, row, col, parent)` only
  **inserts a decoded copy** at `row` under `parent` — it never removes the
  source row (experiment: 3 top-level rows became 4 after the call).
- With a row as `parent` and `row == -1` (OnItem) the copy becomes a
  **child** of that row — invisible with `rootIsDecorated(False)` (the
  original "row disappears" bug).
- After `drag->exec()` returns `MoveAction`, `startDrag` runs
  `clearOrRemove()` (for InternalMove with the viewport as target), which
  removes the dragged **selected** rows via `model->removeRows`, emitting
  `rowsRemoved`. That is what turns the insert-copy into a move — and what
  deleted a second row when the earlier fix moved the row manually first.

## Goals / Non-Goals

**Goals:** every drag in the subprojects list moves exactly one top-level
row to the drop position; no row is nested, duplicated, or lost; the panel
learns the new order only after the move completed.

**Non-Goals:** no change to the overview tree's own drag'n'drop, no
multi-row drags, no external drops, no change to storage.

## Decisions

1. **Route the drop through the model with the root as parent.**
   `dropEvent` maps the drop indicator to a top-level row (OnItem/AboveItem →
   target row, BelowItem → target row + 1, OnViewport/empty →
   `topLevelItemCount()`) and calls
   `model().dropMimeData(mime, MoveAction, row, 0, QModelIndex())`, then
   accepts with `MoveAction`. Parent = invisible root makes nesting
   impossible; the view's `clearOrRemove` then removes the source row —
   identical to the default between-rows move that always worked.
   Only mime format `application/x-qabstractitemmodeldatalist` from this
   view itself is accepted.
2. **Emit `reordered` on move completion.** The model's `rowsRemoved`
   (source-row removal after the insert) and `rowsMoved` (a model-side move)
   both connect to `reordered`. Inside `dropEvent` the tree transiently
   holds copy + source, so emitting there made the panel record a
   duplicated order (observed as pending `[2, 1, 2]`). The panel handler is
   idempotent — it just re-reads the tree order.
3. **Tests:** offscreen Qt cannot run a real `QDrag::exec`, so the
   regression test fabricates the `QDropEvent` (all-column mime of the
   dragged row, position over the target, `OnItem`), calls `dropEvent`,
   then removes the source row through a `QPersistentModelIndex` exactly as
   `startDrag` does, and asserts: event accepted as MoveAction, no row lost
   or nested, swapped order with ids intact, pending order set, Save
   persists `[(B, 0), (A, 1)]`. Full suite: 403 passed.
