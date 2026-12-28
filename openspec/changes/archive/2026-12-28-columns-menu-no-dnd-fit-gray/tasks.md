# Tasks

## 1. Implementation

- [x] 1.1 `dialogs.py` `ColumnsMenu`: remove drag'n'drop (dragDropMode, drag flags, `rowsMoved`, `_fixing`); add `exclude_keys` parameter (no row for excluded keys, but kept in `ordered_keys()`/`visible_keys()`); content-based list sizing (no fixed 220/320 minimums) inside a container with margins; dialog-gray stylesheet (`QPalette.Window`) on menu and list; update docstrings
- [x] 1.2 `ui_columns.py` `ColumnConfig`: new `menu_exclude_keys` parameter passed to `ColumnsMenu` in `open_menu`; update docstrings (`ITEM_COLUMNS` note that "Local total" is not offered in the menu)
- [x] 1.3 `project_detail.py`: items tree `ColumnConfig(..., menu_exclude_keys=("total",))`

## 2. Specs

- [x] 2.1 Merge the delta into `openspec/specs/line-item-estimation/spec.md` (drop the menu drag'n'drop requirement, add auto-size/margin, dialog-gray, "Local total" not listed, visibility+order persisted)

## 3. Tests

- [x] 3.1 `tests/test_project_detail.py`: menu test without "Local total" in the labels (and order setting still contains all keys incl. `total`); replaced the drag-reorder test with a no-drag'n'drop test (NoDragDrop, no drag flags, order persisted with all keys); added a test for content-fit menu size with margin and dialog-gray background
- [x] 3.2 Targeted modules (177 passed), then exactly one full suite run (459 passed)

## 4. Workflow

- [x] 4.1 `openspec validate columns-menu-no-dnd-fit-gray` + `validate --specs`, agent-driven spec merge, archive the change, single commit referencing `columns-menu-no-dnd-fit-gray`
