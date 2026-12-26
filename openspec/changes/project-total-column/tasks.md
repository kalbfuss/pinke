# Tasks: project-total-column

## 1. Total column in the project overview

- [x] 1.1 Add a "Total" column to the project overview table in `ProjectListScreen` (header list and per-row values via the existing `Storage.project_total`, formatted with `format_amount`); verify with tests: a project with line items of 2 x 50.00 and 3 x 10.50 shows 131.50 in its row, an empty project shows 0.00
- [x] 1.2 Refresh the overview rows when the overview tab becomes active in `MainWindow` (tab-change handler), so the totals reflect edits made in project tabs; verify with a test: change line items in a project tab, switch back to the overview tab, and the Total column shows the updated total

## 2. Integration

- [x] 2.1 Run the full test suite (`env -u LD_LIBRARY_PATH .venv/bin/python -m pytest`) and fix any regressions; verify all tests pass
- [x] 2.2 Start the app (`env -u LD_LIBRARY_PATH .venv/bin/pinke`) and verify the Total column shows per-project totals and updates after edits in a project tab; verify the app starts without errors

## Workflow follow-up

- Commit the implementation in one git commit referencing the change name (e.g. `feat: project-total-column ...`).
- Sync specs with `openspec-sync-specs` and archive with `openspec-archive-change` after implementation; the completed `tabbed-gui` change still needs its sync and archive too.
