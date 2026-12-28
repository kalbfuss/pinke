# Design

## Context

`uniform-column-padding` pads cells via `QAbstractItemView::item { padding }`.
Header sections are `QHeaderView::section`; a first probe with centered header
labels showed no effect (symmetric padding is invisible on centered text), but
pinke aligns header labels left/right per column type, and a second probe with
left/right-aligned labels confirmed the `QHeaderView::section { padding }` rule
insets the label (~6-8 px with N=8).

## Decisions

- Rename `uistyle.apply_cell_padding` to `apply_table_padding`; its
  stylesheet gains `QHeaderView::section { padding: 0 CELL_PADDING_SIDE px; }`
  next to the existing item rule. One constant, one helper — cells and
  header sections get the identical padding in every table/tree.
- Same application points as before: `make_table`, `ConfiguredTree`, and the
  allocation table in panels.py (the stylesheet cascades to each view's
  header). Vertical headers are hidden everywhere, so the section rule only
  affects the visible horizontal headers.
- `ColumnWidths.CELL_PADDING = 2 * CELL_PADDING_SIDE + 12` already covers the
  padded header label in the content-based minimum, so minimum widths need
  no change.
- Resize behavior untouched (stretch tables stay draggable/persisted; the
  line-item tree stays content-fit with snap-back).

## qt-ui-design skill notes

- §1 Proximity/Similarity: header and cells share the same inset, so each
  column reads as one unit. §2 WCAG: more whitespace, no contrast/focus impact.
- Tests assert the applied stylesheet rules and computed minimums
  (behavior), not rendered pixels.
- Non-applicable: motion, typography, colour tokens, RTL, AI sections.
