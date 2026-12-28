# Tasks

## 1. Implementation

- [x] 1.1 `dialogs.py`: new `ColumnsMenu` (QMenu + checkable drag-reorderable list in a QWidgetAction; locked column forced checked/first; immediate apply callback)
- [x] 1.2 `ui_columns.py`: `menu_popup` flag on ColumnConfig, `open_menu()` under the button, shared `_apply_configuration` for dialog and menu
- [x] 1.3 `project_detail.py`: items tree ColumnConfig with `menu_popup=True`

## 2. Tests

- [x] 2.1 Rework the items-tree columns test to drive the menu: toggle hides+persists, locked stays checked/first, drag reorder persists order, group columns absent from the menu
- [x] 2.2 Targeted modules, then the full suite

## 3. Workflow

- [x] 3.1 `openspec validate`, merge delta into line-item-estimation spec, `validate --specs`, archive, single commit referencing `items-columns-popup-menu`
