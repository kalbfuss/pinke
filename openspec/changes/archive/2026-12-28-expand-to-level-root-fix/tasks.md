# Tasks

## 1. Fix

- [x] 1.1 `project_detail.py` `expand_to_level`: always expand the project root node
- [x] 1.2 Regression test in test_project_detail.py: collapse root manually, expand_to_level(3), assert deeper rows visible; level-1 still shows only the root

## 2. Workflow

- [x] 2.1 Targeted tests, then the full suite; `openspec validate`, merge delta, `validate --specs`, archive, single commit referencing `expand-to-level-root-fix`
