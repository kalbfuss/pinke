# Proposal

## Why

The items table (project detail view) has a gear button in its header that
opens the columns popup menu. The user wants the column configuration UI
removed: the visible columns of the items table are fixed to the CBS code
and the Description, plus the dynamic phase/subproject cost columns
(unchanged).

## What Changes

- `ColumnConfig` gains `configurable: bool = True`. With `configurable=False`
  (the items tree in project_detail.py) no gear button is created, the header
  sections are not movable, no column order is persisted, and the visible
  columns are fixed to `default_visible` (`("code", "description")`) —
  stored `columns/project-items*` settings are ignored. Column widths stay
  content-fitted and user-resizable (that is not part of the removed
  configuration UI).
- The now-unused `ColumnsMenu` (and the `menu_popup` / `menu_exclude_keys`
  parameters) are removed from `dialogs.py` / `ui_columns.py`; the overview
  keeps its gear button and the modal `ColumnsDialog`.
- `DEFAULT_ITEM_COLUMNS` becomes `("code", "description")`; the Qty, Unit
  price, "Local total", and Currency columns of the items tree are always
  hidden.
- Spec: line-item-estimation — the "Configure the line-item table columns"
  requirement is removed and replaced by a "Fixed columns of the line-item
  table" requirement (fixed visible set, no gear button/menu/dialog, stored
  configuration ignored, header not movable); the "Default column visibility"
  scenario becomes unconditional; the group-column persistence requirement is
  reworded to widths only (no order is persisted for the items tree anymore).

## Capabilities

### Modified Capabilities
- `line-item-estimation`: the items table has fixed columns (CBS code,
  Description, dynamic group cost columns) and no columns-configuration UI.

## Impact

- `src/pinke/ui_columns.py` (`configurable` flag, remove menu path)
- `src/pinke/dialogs.py` (remove `ColumnsMenu`)
- `src/pinke/project_detail.py` (items tree `configurable=False`)
- `openspec/specs/line-item-estimation/spec.md`
- `tests/test_project_detail.py` (menu/order tests replaced by fixed-column tests)
