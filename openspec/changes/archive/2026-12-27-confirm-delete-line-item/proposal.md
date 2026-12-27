# Proposal

## Why

Deleting a line item (toolbar Delete on a selected row, or the panel's
Delete button) currently happens immediately and irreversibly beyond undo.
Like projects and folders in the overview, line-item deletion should ask
first whether the item really should be deleted.

## What Changes

- **Confirmation before deleting a line item:** both delete paths of the
  project detail screen — the toolbar's Delete on the selected row and the
  detail panel's Delete button — ask via `confirm_yes_no` ("Delete line
  item" / 'Delete the line item "{label}"?') before calling
  `Storage.delete_line_item`. Cancelling keeps the item, the selection, and
  the open panel unchanged.

## Capabilities

### New Capabilities
(none)

### Modified Capabilities
- `line-item-estimation`: "Remove a line item" — deletion asks for
  confirmation first; cancelling deletes nothing.

## Impact

- `src/pinke/project_detail.py`: `_confirm_delete_item()` helper wired into
  `delete_line_item()` and `_delete_panel_item()`.
- `src/pinke/locale/`: new msgids for the dialog title/text (pot/po/mo
  refreshed, German translations added).
- `tests/test_project_detail.py`: delete tests patch the confirmation to
  Yes; new tests for the Cancel path.
- Spec `line-item-estimation` updated.
