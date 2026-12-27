# Tasks

## 1. CbsCodeCombo with search + drill-down

- [x] 1.1 `panels.py`: new `CbsCodeCombo(QComboBox)` — `set_entries()`, level model, `showPopup()` resets to first level, `activated` drills into children, `set_search_text()` filters leaves by code/description (incl. ancestors), selection preserved across repopulates.
- [x] 1.2 `panels.py` `LineItemEditorPanel`: search `QLineEdit` above the combo in the form row; wire `textChanged`; rework `_load_codes`/`_select_code`; `show_new` selects the first leaf; retranslate sets the placeholder.
- [x] 1.3 i18n: add the "Search CBS codes" msgid — pybabel extract/update, German msgstr, compile pot/po/mo.

## 2. Tests

- [x] 2.1 Rework picker tests in `test_project_detail.py`: first level on open, drill-down on click, search filter by code/description, selection kept across retranslate, legacy code test via `_select_code`.
- [x] 2.2 Run touched modules, then the full suite.

## 3. Specs, archive, commit

- [x] 3.1 Sync delta spec (line-item-estimation), validate, archive, one commit.
