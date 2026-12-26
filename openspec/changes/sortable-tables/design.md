# Design: sortable-tables

## Context

All tables are `QTableWidget` built by `make_table`/`set_table_rows` in
`src/pinke/app.py`. Each screen keeps a parallel row-id list (`_project_ids`,
`_item_ids`, `_template_ids`, `_entry_ids`) where `ids[row]` maps the visible
row to its model id; selection, double-click, and delete all rely on that
mapping. The alignment change added `table.numeric_columns` (the right-aligned
columns). See proposal.md for motivation and the delta spec for the required
behavior.

## Goals / Non-Goals

**Goals:**
- Click-to-sort with direction toggle and header arrow on the overview,
  line-item, and CBS template tables.
- Content-aware comparison: numeric columns by value, text columns
  lexicographically.
- Existing row-id mapping keeps working under any sort order.

**Non-Goals:**
- The CBS entry table stays unsorted in tree order (per user decision).
- No persistent sort state across app restarts; no multi-column sorting.
- No changes to storage, models, or dialogs.

## Decisions

### 1. Manual sorting via a `TableSort` helper instead of Qt native sorting
`QTableWidget.setSortingEnabled(True)` reorders the model behind the screens'
backs: the parallel row-id lists would no longer match the visible rows, so
selection, double-click, and delete would act on the wrong records unless all
three screens were refactored to read ids from item data. Native sorting also
applies an immediate sort by column 0 when enabled, changing today's natural
initial order. Chosen instead: a small `TableSort` class per sortable screen
that owns the sort state (column, descending), toggles it on
`horizontalHeader().sectionClicked`, and re-sorts in `refresh()` by reordering
the rows AND the id list together — so `ids[row]` always matches the visible
row and no selection logic changes. The header arrow is rendered natively via
`setSortIndicator`/`setSortIndicatorShown`.

### 2. `TableSort.apply(rows, ids)` keeps rows and ids in display order
`apply` returns the rows and ids reordered by the active sort (stable sort, so
equal keys keep their natural order) and updates the header indicator; with no
active sort it hides the indicator and returns the input unchanged. Screens
call it in `refresh()` right before `set_table_rows`, so an active sort
survives data changes and the initial order is untouched until the first
click.

### 3. Content-aware sort keys
The sort key is `float(value)` for columns in `table.numeric_columns` and
`str(value)` otherwise. Numeric columns always hold `format_amount`/`(:g)`
output, so the float parse is safe. CBS codes are text columns and sort
lexicographically.

### 4. Entry table headers are not clickable
`make_table` gains a `sortable: bool = True` parameter; the CBS entry table is
created with `sortable=False`, which sets `horizontalHeader().setSectionsClickable(False)`
and gets no `TableSort` instance. Visual affordance matches behavior.

## Risks / Trade-offs

- [Lexicographic text sort orders codes like "10" before "2"] → accepted:
  CBS codes are hierarchy labels, not quantities; numeric columns (the ones
  users rank by) compare numerically.
- [Sort state lives per screen instance] → each project tab sorts
  independently; accepted as sensible default, no persistence across restarts.
- [Manual re-sort on every refresh] → tables are small (desktop cost
  estimation); negligible cost.

## Migration Plan

No data migration; UI-only. Roll back with `git revert` of the change commit.

## Open Questions

None.
