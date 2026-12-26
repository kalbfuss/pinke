# Tasks: tabbed-gui

## 1. Creation dialogs

- [x] 1.1 Create `src/pinke/dialogs.py` with `ProjectDialog` (name input, template combo defaulting to the built-in SIA BKP template, error label, Ok/Cancel button box) whose accept logic validates via the shared rules and keeps the dialog open on `ValidationError`; fully docstringed; verify with new tests in `tests/test_dialogs.py` covering successful creation input and empty-name rejection
- [x] 1.2 Add `LineItemDialog` to `src/pinke/dialogs.py` (description, CBS-code combo with indented entry labels, quantity, unit price, error label, button box) with the same validation behavior; verify with tests covering valid input and invalid quantity/price rejection

## 2. Full-width tables

- [x] 2.1 Set `horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)` in `make_table()` in `src/pinke/app.py` so every table stretches its columns; verify with a test asserting the resize mode on a created table

## 3. Tabbed main window shell

- [x] 3.1 Replace the `QStackedWidget` in `MainWindow` with a closable/movable `QTabWidget`, remove the overview tab's close button, and add tab registries plus `show_overview()`, `open_project(project)`, `open_cbs_overview()`, `open_template(template)` that focus an existing tab or create a new per-tab screen instance; verify with tests: opening two projects yields two tabs, reopening one focuses the existing tab, the overview tab cannot be closed
- [x] 3.2 Handle tab lifecycle edge cases in `MainWindow`: closing a tab unregisters and deletes its widget, deleting a project/template with an open tab closes that tab, and detail screens emit `title_changed(str)` so renamed templates update their tab text; verify with tests for each case
- [x] 3.3 Rebuild the toolbar on tab change with icon `QAction`s (QStyle standard pixmaps, labels as tooltips) per active view per the app-shell delta spec, and update the menu actions (New project opens `ProjectDialog`, CBS templates focuses the CBS overview tab); remove the Back actions and `go_back()` methods; verify with tests asserting icon actions per active tab and the menu behavior

## 4. Project overview as a table

- [x] 4.1 Rework `ProjectListScreen` into a `QTableWidget` (columns "Project", "CBS template", whole-row selection, row-to-id mapping), remove the per-row Open/Delete buttons and the inline name/template form, connect double-click to `open_project`, and make the toolbar Delete act on the selected row with the existing confirmation; verify with tests: projects listed by name, double-click opens the project tab, delete removes the selected project after confirmation
- [x] 4.2 Wire the overview's Add project action to `ProjectDialog` and refresh the table after creation; verify with a test that confirming the dialog adds a project row

## 5. Project detail without input row

- [x] 5.1 Remove the line-item input row from `ProjectDetailScreen` and add an Add item toolbar action that opens `LineItemDialog`, adding the line item on accept and refreshing table and total; verify with tests: no input row exists, dialog-confirmed add shows the new row and updates the total, invalid input keeps the dialog open with an error

## 6. CBS views as tabs

- [x] 6.1 Connect double-click on the CBS overview template table to `open_template` (opens or focuses the template's editor tab) while keeping single-click selection for the toolbar actions; verify with a test that double-clicking a template row opens its editor tab

## 7. Integration

- [x] 7.1 Run the full test suite (`env -u LD_LIBRARY_PATH .venv/bin/python -m pytest`) and fix any regressions; verify all tests pass
- [x] 7.2 Start the app (`env -u LD_LIBRARY_PATH .venv/bin/pinke`) and manually verify: icon toolbar, permanent overview tab, two projects open in separate tabs, Add project dialog, double-click opens project/template, full-width tables; verify the app starts without errors and each behavior works

## Workflow follow-up

- Commit the implementation in one git commit referencing the change name (e.g. `feat: tabbed-gui ...`).
- Sync specs with `openspec-sync-specs` and archive with `openspec-archive-change` after implementation.
