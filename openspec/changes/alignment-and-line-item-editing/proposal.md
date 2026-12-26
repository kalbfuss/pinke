# Proposal: alignment-and-line-item-editing

## Why

All table cells are currently left-aligned, so numeric amounts are hard to
scan and compare. Line items also cannot be edited in the UI at all, although
the line-item-estimation spec requires editing — users cannot correct a typo
without deleting and re-adding the item.

## What Changes

- Text columns are left-aligned and numeric columns are right-aligned in every
  table; each column header follows the alignment of its column's content.
  Numeric columns are Qty, Unit price, and Total in the line-item table and
  Total in the project overview; all other columns (including CBS code) are
  text columns.
- The project overview column "CBS template" is renamed to "CBS".
- Double-clicking a line-item row in a project detail tab opens a modal edit
  dialog with the same fields as the Add item dialog, prefilled with the
  item's current values; confirming applies the changes under the same
  validation rules as adding.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `app-shell`: new cross-cutting requirement for column alignment (text left,
  numbers right, headers matching their content).
- `project-management`: the project overview table's columns are named
  Project, CBS, and Total.
- `line-item-estimation`: editing a line item happens in a dialog opened by
  double-clicking its row.

## Impact

- `src/pinke/app.py`: per-column alignment in `make_table`/`set_table_rows`,
  header rename, double-click handler on the line-item table.
- `src/pinke/dialogs.py`: `LineItemDialog` gains an edit mode (prefilled
  fields, update instead of insert).
- `tests/test_app.py`, `tests/test_dialogs.py`: alignment, rename, and edit
  flow tests.
- No changes to `models.py`, `storage.py`, `validation.py`, or the database
  schema; `Storage.update_line_item` already exists with full validation.
