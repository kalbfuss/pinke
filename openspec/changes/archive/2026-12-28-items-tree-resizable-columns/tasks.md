# Tasks

## 1. Implementation

- [x] 1.1 `ui_columns.py`: content-fit mode resizable — apply saved widths, session overrides for dragged columns (incl. last/dynamic), `_save` persists all visible columns when not stretch_last, relayout target = max(minimum, persisted, override)
- [x] 1.2 `project_detail.py`: guard programmatic group-column resizes with begin/end_update

## 2. Tests

- [x] 2.1 Rework items-tree tests: drag applies + clamps at minimum + persists; dragged width survives restart; persisted widths restored but raised to content minimum
- [x] 2.2 Targeted modules, then the full suite

## 3. Workflow

- [x] 3.1 `openspec validate`, merge delta into line-item-estimation spec (REMOVED + ADDED), `validate --specs`, archive, single commit referencing `items-tree-resizable-columns`
