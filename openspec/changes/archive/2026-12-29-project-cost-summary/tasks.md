# Tasks

## 1. Shared allocation arithmetic

- [x] 1.1 Extract the legacy-allocation fallback and per-allocation local amount into fully documented pure helpers in `models.py`, update `ProjectDetailScreen` to use them without changing its results, and verify the new cases in `tests/test_models.py` plus the existing allocation cases in `tests/test_project_detail.py`.

## 2. Qt-free pivot model

- [x] 2.1 Implement the base-fact builder in `cost_summary.py`, including direct-entry types without inheritance, memoized top-level ancestors, unknown codes, legacy allocations, direct costs, and independent currency conversion; verify all of those cases and ordering in `tests/test_cost_summary.py`.
- [x] 2.2 Implement configured/synthetic phase and subproject dimensions, both level-hiding projections, and base-fact-derived subtotals and totals; verify the complete column matrix, partial unassigned data, independent and combined switches, zero-net rows, and grand-total reconciliation in `tests/test_cost_summary.py`.

## 3. Shared Qt building blocks

- [x] 3.1 Add the default-preserving non-interactive mode to `GroupHeaderBand` and verify in offscreen tests that existing phase collapsing still works while clicking a summary band does not change its projection or columns.
- [x] 3.2 Add dynamic stable-key updating to `ColumnWidths` and verify in `tests/test_cost_summary_screen.py` and the existing overview/project-detail tests that widths follow column identity across switch projections and restarts while content minimums and existing tables remain intact.

## 4. Summary screen and localization

- [x] 4.1 Build `cost_summary_screen.py` with the read-only hierarchical tree, phase band, two keyboard-accessible switches, localized amount rendering, and initial storage load; verify computed cell values, row/column structure, zero dashes, switch behavior, read-only editing, and storage non-mutation in `tests/test_cost_summary_screen.py`.
- [x] 4.2 Add screen refresh/retranslation that preserves switch states and cached facts until refresh, add all English/German strings through the documented pybabel extract/update/compile workflow, and verify language switching plus `tests/test_i18n.py` and the new offscreen screen tests.

## 5. Main-window integration

- [x] 5.1 Add the summary-tab registry, palette-painted Cost summary and Refresh icons, overview/detail actions, selection error, and open/focus/close coordination; verify overview and detail opening, no duplicate tabs, no-selection/folder handling, and independent detail/summary closing in `tests/test_cost_summary_screen.py`.
- [x] 5.2 Integrate manual Refresh, project-name tab titles, language changes, and stale-project cleanup without adding implicit amount refreshes to general view refreshes; verify changed amounts remain stale until Refresh, switch states survive Refresh, titles/translations update, and deleted projects close their summaries in `tests/test_cost_summary_screen.py`.

## 6. Integration verification

- [x] 6.1 Run the affected modules together with `env -u LD_LIBRARY_PATH .venv/bin/python -m pytest tests/test_cost_summary.py tests/test_cost_summary_screen.py tests/test_models.py tests/test_project_detail.py tests/test_overview.py tests/test_main_window.py tests/test_i18n.py` and verify the complete selection passes.
- [x] 6.2 Run exactly one full suite with `env -u LD_LIBRARY_PATH .venv/bin/python -m pytest`, run strict OpenSpec change/spec validation, and inspect the diff to confirm only the intended implementation, catalogs, tests, and OpenSpec files changed.

## Workflow follow-up

- Sync the delta specs into the main specs and validate the resulting specs.
- Archive the completed change using the current date, then verify the archived artifacts.
- Review the final diff, create exactly one commit on `vibe/project-cost-summary-fb0748`, push without force, and open a draft pull request.
