# Tasks

## 1. Implementation

- [x] 1.1 `ui_columns.py`: slim `ColumnConfig` to fixed visibility + `ColumnWidths` (remove button/dialog/order/settings machinery, `COLUMNS_BUTTON_STRIP`, `sort` guard, `on_change`); `DEFAULT_OVERVIEW_COLUMNS = ("name", "sponsor", "manager", "total")`; docstrings
- [x] 1.2 `dialogs.py`: delete `ColumnsDialog` + unused imports
- [x] 1.3 `overview.py` / `project_detail.py`: call sites without button/dialog params; drop `columns_button` alias and `column_config.retranslate()` calls; overview content-fit (`stretch_last=False`)
- [x] 1.4 i18n: pybabel extract/update, purge obsolete "Columns"/"Configure columns", compile both domains

## 2. Specs

- [x] 2.1 Merge deltas into project-management, app-shell, line-item-estimation main specs

## 3. Tests

- [x] 3.1 `tests/test_overview.py`: replace dialog/reorder tests with fixed-column tests (no button, not movable, Name/Sponsor/Project manager/Total visible, CBS+Location hidden, stored config ignored); keep width drag/persist tests, rework the identity test to a restart test
- [x] 3.2 `tests/test_project_detail.py`: drop the `_configurable` assertion
- [x] 3.3 Targeted modules (145 passed), then exactly one full suite run (451 passed)

## 4. Workflow

- [x] 4.1 validate, sync specs, archive the change, single commit referencing `overview-fixed-columns`
