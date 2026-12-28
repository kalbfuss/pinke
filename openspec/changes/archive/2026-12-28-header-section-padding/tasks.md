# Tasks

## 1. Implementation

- [x] 1.1 `uistyle.py`: rename `apply_cell_padding` to `apply_table_padding`, add the `QHeaderView::section` padding rule to the stylesheet
- [x] 1.2 Call-site renames in `ui_tables.py`, `ui_trees.py`, `panels.py`; comment in `ui_columns.py`

## 2. Tests

- [x] 2.1 Update the uniform-padding test to assert both the item and the section rule on all columned views
- [x] 2.2 Targeted modules, then the full suite

## 3. Workflow

- [x] 3.1 `openspec validate`, merge the app-shell delta into the main spec, `validate --specs`, archive, single commit referencing `header-section-padding`
