# Design

## Context

Cell text is drawn by the item delegate with only its small built-in margin
(~5 px per side in the offscreen/fusion style), so in narrow, content-fitted
columns adjacent contents nearly touch. `ColumnWidths.CELL_PADDING = 12` is
the only width-side slack today. Qt stylesheets cannot pad `QHeaderView::section`
(verified empirically: the rule has no effect), but `QAbstractItemView::item
{ padding: 0 Npx; }` is honored and *adds* to the delegate margin (measured:
5 px -> 13 px with N=8).

## Decisions

- `uistyle.py` gains `CELL_PADDING_SIDE = 8` and
  `apply_cell_padding(view)`, which sets
  `QAbstractItemView::item { padding: 0 8px; }` on the view. One constant,
  one helper: uniform by construction.
- Applied at every columned view's construction: `make_table` (ui_tables.py;
  covers the CBS template/entry tables and all dialog tables),
  `ConfiguredTree.__init__` (ui_trees.py; covers overview, items tree,
  subproject/phase list trees), and the allocation table in panels.py.
  Per-view (not app-wide) so non-item widgets keep the native style untouched.
- `ColumnWidths.CELL_PADDING` becomes `2 * CELL_PADDING_SIDE + 12`: the
  stylesheet padding on both sides plus the previous 12 px (delegate margin
  + rounding slack), so the measured minimum always covers the padded text.
- Resize behavior is deliberately untouched: stretch-mode tables keep
  Interactive sections, drag clamping at the (now padding-aware) minimum, and
  persisted widths; the line-item tree keeps content-fit snap-back
  (`item-table-content-fit-columns`). The user's ability to change column
  widths is preserved exactly as before.
- Header sections are not padded (stylesheet padding on `::section` has no
  effect); header labels keep their style default, which the minimum width
  still covers via CELL_PADDING.

## qt-ui-design skill notes

- §1 Proximity/Similarity + Aesthetic-Usability: uniform cell padding gives
  columns breathing room and a consistent look across all tables.
- §1.5 text expansion: the padding is fixed px but the minimum-width
  computation already re-measures translated texts, so longer German
  strings still fit.
- §2 WCAG: padding increases effective target/whitespace; no contrast or
  focus changes. Tests assert applied configuration and computed widths
  (behavior), not rendered pixels.
- Non-applicable: motion, typography scale, colour tokens, RTL, AI sections.
