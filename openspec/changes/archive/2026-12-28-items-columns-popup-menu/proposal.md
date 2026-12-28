# Proposal

## Why

In the line-item table, clicking the gear icon opens a modal ColumnsDialog.
The user wants a popup menu directly under the icon instead: checkable
entries for the line-item columns, reorderable by mouse drag'n'drop. The CBS
code column stays always-visible and first; the phase/subproject cost columns
(group columns) are always visible (unless collapsed) and must not appear
in the menu.

## What Changes

- New `ColumnsMenu` (a `QMenu` with a `QWidgetAction` holding a checkable,
  drag-reorderable `QListWidget`) in `dialogs.py`. It lists exactly the registry
  columns — dynamic group columns are not in the registry, so they never
  appear. The locked column (CBS code) is listed checked and disabled for
  changes and is forced back to the first row after any drop. Check toggles
  and reorders apply immediately through a callback.
- `ColumnConfig` gains `menu_popup: bool = False`; with True the gear button
  opens the menu directly under the button (`popup()` at the button's bottom
  edge, non-blocking); with False the existing modal dialog is kept (the
  overview is unchanged). Applying visible/order settings is shared between
  both paths.
- `project_detail.py` passes `menu_popup=True` for the items tree.
- Spec: line-item-estimation's "Configure the line-item table columns"
  requirement is modified to the popup menu (all existing scenario titles
  kept, plus a new one for the non-configurable group columns).
- Tests: the items-tree columns test is reworked to drive the menu (toggle,
  locked-stays-checked/first, drag reorder, group columns absent).

## Capabilities

### Modified Capabilities
- `line-item-estimation`: the items table's column configuration UI becomes a
  popup menu under the gear icon with checkable, drag-reorderable entries.

## Impact

- `src/pinke/dialogs.py` (new `ColumnsMenu`)
- `src/pinke/ui_columns.py` (`menu_popup` flag, `open_menu`, shared apply)
- `src/pinke/project_detail.py` (items tree uses the menu)
- `openspec/specs/line-item-estimation/spec.md`
- `tests/test_project_detail.py` (menu-driven test)
