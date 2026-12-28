# Proposal

## Why

The columns popup menu under the gear button (items table) offers
drag'n'drop reordering of its entries, but the drag does not work reliably
and is not needed: the column order is changed by dragging the header
sections. The menu also has a fixed minimum size and a background that does
not match the dialogs, and it lists the "Local total" column, which should
not be a user-configurable column (the project-currency total lives in the
dynamic "Grand total" column).

## What Changes

- `ColumnsMenu` (dialogs.py) loses the drag'n'drop machinery entirely
  (no `InternalMove`, no drag flags, no `rowsMoved` fix-up): it becomes a
  plain checkable list where every toggle applies immediately. The
  corresponding requirement (drag'n'drop reordering in the menu) is removed
  from the line-item-estimation spec.
- The menu sizes itself automatically to its content (widest entry, one row
  per entry) instead of the fixed 220 px / 320 px minimums, wrapped in a
  container with a sufficient margin around the list.
- The menu's background (menu and embedded list) is painted in the same
  gray as the other dialogs (the application palette's Window color).
- Column visibility and order stay persisted in the preferences
  (`columns/<key>Visible` / `columns/<key>Order`) and are restored on
  restart; the menu applies both on every change, header drags persist the
  order.
- The "Local total" column (`total` key of `ITEM_COLUMNS`) is filtered out
  of the menu's list of possible columns via a new `menu_exclude_keys`
  parameter on `ColumnConfig` (passed by the items tree in
  project_detail.py); the column itself stays in the table with its stored
  (by default hidden) visibility and keeps its position in the persisted
  order.

## Capabilities

### Modified Capabilities
- `line-item-estimation`: the items table's columns menu is check-only (no
  drag'n'drop), auto-sized with margin, dialog-gray, persists visibility and
  order, and does not list the "Local total" column.

## Impact

- `src/pinke/dialogs.py` (`ColumnsMenu` rework)
- `src/pinke/ui_columns.py` (`ColumnConfig.menu_exclude_keys`, `open_menu`)
- `src/pinke/project_detail.py` (items tree excludes the `total` key)
- `openspec/specs/line-item-estimation/spec.md`
- `tests/test_project_detail.py` (menu tests reworked)
