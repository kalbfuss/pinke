# Tasks

## 1. Remove the details column from the registry

- [x] 1.1 `ui_columns.py`: remove `("details", "Details", False)` from `ITEM_COLUMNS` and `"details"` from `DEFAULT_ITEM_COLUMNS`; update docstrings.
- [x] 1.2 `i18n.py`: drop the `tr("Details")` ITEM_COLUMNS header declaration.

## 2. Render the item text in the Description column

- [x] 2.1 `project_detail.py`: `refresh()` item rows put `line_item.description` in column 1 and build 7-cell tuples; entry rows build 7-cell tuples.

## 3. Tests

- [x] 3.1 Update `test_project_detail.py`, `test_exchange_rates.py`, `test_main_window.py` to the new indices/header lists.
- [x] 3.2 Run touched modules, then the full suite.

## 4. Specs, archive, commit

- [x] 4.1 Sync delta spec (line-item-estimation), validate, archive, one commit.
