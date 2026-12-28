# Design: group-columns-width-safety

## Approach
In `ColumnWidths` (ui_columns.py), key-based persistence (`_capture_widths`,
`_save`) now filters the visible columns to those covered by `column_keys`
via a `_keyed_visible_columns` helper, so dynamic columns beyond the
registry are skipped instead of raising IndexError. In `ColumnConfig._save_column_order`,
only registry columns are persisted, keeping their relative visual order.
No behavior change for tables without dynamic columns. Regression test in
tests/test_project_detail.py covers persisted widths + group columns: the
tree renders, a drag persists only registry keys, and saving from the panel
keeps the tree populated.
