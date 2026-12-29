# Tasks

## 1. Implementation

- [x] 1.1 `panels.py` `CbsEntryEditorPanel`: `show_entry` shows `localized_entry_title`; new `edited_description()` keeps the seed wording when the localized title is unchanged
- [x] 1.2 `cbs_screens.py`: `_save_panel` uses `edited_description()`; `_confirm_delete` uses `localized_entry_label`

## 2. Specs

- [x] 2.1 Merge the cbs-template-management delta into `openspec/specs/cbs-template-management/spec.md`

## 3. Tests

- [x] 3.1 test_cbs_screens.py: English UI on the built-in template — tree and panel both localized, unchanged save keeps the German seed, edited description is stored
- [x] 3.2 Targeted modules, then exactly one full suite run

## 4. Workflow

- [x] 4.1 validate, sync specs, archive the change, single commit referencing `cbs-panel-localized-title`
