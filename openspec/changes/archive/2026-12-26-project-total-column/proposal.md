# Proposal: project-total-column

## Why

Users currently have to open every project to see what it costs. Showing the
total cost per project directly in the project overview lets users compare
projects at a glance without opening a single tab.

## What Changes

- The project overview table gains a "Total" column showing each project's
  total cost (the sum of quantity x unit price over its line items), formatted
  as a currency amount with two decimal places.
- The overview refreshes its rows when the overview tab is displayed, so the
  totals stay current after line items were changed in a project tab.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `project-management`: the project overview table gains a Total column with
  the per-project total cost, kept up to date when the overview is shown.

## Impact

- `src/pinke/app.py`: `ProjectListScreen` (extra column, per-row totals via the
  existing `Storage.project_total`) and `MainWindow` (refresh the overview when
  its tab becomes active).
- `tests/test_app.py`: tests for the new column and the refresh behavior.
- No changes to `models.py`, `storage.py`, `validation.py`, or the database
  schema; `Storage.project_total` already computes the per-project total.
- Builds on the implemented `tabbed-gui` change (the tabbed project overview);
  its delta adds a new requirement so the two changes do not conflict at
  archive time.
