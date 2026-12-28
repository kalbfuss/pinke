# Tasks

## 1. Implementation

- [x] 1.1 `ui_columns.py`: `stretch_last` flag on ColumnWidths + ColumnConfig; content-fit relayout (all visible columns to their minimums), ignore saved widths, drags snap back and persist nothing
- [x] 1.2 `project_detail.py`: items tree ColumnConfig with `stretch_last=False`

## 2. Tests

- [x] 2.1 New tests in test_project_detail.py: last column not stretched in a wide window; column grows with long content; drag snaps back and persists nothing
- [x] 2.2 Adapt/verify test_group_columns_work_with_persisted_column_widths (widths now ignored for the items tree; order persistence must still work)
- [x] 2.3 Targeted modules, then the full suite

## 3. Workflow

- [x] 3.1 `openspec validate`, merge deltas into app-shell + line-item-estimation specs, `validate --specs`, archive, single commit referencing `item-table-content-fit-columns`
