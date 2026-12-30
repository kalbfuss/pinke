# Tasks

- [x] 1. `src/pinke/cost_summary_screen.py`: construct `ColumnWidths` with
  `stretch_last=False` (content-fit columns, table may be narrower than
  the window); make the group band interactive with a session-only
  `_collapsed_phases` set and `_band_phase_ids`, collapsing a phase to
  its Total column in `_build_columns` and toggling via `_on_group_clicked`;
  clear the collapse state in `open_project`.
- [x] 2. `src/pinke/cost_summary_screen.py`: add `copy_table()` building the
  current grid (visible columns in visual order, all rows in display order,
  displayed cell texts) and setting `QMimeData` with an HTML table (phase
  header row with rowspan/colspan) and a tab-separated plain-text fallback.
- [x] 3. `src/pinke/app.py`: add the Copy `ActionSpec` (pages icon,
  `QKeySequence.Copy`) for `ProjectCostSummaryScreen`.
- [x] 4. `tests/test_cost_summary_screen.py`: add behavior tests for
  content-fit widths (no stretch on window resize, drag persisted through a
  rebuild), phase collapse (detail columns removed/restored, totals
  unchanged), and the clipboard copy (TSV text and HTML with spanning
  header).
- [x] 5. Run targeted tests
  (`env -u LD_LIBRARY_PATH .venv/bin/python -m pytest tests/test_cost_summary_screen.py tests/test_cost_summary.py`).
- [x] 6. Run the full suite once
  (`env -u LD_LIBRARY_PATH .venv/bin/python -m pytest`).
- [x] 7. Sync the spec delta into `openspec/specs/project-cost-summary/spec.md`
  and archive the change (ADDED-only delta: try `openspec archive -y` first).
- [x] 8. Commit everything in one commit referencing the change name.
