# Design

## Context

After the previous change the items tree already has fixed columns
(`ColumnConfig(configurable=False)`). This change removes the last
configuration UI: the overview's gear button + `ColumnsDialog`. Both tables
then share one fixed-columns behavior, so the `configurable` flag and the
whole button/dialog/order machinery in `ColumnConfig` become dead code and are
removed completely.

## Decisions

- **`ColumnConfig` slimmed down**: keeps the column registry, applies the
  fixed `default_visible` set at construction (stored
  `columns/<key>Visible`/`...Order` settings are ignored, never rewritten),
  sets `setSectionsMovable(False)`, and owns the `ColumnWidths`
  (`right_strip=0`, no gear button). Removed: gear button, `ColumnsDialog`
  path, `sectionMoved` order persistence, `open_dialog`, `_apply_configuration`,
  `eventFilter`/`_place_button`, `retranslate`, `COLUMNS_BUTTON_STRIP`,
  the `sort` clear-on-hidden guard (sort state is session-only and a
  hidden sort column can no longer occur), and the `on_change` callback.
  `visible_keys()` returns the fixed set; `order_keys()` is dropped (nothing
  reorders anymore).
- **Overview visible columns**: `DEFAULT_OVERVIEW_COLUMNS =
  ("name", "sponsor", "manager", "total")`; CBS (1) and Location (4) are
  always hidden. Registry `OVERVIEW_COLUMNS` unchanged (stable indices,
  keyed widths).
- **Overview widths become content-fit** (`stretch_last=False`, like the
  items tree): every visible column is content plus `CELL_PADDING` (the
  spacing allowance to neighboring columns), every column is draggable and
  persisted by key under `columns/overview`, restored on restart. This
  matches the request "width adapted to the content plus sufficient
  margin, user-adjustable, persisted" — in the old stretch mode the last
  column was layout-controlled and not persisted.
- **`ColumnsDialog` deleted** from dialogs.py; msgids "Columns" and
  "Configure columns" become unused → pybabel extract/update purges them
  from the catalogs (test_i18n asserts no obsolete entries), recompile .mo.
- **Specs**: project-management drops the two configuration/reorder
  requirements and gains "Fixed columns of the project overview"; app-shell's
  full-width requirement extends its exemption to the overview;
  line-item-estimation's fixed-columns requirement drops the "overview
  keeps its configurable columns" parenthetical.

## Non-applicable qt-ui-design sections

Motion, embedded, and AI-specific sections do not apply. The remaining header
drag interaction and content-measured widths keep text expansion and minimum
target behavior intact.

## Risks

- Tests referencing `overview.columns_button`, `ColumnsDialog`, or header
  reordering must be reworked (width drag/persist tests stay valid).
- `test_window_resize_does_not_save_column_widths` stays valid: in
  content-fit mode a mere window resize persists nothing.
