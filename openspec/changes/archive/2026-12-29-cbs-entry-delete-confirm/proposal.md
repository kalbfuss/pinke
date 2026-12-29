# Proposal

## Why

Deleting a CBS entry (toolbar Delete or the detail panel's Delete button)
currently removes the entry immediately, without asking. Projects, folders,
and line items already ask for confirmation before deletion; CBS entries
should behave the same, especially since deleting an entry with children
promotes the children to the top level.

## What Changes

- `cbs_screens.CbsEntriesScreen.delete_selected`: ask via the shared
  `confirm_yes_no` helper ("Delete entry" / 'Delete the entry "{label}"?'
  — when the entry has children, the dialog adds that they become top-level
  entries). Only on Yes the entry is deleted; Cancel keeps it (and the
  detail panel open). Both the toolbar Delete and the panel's Delete button
  go through this path.
- Spec: cbs-template-management — the "Edit and remove entries"
  requirement states the confirmation; a new scenario covers cancelling.
- Tests: test_cbs_screens.py — deletion needs confirmation (Cancel keeps
  the entry, Yes deletes and promotes children); the existing selection
  editor test confirms before deleting.
- i18n: three new msgids with German translations.

## Capabilities

### Modified Capabilities
- `cbs-template-management`: deleting a CBS entry requires confirmation.

## Impact

- `src/pinke/cbs_screens.py` (`CbsEntriesScreen.delete_selected`, `_confirm_delete`)
- `openspec/specs/cbs-template-management/spec.md`
- `src/pinke/locale/` (pot, de catalog, mo files)
- `tests/test_cbs_screens.py`
