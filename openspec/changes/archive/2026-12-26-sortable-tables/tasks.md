# Tasks: sortable-tables

## 1. Sort helper and table wiring

- [x] 1.1 Add a `TableSort` helper class to `src/pinke/app.py` (sort state, header-click toggle between ascending/descending, `apply(rows, ids)` returning display-ordered rows and ids plus header arrow indicator, numeric columns comparing as float) and a `sortable` parameter on `make_table` (entry table created with `sortable=False`); verify with tests: first header click sorts ascending with arrow, second click descending, clicking another column switches ascending, numeric Qty sort places 2 before 10, clicking the entry table header changes nothing
- [x] 1.2 Wire `TableSort` into `ProjectListScreen`, `ProjectDetailScreen`, and `CbsManagerScreen` so `refresh()` applies the active sort to rows and row-id lists together; verify with tests: after sorting, selection/double-click/delete still act on the correct record, and an active sort survives adding a line item

## 2. Integration

- [x] 2.1 Run the full test suite (`env -u LD_LIBRARY_PATH .venv/bin/python -m pytest`) and fix any regressions; verify all tests pass
- [x] 2.2 Start the app (`env -u LD_LIBRARY_PATH .venv/bin/pinke`) and verify on the display: header click sorts ascending with arrow, second click descending, numeric columns sort by value, entry table stays in tree order; verify the app starts without errors

## Workflow follow-up

- Commit the implementation in one git commit referencing the change name (e.g. `feat: sortable-tables ...`).
- Sync specs with `openspec-sync-specs` and archive with `openspec-archive-change` after implementation.
