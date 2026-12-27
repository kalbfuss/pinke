# Design

## ColumnsDialog as a checkable list (dialogs.py)

- The dialog's checkbox column becomes a `QListWidget` whose items carry
  the column key in `Qt.UserRole`, the translated label as text, and a
  check state; the list is filled in the order passed to the constructor
  (the screen passes `_column_order_keys()`, the current visual order).
- Up/Down buttons (reusing the existing "Up"/"Down" msgids, same pattern as
  the CBS entry editor) move the selected row via `takeItem`/`insertItem`.
  `_move_current(delta)` refuses rows at or above the Name row: the Name
  row (index 0) never moves, and no row may move into index 0. The buttons'
  enabled state follows the current row (`_update_move_buttons`).
- The Name item keeps `ItemIsUserCheckable` but an `itemChanged` handler
  immediately restores its checked state when toggled (the screen also
  force-includes Name when reading the settings, so this is defense in
  depth). Keyboard operation works natively: list navigation plus
  focusable buttons.
- `visible_keys()` returns the checked keys in list order; new
  `ordered_keys()` returns all keys in list order.

## Applying dialog changes (app.py, ProjectListScreen)

- `_open_columns_dialog` passes the current order, and on acceptance saves
  both `columns/overviewOrder` (from `ordered_keys()`) and
  `columns/overviewVisible` (from `visible_keys()`), then calls the new
  `_apply_column_configuration()`.
- `_apply_column_configuration()` sets an `_applying_columns` guard (the
  `sectionMoved` handler returns early while set, so the programmatic
  `moveSection` calls neither re-save intermediate orders nor fight the
  Name-first correction), applies order and visibility, clears the guard,
  refreshes the column layout, and rebuilds the tree.
- Construction is unchanged: order and visibility are applied before the
  `sectionMoved` listener is connected.

## Out of scope

- No drag-and-drop inside the dialog list (Up/Down buttons are keyboard
  operable and match the existing CBS editor pattern).
- No new user-visible texts (Up/Down reuse existing msgids; no i18n cycle).
