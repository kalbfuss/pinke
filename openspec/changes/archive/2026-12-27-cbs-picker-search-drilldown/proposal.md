# Proposal

## Why

The line-item panel's CBS code picker lists all lowest-level entries of the
project's template in one flat, indented list. On larger templates (the
built-in BKP has hundreds of leaf codes) this is hard to navigate. Users
think in the CBS hierarchy and search by code or description text; the
picker should offer level-by-level drill-down plus a search field.

## What Changes

- **Search field at the top of the CBS picker** in the line-item detail
  panel: a `QLineEdit` directly above the code combo. Typing filters the
  candidate (lowest-level) entries by CBS code and by the entries'
  descriptions (titles) in the project's CBS template, including the
  descriptions of their ancestor entries. Clearing the field restores the
  level view.
- **Level-by-level dropdown:** when the combo's selection is opened, only
  the first-level entries of the template are shown. Activating (clicking)
  an entry that has children replaces the list with that entry's children
  (the next level) and keeps the dropdown open; activating a lowest-level
  entry selects its code as before. Only lowest-level entries remain
  selectable (the leaf rule is unchanged).
- The current selection is preserved across popup opens and language
  switches.

## Capabilities

### New Capabilities
(none)

### Modified Capabilities
- `line-item-estimation`: "Edit line items in a detail panel" — the CBS code
  picker gains a search field and level-by-level drill-down; only
  lowest-level entries stay selectable.

## Impact

- `src/pinke/panels.py`: new `CbsCodeCombo(QComboBox)` (level model, search
  filter, drill-down on activate, `showPopup` resets to first level);
  `LineItemEditorPanel` gets the search field above the combo and reworks
  `_load_codes`/`_select_code`.
- `src/pinke/i18n.py` + locale catalogs: new msgid for the search field's
  placeholder (pot/po/mo refreshed).
- `tests/test_project_detail.py`: picker tests reworked for level view,
  drill-down, and search; legacy-code test adapted.
- Spec `line-item-estimation` updated.
