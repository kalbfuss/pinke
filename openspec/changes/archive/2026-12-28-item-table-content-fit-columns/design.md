# Design

## Context

`ColumnWidths._relayout` makes the last visible column absorb or yield space so
tables fill the view width; persisted widths and user drags apply to the
non-last columns. The line-item tree should not stretch: every column
should hug its content.

## Decisions

- Add ``stretch_last: bool = True`` to `ColumnWidths` and `ColumnConfig`
  (pass-through). Only the items tree (``project-items`` in
  `project_detail.py`) is constructed with ``stretch_last=False``; every other
  table keeps the default.
- With ``stretch_last=False``:
  - saved widths are ignored (not applied, not validated) and the header
    starts in Interactive mode with ``_captured = True``, so no stretch
    capture ever happens;
  - `_relayout` sets every visible column to its content-based minimum
    (header label + all cell texts + padding + tree indentation — the existing
    `_compute_minimums`), so dynamic group columns are content-fitted too;
  - `_on_section_resized` just re-runs the layout, so a user drag snaps the
    column back to its content width and nothing is persisted;
  - column visibility/order configuration is unaffected (still persisted
    by `ColumnConfig` under the `Visible`/`Order` keys).
- Minimums are already invalidated on model/header data changes, so new rows
  or longer texts re-fit automatically on the next debounced layout pass.
- The columns gear button stays at the header's right end; with a
  content-fitted table there may be empty space between the last column and
  the button.

## qt-ui-design skill notes

- §1: content-first sizing matches "Ockham's Razor" — no artificial stretch.
- §2: no contrast/target impact. Tests assert layout behavior (section sizes
  vs. content), not pixels of appearance; width-persistence tests for the
  overview table remain.
- Non-applicable: motion, typography, RTL, AI sections.
