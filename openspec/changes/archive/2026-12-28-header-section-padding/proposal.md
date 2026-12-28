# Proposal

## Why

`uniform-column-padding` pads only the cells (`QAbstractItemView::item`);
the header sections (`QHeaderView::section`) keep the style's small default
inset, so header labels sit closer to the column edges than cell contents.
The padding should cover the header rows too, for a uniform look.

## What Changes

- `uistyle.apply_cell_padding` is renamed to `apply_table_padding` and its
  stylesheet gains `QHeaderView::section { padding: 0 <N>px; }` next to the
  item rule (verified empirically: the section rule insets left/right-aligned
  header labels; `CELL_PADDING_SIDE` stays the single shared constant).
  Applied at the same places as before (`make_table`, `ConfiguredTree`,
  allocation table), so every table/tree header is padded uniformly.
- `ColumnWidths.CELL_PADDING` already covers the padding on both sides, so
  padded header labels still fit the content-based minimum width.
- Column resizing is untouched.
- Spec: app-shell's "Uniform padding inside table cells" requirement is
  modified to cover header sections and gains a header-padding scenario.

## Capabilities

### Modified Capabilities
- `app-shell`: "Uniform padding inside table cells" now also covers header
  sections.

## Impact

- `src/pinke/uistyle.py` (renamed helper, extended stylesheet)
- `src/pinke/ui_tables.py`, `src/pinke/ui_trees.py`, `src/pinke/panels.py` (call-site rename)
- `src/pinke/ui_columns.py` (comment)
- `openspec/specs/app-shell/spec.md`
- `tests/test_project_detail.py` (padding test asserts the section rule too)
