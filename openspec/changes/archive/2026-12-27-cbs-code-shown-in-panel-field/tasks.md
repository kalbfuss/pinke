# Tasks

## 1. Field shows the selected code; empty for new entries

- [x] 1.1 `panels.py` `CbsCodeCombo`: editable + read-only line edit, `_display_text()`, `set_current_code()` sets field text, `_populate()` restores it, leaf activation updates the field text.
- [x] 1.2 `panels.py` `LineItemEditorPanel.show_new()`: no first-leaf pre-selection; field empty in create mode.

## 2. Tests

- [x] 2.1 Update saves of new items in `test_project_detail.py` / `test_exchange_rates.py` to pick a code first; add tests: existing item shows its code in the field, new entry's field is empty, saving without a code shows the empty-code error.
- [x] 2.2 Run touched modules, then the full suite.

## 3. Specs, archive, commit

- [x] 3.1 Sync delta spec (line-item-estimation), validate, archive, one commit.
