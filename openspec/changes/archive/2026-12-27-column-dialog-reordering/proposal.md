# Proposal

## Why

Columns can be reordered by dragging header sections, but that gesture is
pointer-only and easy to miss. The Columns dialog — where users already
show and hide columns — should offer the same reordering in an accessible,
keyboard-operable way.

## What Changes

- The Columns dialog lists the columns as a checkable list (instead of
  plain checkboxes) with Up/Down buttons that move the selected row,
  matching the established Up/Down pattern of the CBS entry editor.
- The Name column stays locked: it cannot be unchecked and cannot be moved
  from the first position; no other row can be moved above it.
- Accepting the dialog persists both the visibility and the new order and
  applies both to the header immediately; header drag reordering keeps
  working as before.

## Capabilities

### New Capabilities

- None.

### Modified Capabilities

- `project-management`: the "Reorder the overview columns" requirement gains
  the dialog-based reordering.

## Impact

- `src/pinke/dialogs.py`: `ColumnsDialog` becomes a checkable list with
  Up/Down buttons; new `ordered_keys()`; constructor takes the current
  order; the locked Name row is kept checked.
- `src/pinke/app.py`: `_open_columns_dialog` passes the current order,
  persists order + visibility, and applies both via a new
  `_apply_column_configuration()` guarded against the `sectionMoved`
  handler.
- `tests/test_app.py`: dialog tests updated to the list widget; new tests
  for dialog reordering and the Name-first lock.
- No i18n changes: the buttons reuse the existing "Up"/"Down" msgids.
