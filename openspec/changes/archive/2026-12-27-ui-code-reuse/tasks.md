# Tasks

## 1. Shared domain/storage rules

- [x] 1.1 Add `manual_order_key(obj)` to `src/pinke/models.py` (docstring: manual order of projects/folders by position, name, id) and replace the four lambda sites in `storage.py` (3x) and `overview.py` (1x). Verify: `env -u LD_LIBRARY_PATH .venv/bin/python -m pytest tests/test_storage.py tests/test_overview.py -q` passes.
- [x] 1.2 Add `Storage._commit_unique(message, **fields)` in `src/pinke/storage.py` (commit; on IntegrityError roll back and raise `ValidationError(trf(message, **fields))`) and use it in `create_template`, `rename_template`, `add_entry`, `update_entry`. Verify: `pytest tests/test_storage.py -q` passes (duplicate-name/code tests included).
- [x] 1.3 Make `snapshot`/`restore` iterate explicit `DELETE_ORDER` / `INSERT_ORDER` / `UPDATE_ORDER` row-class tuples (same classes, same order as today). Verify: `pytest tests/test_undo.py tests/test_storage.py -q` passes.

## 2. panels.py: EditorPanelBase

- [x] 2.1 Add `EditorPanelBase(QWidget)` in `src/pinke/panels.py` owning `shown`, the close button, `error_label`, the Save/Delete button row, `creating`, `set_error()`, and `showEvent`; refactor `ProjectEditorPanel`, `FolderEditorPanel`, `LineItemEditorPanel` onto it, keeping every public attribute name and widget creation order. Verify: `pytest tests/test_overview.py tests/test_project_detail.py -q` passes.

## 3. ui_helpers.py: new shared building blocks

- [x] 3.1 Add `set_tree_cells(tree, item, cells, currency=None)` and `visible_row_keys(tree)` plus `confirm_yes_no(parent, title, text) -> bool` to `ui_helpers.py`, all fully docstringed. Verify: adopted in tasks 4.1-4.4; `pytest tests/test_overview.py -q` passes.
- [x] 3.2 Add the `ConfiguredTree` base; make `OverviewTree` and `ItemsTree` subclass it; share one header helper between `retranslate_table` and `retranslate_tree`. Verify: `pytest tests/test_overview.py tests/test_project_detail.py -q` passes.
- [x] 3.3 Add the `SortController` base; make `TableSort` and `TreeSort` subclass it, keeping `apply` / `ordered` / `apply_indicator` / `clear` semantics. Verify: `pytest tests/test_overview.py tests/test_cbs_screens.py -q` passes.
- [x] 3.4 Add `CollapseTracker` (collapsed-id set + `itemCollapsed`/`itemExpanded` wiring behind the screen's syncing guard + `expand_all`/`collapse_all`) and wire it in both screens. Verify: `pytest tests/test_overview.py tests/test_project_detail.py -q` passes (expand/collapse tests included).
- [x] 3.5 Add `PanelWidthController` (saved-width read, `splitterMoved` persist, pending-width apply via zero timer on `shown`/`showEvent`) and replace the identical blocks in `overview.py` and `project_detail.py` (only the settings key differs). Verify: `pytest tests/test_overview.py tests/test_project_detail.py -q` passes (panel-width persistence tests included).

## 4. Screens adopt the helpers

- [x] 4.1 `overview.py`: use `set_tree_cells` in the tree build loop, `visible_row_keys` in `_reindex_rows`, `manual_order_key` in `_manual_siblings`, `confirm_yes_no` in `_confirm_delete` / `_confirm_delete_folder`. Verify: `pytest tests/test_overview.py -q` passes.
- [x] 4.2 `project_detail.py`: replace `fill_cells` with `set_tree_cells` and `_reindex_rows` with `visible_row_keys`. Verify: `pytest tests/test_project_detail.py -q` passes.
- [x] 4.3 `cbs_screens.py`: add the `SelectableTableScreen` base (shared `_syncing`, `_on_selection`, keep-selection block of `refresh` around `_row_ids()` / `_build_rows()`); `CbsEntriesScreen.select_row` uses `template.entry_by_id`. Verify: `pytest tests/test_cbs_screens.py -q` passes.
- [x] 4.4 `dialogs.py`: delete `_make_line_edit`, use `make_line_edit` from `ui_helpers`; build the currencies table via `make_table([...], sortable=False)`. Verify: `pytest tests/test_dialogs.py -q` passes.

## 5. Module split of ui_helpers.py

- [x] 5.1 Create `src/pinke/ui_tables.py` (table factory, `column_alignment`, `retranslate_table`, `set_table_rows`, `SortController`/`TableSort`), `src/pinke/ui_trees.py` (`ConfiguredTree`, `OverviewTree`, `ItemsTree`, `TreeSort`, tree retranslate/cells/keys, `CollapseTracker`, `kind_icon`), and `src/pinke/ui_columns.py` (column registries and indices, `COLUMNS_BUTTON_STRIP`, `ColumnWidths`, `ColumnConfig`); `ui_helpers.py` keeps the icons, `make_line_edit`/`make_combo`, `confirm_yes_no`, `DescriptionField` + its constants, `PanelWidthController` + panel constants, `TOP_LEVEL_LABEL`. `ColumnConfig.open_dialog` imports `ColumnsDialog` function-locally to avoid the `ui_columns` <-> `dialogs` cycle. Verify: `env -u LD_LIBRARY_PATH .venv/bin/python -c "import pinke.app, pinke.overview, pinke.project_detail, pinke.cbs_screens, pinke.panels, pinke.dialogs"` succeeds.
- [x] 5.2 Update the imports in `overview.py`, `project_detail.py`, `cbs_screens.py`, `dialogs.py`, `app.py` and in `tests/test_overview.py`, `tests/test_main_window.py`; update the AGENTS.md layout bullets and the `app.py` module docstring for the new UI modules. Verify: `pytest tests/test_main_window.py tests/test_overview.py tests/test_cbs_screens.py -q` passes.

## 6. Full verification

- [x] 6.1 Run exactly one full suite: `env -u LD_LIBRARY_PATH .venv/bin/python -m pytest` — all tests pass.
- [x] 6.2 `openspec validate --strict ui-code-reuse` passes.

## Workflow follow-up

- Archive the change with `openspec archive -y --skip-specs ui-code-reuse` (pure refactoring, `skip_specs: true`; no spec sync needed).
- Make exactly one git commit at the very end covering implementation and archive together, referencing the change name (`refactor: ui-code-reuse ...`).
