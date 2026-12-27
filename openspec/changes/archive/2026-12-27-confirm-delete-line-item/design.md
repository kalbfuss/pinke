# Design

## Context

The project detail screen deletes line items in two places:
`delete_selected_item()` (toolbar Delete, via `delete_line_item()`) and
`_delete_panel_item()` (panel Delete button). Neither asks; the overview
already confirms project/folder deletion via `confirm_yes_no()` in
`ui_helpers`.

## Goals / Non-Goals

**Goals:** both line-item delete paths ask "Delete the line item ...?" and
only delete on Yes; Cancel leaves storage, selection, and panel untouched.

**Non-Goals:** changing the storage layer or undo; no confirmation for
other actions.

## Decisions

1. **One helper, two call sites.** `_confirm_delete_item(item)` in
   `ProjectDetailScreen` wraps `confirm_yes_no` with title
   `tr("Delete line item")` and text `trf('Delete the line item "{label}"?',
   label=item.description or item.cbs_code)`. `delete_line_item()` asks
   before deleting (covers the toolbar path); `_delete_panel_item()` asks
   before its own delete + panel close, so cancelling keeps the panel open.
2. **New msgids** go through the standard pybabel extract/update/compile
   flow with German translations.
3. **Tests** monkeypatch `QMessageBox.question` to Yes/Cancel (same pattern as
   the overview delete tests).

## Risks / Mitigations

- None; the confirmation is a pure UI gate, storage and undo unchanged.
