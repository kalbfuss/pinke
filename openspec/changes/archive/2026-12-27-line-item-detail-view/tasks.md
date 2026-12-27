# Tasks

## 1. Extract the shared `ColumnConfig` (app.py)

- [x] Move the overview column machinery (order/visibility apply, gear
  button + event filter, `sectionMoved` handler, `open_dialog`,
  `visible_keys`/`order_keys` sanitization, `retranslate`) from
  `ProjectListScreen` into a new reusable `ColumnConfig` (QObject) with
  constructor `ColumnConfig(table, settings, key, columns, sort=None,
  default_visible=None)`.
- [x] Refactor `ProjectListScreen` to use `ColumnConfig` with its existing
  settings keys; keep `self.columns_button` as an alias of the config's
  button; pass `sort=self.sort` so hiding the sorted column clears it.
- [x] Targeted run: overview column tests (visibility, order, dialog,
  persistence, sort clearing) still pass.

## 2. Items table columns + `LineItemEditorPanel` (app.py)

- [x] Add the `ITEM_COLUMNS` registry (code locked first, description =
  CBS entry title, details, qty, price, total; default all visible).
- [x] Create `LineItemEditorPanel` oriented at `ProjectEditorPanel`:
  close symbol, CBS code combo (indented template entry labels), Details
  input, Qty input, Unit price input, error label, Save/Delete buttons,
  `shown` signal, `retranslate()`, modes `show_new`/`show_item`,
  `field_values()`.
- [x] Rework `ProjectDetailScreen`: items table with six columns and the
  shared `ColumnConfig` (key `"project-items"`); horizontal splitter
  table|panel; selection opens the panel in edit mode; Add item opens
  create mode; close hides the panel; panel width persisted under
  `itemPanel/width`; remove the double-click handler and `edit_item`;
  `_save_item_panel` parses via `parse_number` and calls storage.
- [x] `refresh()` builds six-cell rows; the Description cell is the
  localized CBS entry title from the project's template.
- [x] Delete `LineItemDialog` from dialogs.py.
- [x] Targeted run: project detail screen tests.

## 3. Optional description in storage (storage.py)

- [x] `add_line_item`/`update_line_item`: replace
  `require_non_empty(description, "description")` with
  `(description or "").strip()`.
- [x] Update `tests/test_storage.py` line-item validation test
  accordingly.

## 4. i18n cycle

- [x] Remove `tr("description")` from `_declare_variable_msgids`; add
  declarations for `tr("CBS code")` and `tr("Qty")`.
- [x] pybabel extract + update; delete obsolete msgids from the German
  catalog ("Edit item", "Price", "line item does not exist", lowercase
  "description"); add "Details" → "Details"; compile both domains.
- [x] Run tests/test_i18n.py (no obsolete msgids, extracted == translated).

## 5. Test migration and new tests

- [x] Migrate tests/test_app.py items-table tests to six columns
  (indices, headers, alignment, sorting emits, German headers) and to the
  panel-driven add/edit flow (replacing LineItemDialog usages and
  double-click tests).
- [x] Migrate/remove tests/test_dialogs.py LineItemDialog tests; move
  meaningful coverage (save-on-success-only, language) to panel tests.
- [x] New tests: selection opens the panel; panel create/edit/save/
  delete/close; items column visibility + order + persistence; CBS
  description column content; optional Details; "Details" label in German.
- [x] Targeted runs per area.

## 6. Verify and finalize

- [x] One full test suite run (`env -u LD_LIBRARY_PATH .venv/bin/python -m
  pytest`).
- [x] Visual check of the reworked screen (Xvfb screenshot pattern).
- [x] Mark all tasks complete; `openspec validate --strict
  line-item-detail-view`.
- [x] `openspec sync specs` + `openspec archive -y line-item-detail-view`.
- [x] Exactly one git commit referencing the change name (src, tests,
  openspec; never `.vibe/skills/`).
