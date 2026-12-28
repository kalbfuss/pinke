# Tasks

## 1. Model, storage

- [ ] 1.1 `models.py`: `LineItem.use_unit` (default True), mode-aware `line_total()`
- [ ] 1.2 `storage.py`: `use_unit` column (server_default true), mode-aware validation in `add_line_item`/`update_line_item`/`set_allocations`, `_recompute_item_total`, `_to_line_item`, `_clone_project`, `use_unit` params (None keeps on update)

## 2. UI

- [ ] 2.1 `panels.py`: checkbox above the unit combo, enable/disable of unit combo + price field, mode-aware quantity-column header, mode-aware `update_totals`, show_new/show_item, `field_values()`
- [ ] 2.2 `project_detail.py`: pass `use_unit` in the save path, empty-price handling, tree renders "-" for Qty/Unit price of direct-cost items, mode-aware `_alloc_sums`
- [ ] 2.3 `i18n.py` + locale: new msgids, German msgstrs, recompile catalogs

## 3. Tests

- [ ] 3.1 `test_models.py`/`test_storage.py`: mode-aware totals, use_unit roundtrip, direct amounts incl. credits, migration default true, snapshot/restore, clone
- [ ] 3.2 `test_project_detail.py`: checkbox position/state, fields locked when off, column header switch, save persists flag and direct costs, tree shows dashes
- [ ] 3.3 `test_undo.py`: use_unit change undoable (via update_line_item)

## 4. Verify and ship

- [ ] 4.1 Targeted test modules, then one full suite
- [ ] 4.2 `openspec validate`, sync specs, archive, single commit
