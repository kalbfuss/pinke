# Tasks

## 1. Content-based minimum widths

- [x] 1.1 Extend `ColumnWidths` in `src/pinke/app.py`: manually computed, cached content minimums (font metrics over translated header label and cell texts, invalidated by model and header-data signals); a manual `_relayout` pass (last column = max(minimum, header width - sum of others)) replacing `setStretchLastSection`; drag clamping at column minimums; capture clamped at minimums.

## 2. Tests and workflow

- [x] 2.1 Extend `tests/test_app.py`: drag clamps at the content minimum, widening past the minimum overflows with a visible horizontal scrollbar, absorption stops at the last column's minimum, narrowing clamps sticky, persistence still works; run targeted tests and the full suite once.
- [x] 2.2 Sync the MODIFIED delta into the main `app-shell` spec (agent-driven merge), archive the change, and make exactly one git commit at the end referencing the change name.
