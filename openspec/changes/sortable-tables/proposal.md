# Proposal: sortable-tables

## Why

Tables currently show rows in their natural order only. Users want to rank
projects by total cost, find the most expensive line items, or group templates
by kind without scanning every row manually.

## What Changes

- The project overview, line-item, and CBS template tables become sortable by
  clicking a column header: the first click sorts ascending by that column's
  content, clicking the same header again sorts descending, and the active
  sort column and direction are shown by an arrow in the header.
- Numeric columns (the right-aligned ones: Qty, Unit price, Total) compare by
  numeric value, so 2 sorts before 10; text columns compare lexicographically.
- The initial (unsorted) order is unchanged until the first header click, and
  an active sort is re-applied when the table's data refreshes.
- The CBS entry table is explicitly NOT sortable: it stays in tree order with
  its hierarchy indentation, and its header sections are not clickable.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `app-shell`: new requirement for click-to-sort tables with direction
  toggle, header arrow indicator, content-aware (numeric vs. text) comparison,
  and the explicit exclusion of the CBS entry table.

## Impact

- `src/pinke/app.py`: a small `TableSort` helper (sort state, header-click
  toggle, indicator) wired into `ProjectListScreen`, `ProjectDetailScreen`,
  and `CbsManagerScreen`; their row-id lists are kept in display order so
  selection, double-click, and delete keep acting on the correct row.
- `tests/test_app.py`: sorting behavior tests.
- No changes to `dialogs.py`, `models.py`, `storage.py`, `validation.py`, or
  the database schema.
