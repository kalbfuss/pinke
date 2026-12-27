# Proposal

## Why

The project detail panel sits below the overview table, which squeezes the
table vertically, and the short description is a single-line input. Users
want the panel beside the table, a multi-line description field whose height
they can adjust (and that keeps the adjusted height across restarts), and a
compact close symbol instead of a text button.

## What Changes

- The detail panel moves from below the overview table to its right; the
  table keeps the remaining width.
- The short description becomes a multi-line text field (QPlainTextEdit)
  whose height the user adjusts by dragging a splitter handle; an adjusted
  height is persisted in QSettings and restored on the next start.
- The "Close" text button is replaced by a small "×" symbol button in the
  panel's top-right corner (tooltip stays translatable).
- No data-model or storage changes; the panel height is UI state like the
  column widths.

## Capabilities

### New Capabilities

- None.

### Modified Capabilities

- `project-management`: the detail panel requirement is replaced — panel
  right of the table, close symbol in the top-right corner, plus a new
  requirement for the multi-line description field with persisted height;
  the creation requirement's panel position wording follows.

## Impact

- `src/pinke/app.py`: `ProjectEditorPanel` (splitter, QPlainTextEdit, corner
  close button, height save/restore) and `ProjectListScreen` layout.
- `tests/test_app.py`: panel tests updated and extended (position, height
  persistence, corner button).
- No storage, model, dialog, or catalog changes (no new msgids).
