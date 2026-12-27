# Proposal

## Why

The view layer has accumulated copy-paste scaffolding. The three editor
panels in `panels.py` repeat the same close-button / error-label /
Save-Delete wiring (~35 lines each); `overview.py` and `project_detail.py`
repeat the panel-width persistence, the visible-row reindexing, the
expand/collapse tracking, and the cell rendering; `ui_helpers.py` carries
two tree classes and two sort classes with near-identical setup, and the
manual-order sort key is duplicated four times across `storage.py` and
`overview.py`. At the same time `ui_helpers.py` (1274 lines) and
`storage.py` (1249 lines) sit well beyond the ~500-line signal in
AGENTS.md. Consolidating the shared pieces reduces the code by roughly
400 lines without changing any behavior — the existing test suite pins
the current behavior and is the safety net.

## What Changes

All changes are behavior-preserving extractions: no user-visible text,
layout, QSettings key, or interaction changes.

- `panels.py`: a new `EditorPanelBase(QWidget)` owns the shared scaffolding
  (close button, error label, Save/Delete button row, `shown` signal,
  `creating` flag, `set_error()`, `showEvent`); `ProjectEditorPanel`,
  `FolderEditorPanel`, and `LineItemEditorPanel` subclass it and keep all
  public attribute names.
- New shared helpers (initially in `ui_helpers.py`): `PanelWidthController`
  (persisted splitter panel width, used by the overview and the project
  detail), `set_tree_cells` / `visible_row_keys` (cell rendering and
  visible-row reindexing for trees), `confirm_yes_no` (the three
  `QMessageBox.question` call sites), a `ConfiguredTree` base for
  `OverviewTree` / `ItemsTree`, a `SortController` base for
  `TableSort` / `TreeSort`, and a `CollapseTracker` for the expand/collapse
  state of both trees.
- `models.py`: `manual_order_key()` — the manual-order sort key currently
  duplicated four times (`storage.py` 3x, `overview.py` 1x).
- `storage.py`: one `_commit_unique()` helper replacing the four identical
  `IntegrityError` -> `ValidationError` blocks; `snapshot` / `restore`
  iterate explicit ordered row-class tuples instead of three hardcoded
  loops.
- `cbs_screens.py`: a `SelectableTableScreen` base for the two table
  screens (shared `_syncing` flag, `_on_selection`, and the
  keep-selection block of `refresh`).
- `dialogs.py`: drop the private `_make_line_edit` (use
  `ui_helpers.make_line_edit`) and build the currencies table via
  `make_table(..., sortable=False)` instead of hand-wiring the table.
- Module split (the area is changed anyway, which AGENTS.md names as the
  trigger): `ui_helpers.py` splits into `ui_tables.py` (table factory,
  alignment, row rendering, sorting), `ui_trees.py` (tree base,
  overview/items trees, tree sorting, cell rendering, collapse tracking,
  tree icons), and `ui_columns.py` (column registries, persisted column
  widths, column visibility/order configuration); icons, input widgets,
  `DescriptionField`, `PanelWidthController`, and misc constants stay in
  `ui_helpers.py`. All import sites are updated; there are no re-export
  shims. The AGENTS.md layout section is updated to match.

Out of scope: the P3 items from the analysis (a `@requires_open` decorator
in `storage.py`, toolbar-action registration on the screens) — a separate
follow-up change; no generic CRUD metaprogramming in `storage.py`, which
would hurt the traceability AGENTS.md prioritizes.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None — this is a pure internal refactoring with no spec-level behavior
change, so the change declares `skip_specs: true` in its `.openspec.yaml`
(same convention as the archived `description-field-drag` change). The
existing specs remain satisfied unchanged; the full test suite verifies it.

## Impact

- `src/pinke/`: `panels.py`, `ui_helpers.py` plus the new `ui_tables.py` and
  `ui_trees.py`, `overview.py`, `project_detail.py`, `cbs_screens.py`,
  `dialogs.py`, `app.py`, `models.py`, `storage.py`; the AGENTS.md layout
  bullet for the UI helper modules.
- `tests/`: import updates only in `test_overview.py`,
  `test_main_window.py`, and `test_cbs_screens.py` (they import
  `COLUMNS_BUTTON_STRIP`, `kind_icon`, `TOP_LEVEL_LABEL` from
  `pinke.ui_helpers`); no test logic changes because all public attribute
  and method names stay the same.
- No new msgids: every extracted string keeps its existing `tr()` / `trf()`
  call, so no pybabel extract/update/compile cycle is needed (the
  file-reference comments in the `.pot` / `.po` files refresh on the next
  scheduled extract).
- Verification: targeted pytest modules after each coherent implementation
  step, then exactly one full suite run before the single commit
  (AGENTS.md).
