# Design: edit-mode-empty-alloc-row

## Approach
`LineItemEditorPanel.show_item` appends one empty allocation row after the
stored (or legacy) rows, exactly like `show_new` starts with one empty row.
The row is skipped by `allocations()` (not filled) and removed again on the
next load, so saving is unaffected. Tests: new edit-mode test, updated
save test (stored rows + trailing empty row).
