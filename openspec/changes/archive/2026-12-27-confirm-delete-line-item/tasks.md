# Tasks

## 1. Confirmation before deleting a line item

- [x] 1.1 `project_detail.py`: `_confirm_delete_item()`; wired into `delete_line_item()` and `_delete_panel_item()`; import `confirm_yes_no`.
- [x] 1.2 i18n: new msgids ("Delete line item", 'Delete the line item "{label}"?') — pybabel extract/update, German msgstr, compile.

## 2. Tests

- [x] 2.1 `test_project_detail.py`: existing delete tests patch the confirmation to Yes; new tests: Cancel keeps item/selection/panel.
- [x] 2.2 Run touched modules, then the full suite.

## 3. Specs, archive, commit

- [x] 3.1 Sync delta spec (line-item-estimation), validate, archive, one commit.
