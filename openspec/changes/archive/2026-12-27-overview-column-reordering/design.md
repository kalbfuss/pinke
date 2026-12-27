# Design

## Movable header sections (app.py, ProjectListScreen)

- `header.setSectionsMovable(True)` on the overview tree. Logical column
  indices stay stable (registry order); only the visual order changes, so
  cell data, sorting (`sectionClicked` emits logical indices), visibility
  (`setSectionHidden` takes logical indices), and retranslation keep working
  unchanged. Qt moves a section's cells together with its header.
- `sectionMoved(logical, old, new)` connects to `_on_section_moved`, which
  enforces the Name-first invariant: when the Name column's visual index is
  not 0 (dragged away, or another column dragged to the front), it is moved
  back to visual 0 inside a `_moving_name` guard against the nested
  `sectionMoved` emission. The handler then persists the order and calls
  `column_widths.refresh_layout()` because the absorbing column may have
  changed.
- The listener is connected AFTER the construction-time order restore, so
  restoring never triggers the handler.

## Order persistence (app.py)

- `OVERVIEW_ORDER_SETTING_KEY = "columns/overviewOrder"`: comma-separated
  column keys in visual order, including hidden columns (they keep their
  visual slot, verified against Qt).
- `_column_order_keys()` sanitizes the stored value: known keys only,
  deduplicated, missing keys appended in registry order, Name forced first;
  an absent setting yields the registry order.
- `_apply_column_order()` moves each section to its target visual position
  left to right (selection-sort style; already-placed sections are not
  disturbed). Runs at construction before `ColumnWidths` exists.
- `_save_column_order()` writes all columns sorted by `visualIndex`.

## Identity-based width persistence (app.py, ColumnWidths)

- New optional constructor argument `column_keys: list[str] | None`. When
  provided (the overview passes the registry keys in logical order), widths
  are stored as "key:width" pairs; when None, the legacy positional format
  is kept unchanged for all other tables.
- `_parse_keyed_widths()`: rejects malformed pairs, unknown keys, and
  non-positive widths (an old positional value fails parsing and is ignored
  once — accepted migration behavior, widths are recaptured).
- `_save()` writes the visible columns except the last in VISUAL order (the
  layout-controlled absorber is not persisted); `_switch_and_apply()`
  applies keyed widths to their logical index (hidden columns keep the
  width for when they are shown).
- `_visible_columns()` now returns the visible indices sorted by
  `visualIndex`, so `_relayout` absorbs into the visually last visible
  column, `_on_section_resized` ignores drags of that column, and the
  legacy positional lists stay aligned with the visual order they were
  written in.
- New public `refresh_layout()` invalidates the minimums and schedules a
  layout pass (used after reordering).
- Captured stretch widths are stored keyed as well (`_capture_widths`).

## Construction order (app.py)

1. Tree with all six columns, `TreeSort`.
2. `setSectionsMovable(True)`, `_moving_name = False`.
3. `_apply_column_order()` (restore; no listener connected yet).
4. `_apply_column_visibility()` (before `ColumnWidths` validates widths).
5. `ColumnWidths(..., right_strip=..., column_keys=...)`.
6. Connect `sectionMoved`; create and place the gear button.

## Out of scope

- No reordering in the Columns dialog (drag only).
- No per-column identity persistence for the other tables (their columns
  never move; legacy format retained).
- No new user-visible texts (no i18n cycle needed).
