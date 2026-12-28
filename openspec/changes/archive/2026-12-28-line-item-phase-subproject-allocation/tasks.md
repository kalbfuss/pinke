# Tasks

- [x] 1. Model + storage + undo + validation: `LineItemAllocation`, `line_item_allocations` table, `allocations_for_item`/`set_allocations`, `MUTATING_METHODS`, `require_unique_allocation_keys`.
- [x] 2. `LineItemEditorPanel`: allocation table (combo delegates, auto rows, computed read-only colored totals, grand totals, adaptive height); qty field and total labels removed; screen save flow computes quantity from allocations.
- [x] 3. Items tree: dynamic phase/subproject column groups with grand-total columns in `project_detail.py`.
- [x] 4. i18n: extract/update/compile catalogs with the new msgids.
- [x] 5. Tests: storage allocation tests; panel table tests; tree group-column tests; update existing project-detail tests.
- [x] 6. Targeted tests, then one full suite run.
- [x] 7. Sync delta specs, validate, archive, one commit.
