# Tasks

## 1. Implementation

- [x] 1.1 `uistyle.py`: `CELL_PADDING_SIDE` constant + `apply_cell_padding(view)` helper (item padding stylesheet)
- [x] 1.2 Apply the padding in `make_table` (ui_tables.py), `ConfiguredTree` (ui_trees.py), and the allocation table (panels.py)
- [x] 1.3 `ui_columns.py`: `CELL_PADDING = 2 * CELL_PADDING_SIDE + 12` so content minimums cover the padded text

## 2. Tests

- [x] 2.1 New tests: all columned views (make_table table, tree, allocation table) carry the same padding stylesheet; `ColumnWidths` minimum includes the padding; overview drag-resize still persists widths after the change
- [x] 2.2 Targeted modules, then the full suite

## 3. Workflow

- [x] 3.1 `openspec validate`, merge the app-shell delta into the main spec, `validate --specs`, archive, single commit referencing `uniform-column-padding`
