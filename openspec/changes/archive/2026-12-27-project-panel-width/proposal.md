# Proposal

## Why

The detail panel has a fixed width of 320 px; users cannot adapt it to
their content or window size. The description field's height is already
draggable and persisted (change `project-panel-beside-table`), but the
splitter handle is only a few pixels wide and hard to grab.

## What Changes

- The overview screen places table and panel in a horizontal `QSplitter`:
  dragging the handle at the panel's left edge adjusts the panel width,
  the table takes the remaining width. The panel cannot be collapsed and
  stops at a 240 px minimum width.
- An adjusted panel width is persisted under `projectPanel/width` and
  restored when the panel is next shown (also across restarts); when never
  adjusted, the panel opens at the previous default of 320 px.
- Both splitter handles (panel width and description height) get an
  explicit 6 px width so they are easy to grab with the mouse.
- No data-model or storage changes; the width is UI state like the column
  widths and the description height.

## Capabilities

### New Capabilities

- None.

### Modified Capabilities

- `project-management`: new requirement for adjusting and persisting the
  detail panel width.

## Impact

- `src/pinke/app.py`: `ProjectListScreen` (horizontal splitter, width
  save/restore), `ProjectEditorPanel` (minimum width, `shown` signal,
  handle width).
- `tests/test_app.py`: new tests for width persistence, default width, and
  the minimum width.
