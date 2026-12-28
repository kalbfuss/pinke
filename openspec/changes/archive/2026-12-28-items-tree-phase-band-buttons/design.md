# Design: items-tree-phase-band-buttons

## Approach
- `src/pinke/ui_trees.py` `GroupHeaderBand.paintEvent`: paint the whole band
  and each span via `QStyle.drawControl(CE_HeaderSection, ...)` using the
  tree header's `QStyleOptionHeader`, so the band looks exactly like the
  header row below (same lighter gray, section separators). Each labeled span
  shows the phase label at the left and, right of the label, a small boxed
  button: "-" while expanded ("[-]", click to collapse), "+" while collapsed
  ("[+]", click to expand) — the MS Excel outline-button look. Clicking a
  span still emits `group_clicked` (the whole span is the toggle area).
- `src/pinke/project_detail.py`: `_apply_group_columns` no longer hides
  sections; a collapsed phase simply gets no subproject columns (only its
  "Total" column is created), so no hidden sections and no gap can occur.
  `_on_group_clicked` toggles the phase in `_collapsed_phases` and calls
  `refresh()`, which rebuilds the tree and columns seamlessly.

## Affected code
- `src/pinke/ui_trees.py` (band painting, imports), `src/pinke/project_detail.py`
  (`_apply_group_columns`, `_on_group_clicked`).
- `tests/test_project_detail.py`: band-color test now compares against the
  header's painted color; collapse test asserts the columns are removed
  (not hidden) and the band spans stay aligned with the header (no gap).

## Non-goals
- Registry column visibility (Qty etc.) still uses header hiding at startup,
  which collapses seamlessly.
