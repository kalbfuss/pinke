# Proposal

## Why

Column contents currently sit almost flush against the column edges (only
the item delegate's small built-in margin), so adjacent columns visually
"stick together", especially in the content-fitted line-item table. All
tables and trees should give their cells a uniform, slightly larger
horizontal padding for a consistent look.

## What Changes

- A shared constant `CELL_PADDING_SIDE` (px per side) in `uistyle.py` plus a
  helper `apply_cell_padding(view)` that sets the stylesheet rule
  `QAbstractItemView::item { padding: 0 <N>px; }` on a table/tree view.
  Applied in `make_table` (all plain tables incl. dialog tables),
  `ConfiguredTree` (overview, items tree, subproject/phase list trees), and
  the line-item panel's allocation table — every columned view gets the same
  padding.
- `ColumnWidths.CELL_PADDING` (the content-based minimum width slack)
  accounts for the visual padding: minimum = text + 2 * CELL_PADDING_SIDE +
  the previous delegate-margin slack, so padded content is always fully shown.
- Column resizing by dragging header boundaries is unchanged: stretch-mode
  tables (overview, CBS tables) stay user-resizable and persisted; the
  line-item table stays content-fitted with drag snap-back (per
  `item-table-content-fit-columns`).
- Spec: app-shell gains a "Uniform padding inside table cells" requirement.
  Tests assert the uniform padding is applied to all views and that minimum
  widths include it.

## Capabilities

### Added Capabilities
- `app-shell`: uniform horizontal padding inside every table/tree cell, with
  the padding included in content-based minimum column widths; column
  resizing stays available as before.

## Impact

- `src/pinke/uistyle.py` (constant + apply helper)
- `src/pinke/ui_tables.py` (`make_table` applies the padding)
- `src/pinke/ui_trees.py` (`ConfiguredTree` applies the padding)
- `src/pinke/panels.py` (allocation table applies the padding)
- `src/pinke/ui_columns.py` (CELL_PADDING includes the visual padding)
- `openspec/specs/app-shell/spec.md`
- `tests/` (uniform-padding and minimum-width tests)
