# Proposal

## Why

When the line-item detail panel opens for an existing line item, the CBS
code picker field appears empty: the selected code lives in a level of the
template that is not currently shown, so the combo has no current model row
and displays nothing. Users cannot see which CBS code the item carries.
New entries, on the other hand, should start with an empty field (no
pre-selected code).

## What Changes

- **The picker field displays the selected code** even when that code is
  not part of the currently shown level: `CbsCodeCombo` becomes an editable
  combo with a read-only line edit, so the field text is independent of the
  model rows. Opening the panel for an existing item shows the item's CBS
  code (code plus localized title) in the field; the dropdown still opens at
  the first level as before.
- **New entries start empty:** `show_new()` no longer pre-selects the
  first lowest-level entry; the field is empty until the user picks a code
  (via drill-down or search). Saving without a code fails validation with
  "CBS code must not be empty".

## Capabilities

### New Capabilities
(none)

### Modified Capabilities
- `line-item-estimation`: "Edit line items in a detail panel" and "Drill down
  the CBS code picker level by level" — the picker field shows the selected
  CBS code of an existing item when the panel opens; the field is empty only
  for new entries.

## Impact

- `src/pinke/panels.py`: `CbsCodeCombo` editable with read-only line edit,
  `_display_text()`, `set_current_code()` sets the field text,
  `_populate()` restores it; `LineItemEditorPanel.show_new()` leaves the
  code empty.
- `tests/test_project_detail.py`, `tests/test_exchange_rates.py`: tests that
  save a new item pick a code first; new tests for the prefilled field and
  the empty new-entry field.
- Spec `line-item-estimation` updated.
