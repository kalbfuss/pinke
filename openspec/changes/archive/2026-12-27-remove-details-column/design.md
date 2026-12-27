# Design

## Context

The line-item tree (`project-items` columns in `ui_columns.py`) has eight
columns: code, description, details, qty, price, total, currency,
total_default. In `ProjectDetailScreen.refresh()` entry rows put the CBS
entry's localized title in `description` (index 1) and leave `details`
(index 2) empty; item rows leave `description` empty and put the line item's
own text (`LineItem.description`) in `details`. The panel's "Details" field
edits the same `LineItem.description`, so the tree column is a pure display
duplicate.

## Goals / Non-Goals

**Goals:** remove the `details` column from the items tree and render each
line-item row's text in the Description column; keep all other column keys
and their persisted configuration stable.

**Non-Goals:** changing the data model (`LineItem.description` stays the
single text field), the detail panel's "Details" field, sorting, or the
conversion columns.

## Decisions

1. **Remove the registry entry, let indices shift.** `details` is deleted
   from `ITEM_COLUMNS` and `DEFAULT_ITEM_COLUMNS`; later columns shift
   (qty 2, price 3, total 4, currency 5, total_default 6). All index uses go
   through `ITEM_COLUMN_INDEX`, so only the `refresh()` cell tuples and
   tests reference raw indices. Keeping the key would leave an empty
   column; shifting is cleaner and the keyed width/order persistence
   (`columns/project-items*`) filters unknown keys, so stored configs
   naming `details` are ignored gracefully and widths fall back to stretch
   once for that table.
2. **Description column carries the item text.** Item rows become
   `(display_code, line_item.description, qty, price, total, currency,
   total_default)`; entry rows keep `(code, title, "", "", "", "", total)`
   — Description shows the entry title on entry rows and the item's own text
   on item rows.
3. **i18n:** remove the `tr("Details")` line from the ITEM_COLUMNS header
   declarations in `i18n.py`. The msgid "Details" itself remains in the
   catalogs because the panel's field label still uses it; no pot/po change is
   needed beyond the declaration list.

## Risks / Mitigations

- Persisted column order/visibility/widths containing `details`:
  `ColumnConfig.visible_keys()`/`order_keys()` filter to known keys and
  `_parse_keyed_widths()` rejects unknown keys (falls back to stretch) —
  no crash, no stale column.
- Tests referencing raw column indices (2..7) must move to 1..6.
