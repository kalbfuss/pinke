# Tasks: alignment-and-line-item-editing

## 1. Column alignment and header rename

- [x] 1.1 Extend `make_table`/`set_table_rows` in `src/pinke/app.py` with an explicit numeric-column list (per design: cell alignment per column type, header items matching), and declare the numeric columns at the call sites (overview Total; line items Qty, Unit price, Total); verify with tests asserting cell and header alignment for text and numeric columns in the overview and line-item tables
- [x] 1.2 Rename the project overview header "CBS template" to "CBS" in `ProjectListScreen`; verify with a test asserting the headers are ["Project", "CBS", "Total"]

## 2. Line-item edit dialog

- [x] 2.1 Add an edit mode to `LineItemDialog` in `src/pinke/dialogs.py` (optional `item` parameter: title "Edit item", prefilled fields, accept updates via `Storage.update_line_item`); verify with tests in `tests/test_dialogs.py`: fields prefilled from the item, a valid edit persists and an invalid edit is rejected with an error and leaves the item unchanged
- [x] 2.2 Wire double-click on the line-item table in `ProjectDetailScreen` to open the edit dialog for the row's item and refresh on accept; verify with a test: double-clicking a row opens the dialog (monkeypatched exec), confirming changes updates the row and the project total

## 3. Integration

- [x] 3.1 Run the full test suite (`env -u LD_LIBRARY_PATH .venv/bin/python -m pytest`) and fix any regressions; verify all tests pass
- [x] 3.2 Start the app (`env -u LD_LIBRARY_PATH .venv/bin/pinke`) and verify on the display: numeric columns and headers right-aligned, text columns left-aligned, "CBS" header, double-click edit dialog updates a line item; verify the app starts without errors

## Workflow follow-up

- Commit the implementation in one git commit referencing the change name (e.g. `feat: alignment-and-line-item-editing ...`).
- Sync specs with `openspec-sync-specs` and archive with `openspec-archive-change` after implementation.
