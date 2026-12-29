# Design

## Context

Projects, folders, and line items confirm deletion through the shared
`ui_helpers.confirm_yes_no` helper (a QMessageBox Yes/Cancel). CBS entry
deletion in `CbsEntriesScreen.delete_selected` removed the entry directly.
Both the toolbar Delete action and the detail panel's Delete button call
`delete_selected`, so one confirmation point covers both.

## Decision

Add `_confirm_delete(entry)` to `CbsEntriesScreen`, mirroring
`ProjectDetailScreen._confirm_delete_item`: title "Delete entry", text
'Delete the entry "{label}"?' with `entry_label` (code — description). When
the entry has children, the text additionally says they become top-level
entries (matching the folder-deletion dialog that states what happens to
the contents). `delete_selected` returns early when the dialog is
cancelled — entry, selection, and panel stay unchanged.

## Non-applicable qt-ui-design sections

Reuses the existing modal confirmation dialog (same helper as project /
folder / line-item deletion); no new widget, layout, or color decisions, so no
qt-ui-design sections apply beyond the already-established dialog pattern
(minimum target size and button labels come from QMessageBox).
