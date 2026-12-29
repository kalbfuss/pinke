# Tasks

## 1. Implementation

- [x] 1.1 `cbs_screens.py`: `_confirm_delete` via `confirm_yes_no` (children note when applicable); `delete_selected` asks first

## 2. Specs

- [x] 2.1 Merge the cbs-template-management delta into `openspec/specs/cbs-template-management/spec.md`

## 3. i18n + tests

- [x] 3.1 pybabel extract/update, German msgstrs for the three new msgids, compile both domains
- [x] 3.2 test_cbs_screens.py: confirmation on delete (Cancel keeps, Yes deletes + promotes children); existing delete step confirms
- [x] 3.3 Targeted modules, then exactly one full suite run

## 4. Workflow

- [x] 4.1 validate, sync specs, archive the change, single commit referencing `cbs-entry-delete-confirm`
