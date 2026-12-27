# Proposal

## Why

The line-item tree (the project costs view) shows two text columns:
"Description" (the CBS entry's title on entry rows) and "Details" (the line
item's own text on item rows). Item rows leave "Description" empty, so the
item's text sits in a separate column that is usually hidden by default and
duplicates the panel's "Details" field visually. Merging the item's text into
the "Description" column makes each row self-contained: entry rows show
the entry title, item rows show their own text.

## What Changes

- **Remove the "Details" column** from the line-item tree: the
  `details` key leaves `ITEM_COLUMNS` and `DEFAULT_ITEM_COLUMNS` in
  `ui_columns.py`; all later column indices shift down by one (qty 3→2,
  price 4→3, total 5→4, currency 6→5, total_default 7→6). Column keys stay
  stable for the remaining columns, so persisted column configurations keep
  working; a stored configuration still naming `details` is ignored.
- **Item rows show their text in "Description"**: `ProjectDetailScreen.refresh()`
  puts `line_item.description` into the Description column (index 1)
  instead of the removed Details column. Entry rows are unchanged (entry
  title in Description).
- The line-item detail panel keeps its "Details" field (same
  `description` data); only the tree column is removed.

## Capabilities

### New Capabilities
(none)

### Modified Capabilities
- `line-item-estimation`: "Show the CBS code with each line item" and
  "Show line items in a hierarchical CBS view" — the items tree no longer
  has a Details column; line-item rows carry their text in the Description
  column. "Configure the line-item table columns" — stored configurations
  naming the removed `details` key are ignored.

## Impact

- `src/pinke/ui_columns.py`: `ITEM_COLUMNS` / `DEFAULT_ITEM_COLUMNS` lose the
  `details` entry; docstrings updated.
- `src/pinke/project_detail.py`: `refresh()` builds 7-cell rows with the
  item's description in column 1.
- `src/pinke/i18n.py`: drop the `tr("Details")` ITEM_COLUMNS header
  declaration (the msgid stays via the panel's field label).
- `tests/test_project_detail.py`, `tests/test_exchange_rates.py`,
  `tests/test_main_window.py`: updated column indices/header lists.
- Spec `line-item-estimation` updated.
