# Proposal

## Why

The stylesheet cell/header padding (`uniform-column-padding`,
`header-section-padding`) makes header labels and cell texts sit at
different insets (the padding adds to the style's own header margin in the
header but to the delegate margin in the cells), so the visible column
edges of header and content do not line up. The spacing should come from
the column width alone.

## What Changes

- Remove the stylesheet padding entirely: `uistyle.apply_table_padding` and
  `CELL_PADDING_SIDE` are deleted, and the call sites in `make_table`,
  `ConfiguredTree`, and the allocation table go away. Cells and header
  sections keep the style's default insets, so header and content share
  the same boundaries again.
- `ColumnWidths.CELL_PADDING` becomes a plain width-based slack again
  (24 px total added to the measured content width): the content-based
  minimum column width = header label / cell texts + spacing allowance, so
  content is fully visible and neighboring columns keep sufficient distance.
  Columns never become narrower than their content.
- Column resizing is unchanged and stays available: stretch-mode tables
  remain draggable (clamped at the content minimum, persisted); the
  line-item table stays content-fitted with drag snap-back.
- Spec: app-shell removes "Uniform padding inside table cells" and adds
  "Column width provides the spacing between columns"; line-item-estimation's
  content-fit requirement is reworded from padding to the spacing allowance.

## Capabilities

### Modified Capabilities
- `app-shell`: padding requirement removed, width-based spacing requirement added.
- `line-item-estimation`: content-fit requirement now references the spacing
  allowance instead of cell padding.

## Impact

- `src/pinke/uistyle.py` (padding helper/constant removed)
- `src/pinke/ui_tables.py`, `src/pinke/ui_trees.py`, `src/pinke/panels.py` (call sites removed)
- `src/pinke/ui_columns.py` (CELL_PADDING = 24, plain slack)
- `openspec/specs/app-shell/spec.md`, `openspec/specs/line-item-estimation/spec.md`
- `tests/test_project_detail.py`, `tests/test_overview.py` (padding tests reworked)
