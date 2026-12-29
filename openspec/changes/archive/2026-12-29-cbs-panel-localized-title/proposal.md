# Proposal

## Why

With the language set to English, the CBS entry tree of the built-in BKP
template shows the localized titles (e.g. "Building"), but the detail panel
opened by clicking a node shows the raw stored German seed wording
("Gebäude"). Tree and detail view disagree.

## What Changes

- `panels.py` `CbsEntryEditorPanel.show_entry`: fill the description field with
  `localized_entry_title(template, entry)` — the same text the tree cell shows.
- `panels.py`: new `edited_description()` — when the field still shows the
  localized title of the stored description (user changed code/parent only),
  the stored seed wording is kept, so saving never overwrites a built-in
  seed title with its translation (the `pinke-bkp` msgids are the German
  titles). An actually edited description is stored as entered.
- `cbs_screens.py`: `_save_panel` saves `panel.edited_description()`; the
  delete-confirmation dialog uses `localized_entry_label` (code — localized title).
- Spec: cbs-template-management — the detail panel shows the entry's title
  in the active language, and saving an unchanged localized title keeps the
  stored seed wording.
- Tests: test_cbs_screens.py — English UI on the built-in template: tree cell
  and panel both show "Building"; saving unchanged keeps "Gebäude" stored;
  editing the description stores the new text.

## Capabilities

### Modified Capabilities
- `cbs-template-management`: consistent localized titles in tree and detail
  panel; seed wording protected on save.

## Impact

- `src/pinke/panels.py` (`CbsEntryEditorPanel`)
- `src/pinke/cbs_screens.py` (`_save_panel`, `_confirm_delete`)
- `openspec/specs/cbs-template-management/spec.md`
- `tests/test_cbs_screens.py`
