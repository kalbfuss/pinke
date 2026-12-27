# Tasks

## 1. Move the search field into the dropdown popup

- [x] 1.1 `panels.py` `CbsCodeCombo`: `_install_popup_search()` in `showPopup()` (search `QLineEdit` inserted at index 0 of the popup container's layout, cleared + focused on open), clear on `hidePopup()`, `popup_search()` accessor, placeholder refresh in `set_entries()`.
- [x] 1.2 `panels.py` `LineItemEditorPanel`: remove the standalone `code_search` field and its wiring; form row back to label + combo; docstring update.

## 2. Tests

- [x] 2.1 Update picker tests in `test_project_detail.py`: search via the popup field after `showPopup()`, field at the popup's top edge, level reset on reopen; drill-down and retranslate tests adapted.
- [x] 2.2 Run touched modules, then the full suite.

## 3. Specs, archive, commit

- [x] 3.1 Sync delta spec (line-item-estimation), validate, archive, one commit.
