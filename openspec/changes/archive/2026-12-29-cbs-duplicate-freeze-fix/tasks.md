# Tasks

## 1. Implementation

- [x] 1.1 `storage.py` `_renumber_positions`: update loaded rows via a by-id dict, no `session.get` per row
- [x] 1.2 `storage.py` `copy_entry`: insert subtree, single flush for ids, then remap parent links

## 2. Specs

- [x] 2.1 Merge the cbs-template-management delta into `openspec/specs/cbs-template-management/spec.md`

## 3. Tests

- [x] 3.1 Regression tests in test_storage.py: `_renumber_positions` without per-row reloads; `copy_entry` loads each row at most once and copies the whole subtree
- [x] 3.2 Targeted modules (test_storage, test_cbs_screens, test_undo), then exactly one full suite run

## 4. Workflow

- [x] 4.1 validate, sync specs, archive the change, single commit referencing `cbs-duplicate-freeze-fix`
