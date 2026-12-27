# Proposal

## Why

The search field for the CBS code picker was placed as a separate line edit
above the combo box in the line-item panel. The intended placement is inside
the dropdown itself: when the user clicks the picker, the popup opens with
the search field at its top edge, above the entry list. The user can then
either click through the CBS hierarchy level by level or type to search for
the desired entry.

## What Changes

- **Search field moves into the dropdown popup:** `CbsCodeCombo` installs a
  `QLineEdit` at the top of its popup container (above the list view) every
  time the dropdown opens; the field is cleared and focused on open. Typing
  filters the candidate lowest-level entries by code/description as before;
  the panel no longer has a separate search line edit above the combo.
- The level behavior is unchanged: opening the dropdown shows the first
  level, clicking an entry with children opens the next level.

## Capabilities

### New Capabilities
(none)

### Modified Capabilities
- `line-item-estimation`: "Search the CBS code picker" and "Edit line items
  in a detail panel" — the search field is part of the dropdown popup, at
  its top edge, not a separate field above the combo.

## Impact

- `src/pinke/panels.py`: `CbsCodeCombo` installs/clears/focuses the popup
  search field in `showPopup()`; `LineItemEditorPanel` loses the standalone
  `code_search` field (form row back to label + combo).
- `tests/test_project_detail.py`: picker tests drive the search through the
  popup's search field.
- Spec `line-item-estimation` updated.
