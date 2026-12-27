# Proposal

## Why

The short description field's height cannot be adjusted gradually with the
mouse, although the spec (requirement "Persist the description field
height") and the changes `project-panel-beside-table` /
`project-panel-width` claim it is draggable. A real-mouse event simulation
(QTest, offscreen) on the current code shows the root cause:

1. The panel's vertical splitter is `[form][description]` with stretch
   (0, 1). The form pane sits exactly at its minimum height (152 px, equal
   to its size hint — `QLineEdit` rows cannot shrink vertically), so the
   handle cannot move up gradually: the field cannot grow.
2. `childrenCollapsible` defaults to true, so dragging past the form's
   minimum **collapses the form pane to 0**: all input fields disappear and
   the field height jumps by the full form height instead of changing
   gradually.
3. On smaller windows the description pane can start at its own minimum,
   leaving the handle completely inert.

Net effect: no gradual, controllable resize of the description field in
either direction — exactly the reported bug.

## What Changes

- The input form moves out of the vertical splitter into a fixed area at
  the top of the panel. The splitter becomes `[description][buffer]`, where
  the buffer is an empty pane below the field that absorbs leftover space.
- The splitter handle now sits at the description field's **bottom edge**;
  dragging it down grows the field, dragging it up shrinks it — gradually
  and in both directions (verified with a real-mouse prototype).
- `setChildrenCollapsible(False)` on the vertical splitter: no pane can
  collapse to 0; extreme drags stop at the field's minimum height.
- Persistence is unchanged in key (`projectPanel/descriptionHeight`, so
  previously saved heights stay valid) but the saved pane index changes
  from 1 to 0; a never-adjusted field opens at a 320 px default so the
  buffer keeps room in both directions.
- No spec delta: this change makes the implementation match the existing
  requirement "Persist the description field height"; no spec-level
  behavior changes.

## Capabilities

### New Capabilities

- None.

### Modified Capabilities

- None (bug fix against the existing `project-management` requirement
  "Persist the description field height"; archived with `--skip-specs`).

## Impact

- `src/pinke/app.py`: `ProjectEditorPanel` layout (form outside the
  splitter, buffer pane, non-collapsible splitter), `_on_splitter_moved`
  and `_apply_pending_description_height` (pane index 1 -> 0), new
  `DEFAULT_DESCRIPTION_HEIGHT` constant.
- `tests/test_app.py`: update `test_description_height_persists_across_restarts`
  to the new pane order; new real-mouse drag test (grow, shrink, extreme
  drag does not collapse, form stays intact).
