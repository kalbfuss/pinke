# Design: phase-band-toggle-right-aligned

## Approach
In `GroupHeaderBand` (`src/pinke/ui_trees.py`), the toggle button's rect
moves from "right of the label text" to the span's right edge (4 px margin,
12x12 box). The computation is extracted into a testable
`toggle_button_rect(index)` method used by `paintEvent`; the label is
elided to leave room for the button. Click handling is unchanged (the whole
span toggles).

## Affected code
- `src/pinke/ui_trees.py` — `toggle_button_rect()` + `paintEvent`.
- `tests/test_project_detail.py` — new test asserting the button sits at the
  span's right boundary.
