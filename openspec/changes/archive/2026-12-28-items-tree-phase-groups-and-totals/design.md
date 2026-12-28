# Design: items-tree-phase-groups-and-totals

## Approach
- `src/pinke/ui_columns.py`: drop the `total_default` ("Total") entry from
  `ITEM_COLUMNS`; `DEFAULT_ITEM_COLUMNS` becomes code, description, currency.
  Stored column configs naming removed keys (`details`, `total_default`) are
  already dropped by `visible_keys()`/`order_keys()`.
- `src/pinke/ui_trees.py` `GroupHeaderBand`: paint spans with the window
  background color (same gray as the other captions) and `WindowText` label;
  add a `group_clicked(int)` signal emitted on mouse release inside a span,
  a pointing-hand cursor over spans, and a small painted triangle per span
  showing collapsed (right) vs expanded (down). `set_groups` takes the set
  of collapsed group indices.
- `src/pinke/project_detail.py`:
  - `_apply_group_columns` always appends the "Grand total" column (also
    without phases/subprojects); phase "Total" header cells get a
    bold+italic font, the "Grand total" header a bold font; a session-level
    `_collapsed_phases` set (cleared on `open_project`) hides a collapsed
    phase's subproject columns, keeping only its "Total" column; the band
    span shrinks accordingly (`group_rects` already skips hidden sections).
  - `_on_group_clicked` toggles the phase and re-applies section visibility.
  - `_set_group_cells` sets the same fonts on the row cells of those columns.
  - the static "Total" cell is no longer written; row totals in the project
    currency come from the "Grand total" column only.

## Affected code
- `src/pinke/ui_columns.py`, `src/pinke/ui_trees.py`, `src/pinke/project_detail.py`
- `tests/test_project_detail.py`, `tests/test_exchange_rates.py`: column
  indices of the dynamic group columns shift by one (base 7 -> 6); new tests
  for band color, collapse/expand, and the bold/italic total columns.

## Non-goals
- The line-item editor panel's allocation table is unchanged.
- Collapse state is session-only (not persisted), like the tree's entry
  collapse state.
