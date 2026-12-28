# Tasks

## 1. Implementation

- [x] 1.1 `ui_columns.py` `ColumnConfig`: new `configurable: bool = True`; when False no gear button, sections not movable, fixed `visible_keys()`/`order_keys()`, `right_strip=0`, guarded `retranslate`/`eventFilter`; remove `menu_popup`/`menu_exclude_keys`/`open_menu`; button opens only the `ColumnsDialog`; `DEFAULT_ITEM_COLUMNS = ("code", "description")` + docstrings
- [x] 1.2 `dialogs.py`: delete `ColumnsMenu` and now-unused imports
- [x] 1.3 `project_detail.py`: items tree `ColumnConfig(..., configurable=False)` without menu params

## 2. Specs

- [x] 2.1 Merge the delta into `openspec/specs/line-item-estimation/spec.md` (REMOVED configure requirement, ADDED fixed-columns requirement, MODIFIED totals-visibility and group-column-width scenarios)

## 3. Tests

- [x] 3.1 `tests/test_project_detail.py`: replace the three menu tests and the order-persistence test with fixed-column tests (no button, sections not movable, only code+description visible, stored config ignored incl. removed keys, no order setting written)
- [x] 3.2 Targeted modules (127 passed), then exactly one full suite run (456 passed)

## 4. Workflow

- [x] 4.1 validate, sync specs, archive the change, single commit referencing `items-tree-fixed-columns`
