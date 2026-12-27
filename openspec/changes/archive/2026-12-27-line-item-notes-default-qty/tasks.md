# Tasks

## 1. Data model + storage: notes column

- [x] 1.1 `models.py`: `LineItem.notes`; `storage.py`: `LineItemRow.notes` column, add/update params, `_to_line_item`.

## 2. Panel: qty default, total labels, notes field

- [x] 2.1 `ui_helpers.py`: `ITEM_NOTES_HEIGHT_SETTING_KEY`, `DEFAULT_ITEM_NOTES_HEIGHT`.
- [x] 2.2 `panels.py`: panel takes `settings`; totals become QLabels; Notes `DescriptionField` at the end; show_new Qty "1"; field_values notes; retranslate.
- [x] 2.3 `project_detail.py`: pass settings to the panel; save passes notes.
- [x] 2.4 i18n: "Notes" msgid (pybabel flow, German "Notizen").

## 3. Tests

- [x] 3.1 Update totals tests to the label attributes; add qty-default, notes roundtrip, notes-height-persist tests.
- [x] 3.2 Run touched modules, then the full suite.

## 4. Specs, archive, commit

- [x] 4.1 Sync delta specs (line-item-estimation, sqlite-persistence), validate, archive, one commit.
