# Tasks

## 1. Implementation

- [x] 1.1 `cbs_screens.py` `collapse_all`: collapsible keys from one `_entries()` call (O(n)); remove `_has_children`

## 2. Specs

- [x] 2.1 Merge the cbs-hierarchy delta into `openspec/specs/cbs-hierarchy/spec.md`

## 3. Tests

- [x] 3.1 Regression test in test_cbs_screens.py: `collapse_all` reads entries once and collapses all nodes with children
- [x] 3.2 Targeted module test_cbs_screens, then exactly one full suite run

## 4. Workflow

- [x] 4.1 validate, sync specs, archive the change, single commit referencing `cbs-collapse-all-fix`
