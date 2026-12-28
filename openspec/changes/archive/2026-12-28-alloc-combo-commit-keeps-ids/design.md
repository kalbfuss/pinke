# Design: alloc-combo-commit-keeps-ids

## Approach
- `_ComboDelegate.setModelData` writes UserRole first, then DisplayRole.
- `LineItemEditorPanel._on_alloc_changed` no longer inserts the new empty row
  synchronously from inside the itemChanged handler; the append is deferred
  with QTimer.singleShot(0) (`_append_row_if_last_filled`, guarded by an
  `_append_pending` flag, reset on show_new/show_item). Re-entrant model
  changes during a delegate's two-role write are thus impossible.
- Regression test drives the real view editor commit path (editItem +
  commitData + closeEditor) and asserts the stored allocation ids and the
  reloaded panel display.
