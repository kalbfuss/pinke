# Design

## Context

`uniform-column-padding` + `header-section-padding` added stylesheet padding
to `QAbstractItemView::item` and `QHeaderView::section`. Measured on the real
display and offscreen: the padding adds to the style's own margins — the
header label ends up at ~10 px inset, the cell text at ~13 px — so the visible
column edges of header and content do not line up. QTreeView draws no vertical
grid in the content, so the text edges are the only visible "boundaries".

## Decisions

- Remove the stylesheet padding completely: delete
  `uistyle.apply_table_padding` and `CELL_PADDING_SIDE` plus all call sites
  (`make_table`, `ConfiguredTree`, allocation table). Header and cells then
  use the style's default insets again, and the section boundaries — shared
  by header and viewport — are the only column boundaries.
- The spacing becomes width-based: `ColumnWidths.CELL_PADDING = 24` px of
  slack added to the measured content width (header label + cell texts +
  tree indentation). For content-fit columns the gap between two neighboring
  column texts is therefore ~24 px; for stretch tables it floors the
  drag clamp, so a column can never be dragged narrower than its content
  plus allowance.
- Resizability is untouched: stretch tables stay Interactive with persisted
  widths; the items tree stays content-fit (stretch_last=False) with snap-back.
- 24 px was chosen as "sufficient distance" (≈12 px per side); the value is a
  single constant in `ColumnWidths`.

## qt-ui-design skill notes

- §1 Proximity/Similarity: the width-based gap separates neighboring columns
  without touching text rendering, so header and content edges coincide.
- §2 WCAG: no contrast/focus impact; larger effective whitespace around
  cell contents.
- Tests assert computed minimums and resize behavior (behavior), not pixels.
- Non-applicable: motion, typography, colour tokens, RTL, AI sections.
