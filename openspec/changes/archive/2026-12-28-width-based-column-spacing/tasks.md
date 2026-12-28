# Tasks

## 1. Implementation

- [x] 1.1 `uistyle.py`: delete `apply_table_padding` + `CELL_PADDING_SIDE`; remove call sites in `ui_tables.py`, `ui_trees.py`, `panels.py`
- [x] 1.2 `ui_columns.py`: `CELL_PADDING = 24` as plain width-based spacing allowance

## 2. Tests

- [x] 2.1 Rework padding tests: no item/section padding stylesheet on any columned view; minimum width = content + allowance; drag clamp + persistence still work
- [x] 2.2 Targeted modules, then the full suite

## 3. Workflow

- [x] 3.1 `openspec validate`, merge deltas into app-shell (REMOVED + ADDED) and line-item-estimation (MODIFIED), `validate --specs`, archive, single commit referencing `width-based-column-spacing`
